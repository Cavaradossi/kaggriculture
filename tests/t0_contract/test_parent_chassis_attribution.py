"""Check the paired attribution profile writer on a synthetic game.

The decomposition runs over every arm of every cluster, so a crash inside one rarely taken order
branch would otherwise only appear after several minutes of engine play. The branch that matters
here is a BUY_PRODUCT order: a previous revision of this file raised KeyError on exactly that
order, and no test caught it because the recorded games happened to be read with an older copy.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.parent_chassis_attribution import classify_verb, decompose  # noqa: E402


def _observation(money, shed=None, prices=None, hands=()):
    return {
        "farms": [{"money": money, "unlocked_quadrants": ["NW", "NE"], "hires_today": len(hands),
                   "hands": [[4, 4]] * len(hands)}],
        "private": {"shed": shed or {}},
        "market": {"prices": prices or {"WHEAT": 30}},
    }


def _step(observation, action):
    return [{"observation": observation, "action": action, "status": "ACTIVE", "reward": None}]


def test_a_buy_product_order_is_counted_without_rederiving_its_cost():
    steps = [
        _step(_observation(900.0, {"WHEAT": 4}), None),
        _step(_observation(860.0, {"WHEAT": 1}),
              {"farmer": ["WATER"], "hands": [],
               "market": [["BUY_PRODUCT", "WHEAT", 3], ["SELL", "WHEAT", 9], ["HIRE"]]}),
        _step(_observation(850.0, {"WHEAT": 6}), {"farmer": ["PASS"], "hands": [["PASS"]],
                                                  "market": []}),
    ]
    profile = decompose(steps, 0)
    day = profile[0]["market"]
    assert day["buy_wheat"] == 3
    assert day["sell_units"]["WHEAT"] == 9
    assert day["sell_fills"]["WHEAT"] == 4
    assert day["sell_value_quoted"] == 4 * 30
    assert day["orders_used"] == 3
    assert "cash_out_unresolved" not in day
    assert profile[0]["verbs"]["WATER"] == 1


def test_verb_classes_separate_movement_from_work_a_worker_can_do_where_it_stands():
    assert classify_verb("NORTH") == "movement"
    assert classify_verb("PLANT") == "needs_different_tile"
    assert classify_verb("HARVEST") == "in_place"
    assert classify_verb("BUILD_COOP") == "needs_different_tile"
    assert classify_verb("PASS") == "other"
