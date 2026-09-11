"""SKU lag12 overlay: yarn SKU choice, plus/minus 12 shift, order cap, fallback."""
from copy import deepcopy
from pathlib import Path

import pytest

from tools.guru_sku_lag12 import freeze_lookup
from tools.sku_lag12_overlay import (
    LAG_STEPS,
    MAX_ORDERS,
    OverlaySession,
    SAFE_ACTION,
    target_sku_for_shops,
    wrap_inner,
)

ROOT = Path(__file__).resolve().parents[2]
GURU_MAIN = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "oss-guru-economic-policy" / "main.py"
)
EXPECTED_MAIN = "02b1fee4b0e48027d4d3baeeb99518346f4fc5a14724cdb202d09a3425b15a79"


def _obs(step, shops, shed, player=0):
    return {
        "step": step,
        "player": player,
        "town": {"unlocked_shops": list(shops)},
        "private": {"shed": dict(shed), "inventories": [{}]},
        "farms": [{"farmer": [4, 4], "hands": [], "tiles": []}],
        "market": {"prices": {"STRAWBERRY": 50, "WOOL": 80, "MILK": 20}},
    }


def _tape_with(step, sku, qty):
    tape = [{"market": []} for _ in range(719)]
    tape[step] = {"market": [["SELL", sku, qty]]}
    return [tape] + [[{"market": []} for _ in range(719)] for _ in range(12)]


def _action(market, farmer=None, hands=None):
    return {
        "farmer": farmer or ["NORTH"],
        "hands": hands if hands is not None else [["PASS"]],
        "market": deepcopy(market),
    }


def test_no_yarn_targets_strawberry():
    assert target_sku_for_shops(["FARMERS_MARKET", "PET_CAFE"]) == "STRAWBERRY"
    assert target_sku_for_shops(["YARN_STORE", "BRUNCH_SPOT"]) == "WOOL"


def test_lag_zero_passthrough_keeps_workers_and_other_sells():
    session = OverlaySession(0, None, {})
    action = _action(
        [["SELL", "STRAWBERRY", 7], ["SELL", "MILK", 2]],
        farmer=["WATER"],
        hands=[["HARVEST"]],
    )
    out = session.apply(action, _obs(200, ["BAKERY", "PIZZA_SHOP"], {"STRAWBERRY": 7}))
    assert out["farmer"] == ["WATER"]
    assert out["hands"] == [["HARVEST"]]
    assert out["market"] == [["SELL", "STRAWBERRY", 7], ["SELL", "MILK", 2]]


def test_late_shifts_only_strawberry_when_no_yarn():
    session = OverlaySession(LAG_STEPS, None, {})
    shops = ["FARMERS_MARKET", "PET_CAFE"]
    inner = _action([
        ["SELL", "STRAWBERRY", 5],
        ["SELL", "WOOL", 3],
        ["SELL", "MILK", 1],
    ])
    now = session.apply(inner, _obs(200, shops, {"STRAWBERRY": 20, "WOOL": 20}))
    assert now["farmer"] == ["NORTH"]
    assert now["hands"] == [["PASS"]]
    assert ["SELL", "STRAWBERRY", 5] not in now["market"]
    assert ["SELL", "WOOL", 3] in now["market"]
    assert ["SELL", "MILK", 1] in now["market"]
    later = session.apply(
        _action([["SELL", "MILK", 4]]),
        _obs(212, shops, {"STRAWBERRY": 20, "WOOL": 20}),
    )
    assert ["SELL", "STRAWBERRY", 5] in later["market"]
    assert ["SELL", "MILK", 4] in later["market"]


def test_early_uses_tape_lookahead_and_drops_live_target_sku():
    tapes = _tape_with(212, "STRAWBERRY", 6)
    session = OverlaySession(-LAG_STEPS, tapes, {})
    shops = ["BAKERY", "PIZZA_SHOP"]
    out = session.apply(
        _action([["SELL", "STRAWBERRY", 9], ["SELL", "WOOL", 2]]),
        _obs(200, shops, {"STRAWBERRY": 6, "WOOL": 10}),
    )
    assert out["market"].count(["SELL", "STRAWBERRY", 6]) == 1
    assert ["SELL", "STRAWBERRY", 9] not in out["market"]
    assert ["SELL", "WOOL", 2] in out["market"]
    assert out["farmer"] == ["NORTH"]


def test_yarn_late_shifts_wool_only():
    session = OverlaySession(LAG_STEPS, None, {("YARN_STORE", "BRUNCH_SPOT"): 9})
    shops = ["YARN_STORE", "BRUNCH_SPOT"]
    now = session.apply(
        _action([["SELL", "WOOL", 8], ["SELL", "STRAWBERRY", 4]]),
        _obs(200, shops, {"WOOL": 8, "STRAWBERRY": 4}),
    )
    assert ["SELL", "WOOL", 8] not in now["market"]
    assert ["SELL", "STRAWBERRY", 4] in now["market"]
    later = session.apply(
        _action([]),
        _obs(212, shops, {"WOOL": 8, "STRAWBERRY": 4}),
    )
    assert ["SELL", "WOOL", 8] in later["market"]


def test_market_capped_at_ten_orders():
    session = OverlaySession(0, None, {})
    market = [["SELL", "MILK", 1] for _ in range(12)]
    out = session.apply(_action(market), _obs(10, ["BAKERY", "PIZZA_SHOP"], {}))
    assert len(out["market"]) == MAX_ORDERS


def test_inner_exception_returns_safe_action():
    def boom(_obs, _cfg=None):
        raise RuntimeError("inner failed")

    session = OverlaySession(-LAG_STEPS, None, {})
    out = wrap_inner(boom, session, _obs(200, ["BAKERY", "PIZZA_SHOP"], {}))
    assert out == SAFE_ACTION


def test_freeze_rejects_when_neither_beats_tape():
    def rows(config_id, ours, opps):
        out = []
        for seed, our, opp in zip(range(4), ours, opps):
            for _first in (True, False):
                out.append({
                    "config_id": config_id,
                    "seed": seed,
                    "our_reward": our,
                    "opp_reward": opp,
                    "status": "DONE",
                    "yarn_in_first_two": False,
                })
        return out

    early_rows = rows("early12", [1, 1, 1, 1], [2, 2, 2, 2])
    late_rows = rows("late12", [1, 1, 1, 1], [2, 2, 2, 2])
    freeze = freeze_lookup(
        early_rows, late_rows,
        {"paired_score": 0.0, "n": 4},
        {"paired_score": 0.0, "n": 4},
    )
    assert freeze["status"] == "DECIDED_REJECT"
    assert freeze["lookup"] == {"no_yarn": 0, "yarn": 0}


def test_freeze_constant_when_early_wins():
    early_rows = []
    late_rows = []
    for seed in range(4):
        for _first in (True, False):
            early_rows.append({
                "config_id": "early12",
                "seed": seed,
                "our_reward": 10,
                "opp_reward": 1,
                "status": "DONE",
                "yarn_in_first_two": seed >= 2,
            })
            late_rows.append({
                "config_id": "late12",
                "seed": seed,
                "our_reward": 1,
                "opp_reward": 10,
                "status": "DONE",
                "yarn_in_first_two": seed >= 2,
            })
    freeze = freeze_lookup(
        early_rows, late_rows,
        {"paired_score": 1.0, "n": 4},
        {"paired_score": 0.0, "n": 4},
    )
    assert freeze["status"] == "FROZEN_CONSTANT"
    assert freeze["lag"] == -LAG_STEPS
    assert freeze["config_id"] == "early12"


@pytest.mark.skipif(not GURU_MAIN.is_file(), reason="missing Guru extract")
def test_extract_hash_matches_pin():
    from tools.opponent_shelf import sha256_file

    assert sha256_file(GURU_MAIN) == EXPECTED_MAIN
