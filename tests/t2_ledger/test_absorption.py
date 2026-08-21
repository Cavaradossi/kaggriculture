"""T2 ledger correctness for the town absorption row (BLUEPRINT §3.4 / E4 gate).

Pure unit tests (no kaggle_environments needed): the daily_absorption model
and the ledger-derived absorption_row. The model is verified against the live
environment in tests/t1_capability/test_cap_town_boundary.py.

Numbers here are pinned to kaggle-environments==1.32.6, where the town center
demand is FLAT (1 unit/product/event) on a 24-turn interval -- i.e. 1/day, down
from the 1.32.4 ramp of up to 4 x 2 events = 8/day.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.agent.ledger.absorption import (
    daily_absorption, shop_multiplier, unlocked_instance_count,
)
from src.agent.ledger.core import absorption_row
from src.agent.consumption import can_score, can_enter_param_grid

from src.agent.constants import SHOPS as SHOPS_KEYS

ALL_SHOPS = ["PIZZA_SHOP", "BRUNCH_SPOT", "PET_CAFE", "BAKERY",
             "FARMERS_MARKET", "SMOOTHIE_SHOP", "ICE_CREAM_SHOP", "YARN_STORE"]

CENTER_PER_DAY = 1      # 1 unit/product/event x (24 turns / 24-turn interval)
SHOP_EVENTS_PER_DAY = 6  # 24 turns / 4-turn interval


def test_center_demand_is_flat_and_day_independent():
    """TOWN-003 (rewritten for 1.32.6): the day-threshold ramp is GONE.

    This is the assertion that would have caught the 1.32.4 -> 1.32.6 drift: the
    old model returned 2/4/8 per day here depending on `day`.
    """
    for day in (0, 9, 10, 19, 20, 21, 29):
        assert daily_absorption("WHEAT", day, []) == CENTER_PER_DAY, day


def test_daily_absorption_town_only():
    # No shops unlocked: only the town center contributes (1 event/day, 1 unit).
    assert daily_absorption("WHEAT", 0, []) == 1
    assert daily_absorption("EGG", 9, []) == 1
    assert daily_absorption("MELON", 9, []) == 1


def test_daily_absorption_at_expected_cap_composition():
    """§3.4 endpoints under the mean-field composition (one instance per shop),
    which is E[multiset] once MAX_SHOP_INSTANCES draws have landed."""
    d = 20
    assert daily_absorption("WHEAT", d, ALL_SHOPS) == 31        # 5 shops x 6 + 1
    assert daily_absorption("EGG", d, ALL_SHOPS) == 13          # 2 x 6 + 1
    assert daily_absorption("CARROT", d, ALL_SHOPS) == 19       # (2+1) x 6 + 1
    assert daily_absorption("MILK", d, ALL_SHOPS) == 19         # 3 x 6 + 1
    assert daily_absorption("WOOL", d, ALL_SHOPS) == 13         # 2 x 6 + 1
    assert daily_absorption("STRAWBERRY", d, ALL_SHOPS) == 25   # 4 x 6 + 1
    assert daily_absorption("TOMATO", d, ALL_SHOPS) == 13       # 2 x 6 + 1
    assert daily_absorption("MELON", d, ALL_SHOPS) == 1         # no shop stocks it
    assert daily_absorption("FERTILIZER", d, ALL_SHOPS) == 0


def test_absorption_is_day_independent_given_the_same_shops():
    """Nothing in 1.32.6 absorption depends on `day` any more; the parameter is
    retained only because callers key scenarios off it."""
    for p in ("WHEAT", "CARROT", "WOOL", "MELON"):
        assert daily_absorption(p, 0, ALL_SHOPS) == daily_absorption(p, 29, ALL_SHOPS)


def test_shop_multiplier_single_vs_multi():
    # TOWN-005: single-product shop consumes 2/event, multi-product 1/event.
    assert shop_multiplier("PET_CAFE") == 2      # [CARROT]
    assert shop_multiplier("YARN_STORE") == 2    # [WOOL]
    assert shop_multiplier("FARMERS_MARKET") == 1
    assert shop_multiplier("NOT_A_SHOP") == 0
    # PET_CAFE is single-product ([CARROT]) -> 2*6 = 12.
    assert daily_absorption("CARROT", 0, ["PET_CAFE"]) == 1 + 12
    # FARMERS_MARKET is multi-product (incl CARROT) -> 1*6 = 6.
    assert daily_absorption("CARROT", 0, ["FARMERS_MARKET"]) == 1 + 6
    assert daily_absorption("CARROT", 0, ["PET_CAFE", "FARMERS_MARKET"]) == 1 + 12 + 6
    # Product not stocked by a shop -> 0 contribution from that shop.
    assert daily_absorption("WHEAT", 0, ["PET_CAFE"]) == 1


def test_duplicate_shop_instances_consume_independently():
    """1.32.6 unlocks WITH replacement, so unlocked_shops is a MULTISET.

    Deduplicating it would silently under-count demand by up to 8x. Seed 0 really
    does end the season holding BAKERY x3 + YARN_STORE x2.
    """
    assert daily_absorption("CARROT", 0, ["PET_CAFE", "PET_CAFE"]) == 1 + 24
    assert daily_absorption("WHEAT", 0, ["BAKERY"] * 3) == 1 + 18
    seed0_final = ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "SMOOTHIE_SHOP",
                   "PET_CAFE", "BAKERY", "YARN_STORE", "BAKERY"]
    assert len(seed0_final) == 8 and len(set(seed0_final)) == 5
    # WHEAT: BAKERY x3 + FARMERS_MARKET x1 = 4 instances x 1 x 6 events.
    assert daily_absorption("WHEAT", 24, seed0_final) == 1 + 24
    # WOOL: YARN_STORE x2, single-product -> 2 x 2 x 6.
    assert daily_absorption("WOOL", 24, seed0_final) == 1 + 24


def test_expected_cap_composition_is_one_of_each_shop():
    """Guards ledger.core._EXPECTED_SHOPS_AT_CAP.

    Each of the MAX_SHOP_INSTANCES unlock draws is uniform over SHOPS, so
    E[multiplicity of shop s] = MAX_SHOP_INSTANCES / len(SHOPS). That equals
    exactly 1 only because the engine happens to cap instances at the number of
    distinct shops. If upstream ever changes either number, the mean-field
    scenario stops being "one copy of each" and core must be recomputed.
    """
    from src.agent.constants import MAX_SHOP_INSTANCES
    from src.agent.ledger.core import _EXPECTED_SHOPS_AT_CAP
    assert MAX_SHOP_INSTANCES == len(SHOPS_KEYS)
    assert sorted(_EXPECTED_SHOPS_AT_CAP) == sorted(SHOPS_KEYS)
    assert len(_EXPECTED_SHOPS_AT_CAP) == MAX_SHOP_INSTANCES


def test_unlocked_instance_count_ramp_and_cap():
    # One instance per 3 days, capped at MAX_SHOP_INSTANCES=8 (reached day 24).
    assert unlocked_instance_count(0) == 0
    assert unlocked_instance_count(2) == 0
    assert unlocked_instance_count(3) == 1
    assert unlocked_instance_count(20) == 6
    assert unlocked_instance_count(23) == 7
    assert unlocked_instance_count(24) == 8
    assert unlocked_instance_count(29) == 8   # cap holds, no 9th instance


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
