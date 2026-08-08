"""T2 ledger correctness for the town absorption row (BLUEPRINT §3.4 / E4 gate).

Pure unit tests (no kaggle_environments needed): the daily_absorption model
and the ledger-derived absorption_row. The model is verified against the live
environment in tests/t1_capability/test_cap_town_boundary.py.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.agent.ledger.absorption import (
    daily_absorption, center_demand_mult,
)
from src.agent.ledger.core import absorption_row
from src.agent.consumption import can_score, can_enter_param_grid

ALL_SHOPS = ["PIZZA_SHOP", "BRUNCH_SPOT", "PET_CAFE", "BAKERY",
             "FARMERS_MARKET", "SMOOTHIE_SHOP", "ICE_CREAM_SHOP", "YARN_STORE"]


def test_center_demand_mult_thresholds():
    # TOWN-003: day10/day20 step up; TOWN_CENTER_DEMAND_SCHEDULE=(20,4),(10,2),(0,1)
    assert center_demand_mult(0) == 1
    assert center_demand_mult(9) == 1
    assert center_demand_mult(10) == 2
    assert center_demand_mult(19) == 2
    assert center_demand_mult(20) == 4
    assert center_demand_mult(21) == 4


def test_daily_absorption_town_only():
    # No shops unlocked: only the town center contributes (2 events/day).
    assert daily_absorption("WHEAT", 0, []) == 2
    assert daily_absorption("EGG", 9, []) == 2
    assert daily_absorption("MELON", 9, []) == 2


def test_daily_absorption_full_unlock_matches_table():
    # Reproduces the §3.4 "全解锁且 day20 后" endpoints exactly.
    d = 20
    assert daily_absorption("WHEAT", d, ALL_SHOPS) == 38
    assert daily_absorption("EGG", d, ALL_SHOPS) == 20
    assert daily_absorption("CARROT", d, ALL_SHOPS) == 26
    assert daily_absorption("MILK", d, ALL_SHOPS) == 26
    assert daily_absorption("WOOL", d, ALL_SHOPS) == 20
    assert daily_absorption("STRAWBERRY", d, ALL_SHOPS) == 32
    assert daily_absorption("TOMATO", d, ALL_SHOPS) == 20
    assert daily_absorption("MELON", d, ALL_SHOPS) == 8
    assert daily_absorption("FERTILIZER", d, ALL_SHOPS) == 0


def test_shop_multiplier_single_vs_multi():
    # TOWN-005: single-product shop consumes 2/event, multi-product 1/event.
    # day0 center = 1 * 2 events = 2; shop events = 6/day.
    # PET_CAFE is single-product ([CARROT]) -> 2*6 = 12.
    assert daily_absorption("CARROT", 0, ["PET_CAFE"]) == 2 + 12
    # FARMERS_MARKET is multi-product (incl CARROT) -> 1*6 = 6.
    assert daily_absorption("CARROT", 0, ["FARMERS_MARKET"]) == 2 + 6
    # Both shops -> 2 + 12 + 6.
    assert daily_absorption("CARROT", 0, ["PET_CAFE", "FARMERS_MARKET"]) == 2 + 12 + 6
    # Product not stocked by a shop -> 0 contribution from that shop.
    assert daily_absorption("WHEAT", 0, ["PET_CAFE"]) == 2  # PET_CAFE has no WHEAT


def test_fertilizer_has_no_town_demand():
    # TOWN_CENTER_PRODUCTS excludes FERTILIZER; no shop stocks it either.
    assert daily_absorption("FERTILIZER", 0, []) == 0
    assert daily_absorption("FERTILIZER", 20, ALL_SHOPS) == 0


def test_absorption_row_is_ledger_derived_score_only():
    # §6 gate: ledger-derived + score_only so it can be a screening anchor but
    # MUST NOT enter param_grid (consumption layer rejects it there).
    row = absorption_row("WHEAT", 5, ["BAKERY"])
    assert row.provenance.value == "ledger-derived"
    assert row.usage.value == "score_only"
    assert row.cap_id == "CAP_TOWN_BOUNDARY"
    assert row.value["daily_absorption"] == daily_absorption("WHEAT", 5, ["BAKERY"])
    # can_score admits score_only ledger-derived; can_enter_param_grid rejects it.
    assert can_score(row) is True
    assert can_enter_param_grid(row) is False
