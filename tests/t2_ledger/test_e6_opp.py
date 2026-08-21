import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agent.opponent_tracker import (
    OpponentTracker, _PRIOR_WIDTH, town_consume_units,
)
from src.agent.ledger.core import score_candidate
from src.agent.lib.prices import price_for, _PRICE_FLOOR
from src.agent.consumption import LedgerValue, Provenance, Usage

class _C:
    def __init__(self, p): self.params = p


def _mkt(wheat=10000, fert=10000):
    """Public market dict in the real observation shape."""
    return {"inventory": {"WHEAT": wheat, "FERTILIZER": fert}, "prices": {}}


def _opp(prod="WHEAT", buy=(0, 0), sell=(0, 0)):
    return {prod: LedgerValue({"Q_buy_opp": buy, "Q_sell_opp": sell},
                              Provenance.LEDGER, Usage.SCORE,
                              cap_id="CAP_OPP_FLOW_IDENTIFIABILITY")}


def test_tracker_emits_wheat_fert_intervals():
    tr = OpponentTracker()
    iv = tr.update({"money": 2800})
    assert "WHEAT" in iv and "FERTILIZER" in iv
    assert set(iv["WHEAT"].keys()) == {"buy", "sell"}


# --- E6 option A: market-inventory conservation -----------------------------

def test_tracker_recovers_opponent_net_flow_from_inventory():
    """The opponent net flow is EXACTLY identifiable from public data, so the
    interval must collapse from the uninformed prior onto the true value.

    Money alone can never do this (a buy/sell round trip nets exactly zero,
    kaggriculture.py:576-578), which is why the pre-conservation tracker sat at
    the prior width forever and made the E6 width criterion hollow.
    """
    tr = OpponentTracker()
    town = {"unlocked_shops": []}
    tr.update({"money": 3000}, market=_mkt(10000), own_orders=[["SELL", "WHEAT", 5]],
              town=town, step=1)
    # we sold 5, opponent sold 7 -> inventory +12
    iv = tr.update({"money": 3000}, market=_mkt(10012), own_orders=[],
                   town=town, step=2)
    assert iv["WHEAT"]["sell"][0] == 7      # our own 5 units correctly removed
    assert iv["WHEAT"]["buy"][0] == 0
    width = iv["WHEAT"]["sell"][1] - iv["WHEAT"]["sell"][0]
    assert width < _PRIOR_WIDTH["WHEAT"] * 0.5   # prereg width_narrowing_factor


def test_tracker_recovers_opponent_buy_side():
    tr = OpponentTracker()
    town = {"unlocked_shops": []}
    tr.update({"money": 3000}, market=_mkt(10000), own_orders=[], town=town, step=1)
    iv = tr.update({"money": 3000}, market=_mkt(9994), own_orders=[], town=town, step=2)
    assert iv["WHEAT"]["buy"][0] == 6
    assert iv["WHEAT"]["sell"][0] == 0


def test_tracker_adds_back_deterministic_town_consumption():
    """Town demand also drains inventory. If it were not ADDED BACK, the tracker
    would misread town consumption as the opponent BUYING."""
    tr = OpponentTracker()
    town = {"unlocked_shops": ["BAKERY"]}        # ["EGG","WHEAT"] -> -1 WHEAT
    tr.update({"money": 3000}, market=_mkt(10000), own_orders=[], town=town, step=4)
    iv = tr.update({"money": 3000}, market=_mkt(9999), own_orders=[], town=town, step=5)
    assert iv["WHEAT"]["buy"][0] == 0            # NOT 1 -- that -1 was the town
    assert iv["WHEAT"]["sell"][0] == 0


def test_town_consume_units_matches_env_rules():
    # Pinned to 1.32.6: shop interval 4, center interval 24 (was 12), center
    # demand FLAT at 1 unit/product/event (the day-threshold ramp is deleted).
    # step 4: shop cadence only (4 % 4 == 0, 4 % 24 != 0)
    assert town_consume_units("WHEAT", 4, ["BAKERY"]) == 1
    assert town_consume_units("WHEAT", 4, ["YARN_STORE"]) == 0      # WOOL only
    assert town_consume_units("WOOL", 4, ["YARN_STORE"]) == 2       # single-product x2
    # step 12 is NO LONGER a center event under the 24-turn interval.
    assert town_consume_units("WHEAT", 12, []) == 0
    # step 24 is both a shop and a center event; center contributes exactly 1.
    assert town_consume_units("WHEAT", 24, []) == 1
    assert town_consume_units("WHEAT", 24, ["BAKERY"]) == 2         # center + shop
    # FERTILIZER is excluded from TOWN_CENTER_PRODUCTS and sold by no shop
    assert town_consume_units("FERTILIZER", 24, ["BAKERY"]) == 0
    assert town_consume_units("WHEAT", 5, ["BAKERY"]) == 0          # off-cadence


def test_town_consume_center_term_does_not_ramp_with_day():
    """Drift guard: under 1.32.4 the center term stepped 1 -> 2 (day 10) -> 4
    (day 20). If that ramp ever comes back, the E6 residual silently over-states
    town demand late season and reads as opponent selling."""
    for step in (24, 24 * 10, 24 * 20, 24 * 29):
        assert town_consume_units("WHEAT", step, []) == 1, step


def test_town_consume_counts_duplicate_shop_instances():
    """unlocked_shops is a multiset in 1.32.6; deduping would under-count."""
    assert town_consume_units("WHEAT", 4, ["BAKERY", "BAKERY"]) == 2
    assert town_consume_units("WOOL", 4, ["YARN_STORE"] * 3) == 6


def test_tracker_floor_blinds_sell_side_only():
    """At the price floor a SELL no longer increments inventory
    (kaggriculture.py:636), so supply becomes unobservable and the sell bound
    must fall back to the prior. BUY_PRODUCT still decrements, so the buy side
    stays exact.

    Replaces the old `floor_rule_narrows` test, which was a false green: it used
    inventory 1e9, which prices at 8 -- not the floor (1) -- so the branch it
    claimed to cover never executed, and it asserted `<= prior`, which the
    untouched prior satisfies trivially.
    """
    saturated = 11000                        # FERTILIZER curve is linear above I0
    assert price_for("FERTILIZER", 10000) > _PRICE_FLOOR
    assert price_for("FERTILIZER", saturated) <= _PRICE_FLOOR
    tr = OpponentTracker()
    town = {"unlocked_shops": []}
    tr.update({"money": 3000}, market=_mkt(fert=saturated), own_orders=[],
              town=town, step=1)
    iv = tr.update({"money": 3000}, market=_mkt(fert=saturated - 3), own_orders=[],
                   town=town, step=2)
    assert iv["FERTILIZER"]["buy"][0] == 3                            # still exact
    assert iv["FERTILIZER"]["sell"][1] == _PRIOR_WIDTH["FERTILIZER"]  # supply blind


def test_tracker_never_exceeds_prior_width():
    """Money-only mode may widen but must stay within the uninformed prior, or
    the width criterion could be 'met' against an inflated baseline."""
    tr = OpponentTracker()
    tr.update({"money": 3000})
    iv = tr.update({"money": 1})             # huge spend, no market signal
    for p in ("WHEAT", "FERTILIZER"):
        assert iv[p]["buy"][1] <= _PRIOR_WIDTH[p]
        assert iv[p]["sell"][1] <= _PRIOR_WIDTH[p]


def test_start_new_window_keeps_inventory_baseline():
    """A day boundary must not drop the straddling transition: resetting the
    accumulators has to preserve _prev_inv/_pending."""
    tr = OpponentTracker()
    town = {"unlocked_shops": []}
    tr.update({"money": 3000}, market=_mkt(10000), own_orders=[], town=town, step=1)
    tr.start_new_window()
    iv = tr.update({"money": 3000}, market=_mkt(10009), own_orders=[], town=town, step=2)
    assert iv["WHEAT"]["sell"][0] == 9       # would be 0 if the baseline was lost


def test_live_policy_resets_tracker_after_folding_day_boundary(monkeypatch):
    from src.agent.policy import _Session, _track_opponent
    from src.agent.state_parser import GameState

    observation = {
        "player": 0, "day": 1, "hour": 0, "step": 24,
        "farms": [{"money": 3000}, {"money": 3000}],
        "private": {}, "market": _mkt(10000), "town": {"unlocked_shops": []},
    }
    state = GameState(observation)
    session = _Session(24)
    tracker = session.tracker()
    tracker._acc["WHEAT"]["buy"] = 99
    tracker.intervals["WHEAT"]["buy"] = [99, 123]
    _track_opponent(observation, state, {"market": []}, session)
    assert session.opp_window["WHEAT"].value["Q_buy_opp"][0] == 99
    assert tracker._acc["WHEAT"]["buy"] == 0
    assert tracker.intervals["WHEAT"]["buy"] == [0, _PRIOR_WIDTH["WHEAT"]]


# --- LED-008 shared procurement cost path -----------------------------------

def test_led008_shared_path_uses_opp_intervals():
    c = _C({"crops": {"WHEAT": 16}, "seed_cost": 320, "wheat_buy": 0, "fert_buy": 0})
    base = score_candidate(c)["shared_procurement_cost_path"]
    with_opp = score_candidate(c, opp_intervals=_opp(buy=(0, 50)))["shared_procurement_cost_path"]
    assert "WHEAT" in with_opp and with_opp["WHEAT"] != base.get("WHEAT", [])


def test_led008_opp_net_buy_raises_our_price():
    """Opponent net BUY drains the shared pool -> our procurement gets MORE
    expensive; net SELL makes it cheaper.

    A flipped sign still produces a path that merely 'differs' from the
    baseline, so only this directional inequality actually pins the direction.
    """
    c = _C({"crops": {"WHEAT": 16}, "seed_cost": 320, "wheat_buy": 0, "fert_buy": 0})

    def unit_price(buy, sell):
        r = score_candidate(c, opp_intervals=_opp(buy=(buy, buy), sell=(sell, sell)))
        return r["shared_procurement_cost_path"]["WHEAT"][0]

    neutral = unit_price(0, 0)
    assert unit_price(400, 0) > neutral      # LED-001 anchor: P(I0-400) = 45
    assert unit_price(0, 400) < neutral


def test_led008_wheat_buy_merges_instead_of_overwriting_opp():
    """Our own wheat_buy must MERGE with the opponent signal, not overwrite it.

    The overwrite dropped the opponent path in exactly the case where
    shared-pool competition matters most (we are buying the same product).
    """
    c = _C({"crops": {"WHEAT": 16}, "seed_cost": 320, "wheat_buy": 10, "fert_buy": 0})

    def path(buy):
        r = score_candidate(c, opp_intervals=_opp(buy=(buy, buy)))
        return r["shared_procurement_cost_path"]["WHEAT"]

    quiet, competing = path(0), path(400)
    assert len(quiet) == len(competing) == 10        # still OUR quantity
    assert sum(competing) > sum(quiet)               # opponent signal survived


def test_led008_fert_buy_merges_instead_of_overwriting_opp():
    c = _C({"crops": {"WHEAT": 16}, "seed_cost": 320, "wheat_buy": 0, "fert_buy": 4})

    def path(buy):
        r = score_candidate(c, opp_intervals=_opp(prod="FERTILIZER", buy=(buy, buy)))
        return r["shared_procurement_cost_path"]["FERTILIZER"]

    quiet, competing = path(0), path(200)
    assert len(quiet) == len(competing) == 4
    assert sum(competing) > sum(quiet)


def test_led008_tracker_output_feeds_score_candidate():
    """End-to-end: real tracker intervals must be consumable by the ledger."""
    tr = OpponentTracker()
    town = {"unlocked_shops": []}
    tr.update({"money": 3000}, market=_mkt(10000), own_orders=[], town=town, step=1)
    tr.update({"money": 3000}, market=_mkt(9950), own_orders=[], town=town, step=2)
    c = _C({"crops": {"WHEAT": 16}, "seed_cost": 320, "wheat_buy": 5, "fert_buy": 0})
    r = score_candidate(c, opp_intervals=tr.as_ledger_values())
    assert len(r["shared_procurement_cost_path"]["WHEAT"]) == 5


def test_confidence_is_direction_specific():
    tracker = OpponentTracker()
    tracker._conserved["WHEAT"] = True
    tracker.intervals["WHEAT"]["buy"] = [0, 24]
    tracker.intervals["WHEAT"]["sell"] = [0, _PRIOR_WIDTH["WHEAT"]]
    assert tracker.confidence("buy")["WHEAT"] > 0.9
    assert tracker.confidence("sell")["WHEAT"] == 0.0


def test_e6_wheat_pressure_changes_the_live_day_plan(monkeypatch):
    from src.agent.planner_day import decide
    from src.agent.state_parser import GameState

    tiles = [[None] * 10 for _ in range(10)]
    state = GameState({
        "player": 0, "day": 5, "hour": 0, "step": 120,
        "farms": [{"money": 3000, "tiles": tiles, "farmer": [4, 4],
                   "hands": [], "unlocked_quadrants": ["NW"]}],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
        "market": {}, "town": {},
    })
    monkeypatch.setattr("src.agent.planner_day._land_winner_buy", lambda **_: 0)
    monkeypatch.setattr("src.agent.planner_day._load_animal_cfg", lambda: {"enable": False})
    from src.agent.strategy import L_E6_CONSUMER, temporary_overrides
    with temporary_overrides(layers={L_E6_CONSUMER: True}):
        neutral = decide(state, opp_intervals=_opp(buy=(0, 0), sell=(0, 0)))
        pressure = decide(state, opp_intervals=_opp(buy=(50, 50), sell=(0, 0)))
    assert pressure["plant_caps"]["WHEAT"] == neutral["plant_caps"]["WHEAT"] + 5
    assert pressure["plant_caps"]["MELON"] == neutral["plant_caps"]["MELON"] - 5
