from src.agent.constants import MAX_MARKET_ORDERS
from src.agent.safety_layer import sanitize, fallback
from src.agent.state_parser import GameState

def _stub_state(shed=None):
    # minimal fake state so sanitize normalizes hands count
    class S:
        def unit_positions(self): return [(0,0)]
        def shed(self): return {"WHEAT": 5} if shed is None else shed
    return S()

def test_idempotent():
    a = {"farmer": ["PLANT", "WHEAT"], "hands": [["NORTH"]], "market": [["SELL","WHEAT",3], ["BAD"]]}
    s = sanitize(a, _stub_state())
    assert sanitize(s, _stub_state()) == s          # INV: idempotent
    assert s["market"][0] == ["SELL","WHEAT",3]     # valid kept, invalid dropped

def test_fallback_schema():
    assert fallback() == {"farmer":["PASS"],"hands":[],"market":[]}


# --- INV-002: market orders are truncated to the engine's per-turn cap -------
# MODELING B.2 P1 "Top-10 truncation". This was previously only asserted as
# `len(market) <= 10` against a two-order input -- vacuously true, so the
# truncation in safety_layer._clean_market shipped unverified.

def test_inv002_matches_the_engine_cap():
    # kaggriculture.py:538 -- get(cfg, "maxMarketOrdersPerTurn", 10). Ours must
    # not be looser, or the engine drops the tail and we never notice.
    assert MAX_MARKET_ORDERS == 10


def test_inv002_truncates_an_over_long_market_list():
    over = MAX_MARKET_ORDERS + 5
    a = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"] for _ in range(over)]}
    s = sanitize(a, _stub_state())
    assert len(s["market"]) == MAX_MARKET_ORDERS


def test_inv002_keeps_the_highest_priority_prefix():
    # The engine consumes the queue front-to-back, so truncation must drop the
    # TAIL. Keeping a suffix would silently reorder the agent's priorities.
    market = [["SELL", "WHEAT", 1]] + [["HIRE"] for _ in range(MAX_MARKET_ORDERS + 3)]
    s = sanitize({"farmer": ["PASS"], "hands": [], "market": market}, _stub_state())
    assert s["market"][0] == ["SELL", "WHEAT", 1]
    assert len(s["market"]) == MAX_MARKET_ORDERS


def test_inv002_counts_survivors_not_candidates():
    # Truncation happens AFTER invalid orders are dropped, so a list padded with
    # junk must still deliver a full complement of real orders.
    junk = [["NOPE"], ["SELL", "NOT_A_THING", 2], ["SELL", "WHEAT", 0]]
    market = junk + [["HIRE"] for _ in range(MAX_MARKET_ORDERS)]
    s = sanitize({"farmer": ["PASS"], "hands": [], "market": market}, _stub_state())
    assert s["market"] == [["HIRE"]] * MAX_MARKET_ORDERS


def test_inv001_rejects_non_finite_counts_without_raising():
    action = {
        "farmer": ["PICKUP", "WHEAT", float("inf")],
        "hands": [],
        "market": [
            ["SELL", "WHEAT", float("inf")],
            ["BUY_SEED", "WHEAT", float("nan")],
            ["HIRE"],
        ],
    }
    assert sanitize(action, _stub_state()) == {
        "farmer": ["PASS"], "hands": [], "market": [["HIRE"]],
    }


def test_inv014_rejects_op_specific_unknown_enums():
    action = {
        "farmer": ["PLANT", "FERTILIZER"],
        "hands": [],
        "market": [
            ["BUY_SEED", "COW", 1],
            ["BUY_PRODUCT", "MELON", 1],
            ["BUY_ANIMAL", "WHEAT", 1],
            ["SELL", "COW", 1],
            ["BUY_SEED", "WHEAT", 1],
            ["BUY_PRODUCT", "FERTILIZER", 1],
            ["BUY_ANIMAL", "COW", 1],
            ["SELL", "WHEAT", 1],
        ],
    }

    assert sanitize(action, _stub_state()) == {
        "farmer": ["PASS"],
        "hands": [],
        "market": [
            ["BUY_SEED", "WHEAT", 1],
            ["BUY_PRODUCT", "FERTILIZER", 1],
            ["BUY_ANIMAL", "COW", 1],
            ["SELL", "WHEAT", 1],
        ],
    }


def test_inv014_keeps_valid_pickup_and_place_item_classes():
    action = {
        "farmer": ["PICKUP", "COW", 1],
        "hands": [],
        "market": [],
    }
    assert sanitize(action, _stub_state())["farmer"] == ["PICKUP", "COW", 1]

    action["farmer"] = ["PLACE", "WHEAT", 2]
    assert sanitize(action, _stub_state())["farmer"] == ["PLACE", "WHEAT", 2]


def test_inv001_malformed_state_still_returns_schema():
    class BrokenState:
        def unit_positions(self):
            raise RuntimeError("schema drift")

        def shed(self):
            return ["not", "a", "mapping"]

    action = {
        "farmer": ["WATER"],
        "hands": [["NORTH"]],
        "market": [["SELL", "WHEAT", 1], ["HIRE"]],
    }
    assert sanitize(action, BrokenState()) == {
        "farmer": ["WATER"], "hands": [], "market": [["HIRE"]],
    }
