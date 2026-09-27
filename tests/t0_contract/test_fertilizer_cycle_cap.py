"""Check the plant-cycle cap arithmetic behind gate G0 against what the pinned engine actually pays.

The bound of CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927 rests on one claim: fertilising a cycle buys
min(events, max_yield - base - events) extra units, so a crop that would fill its cycle anyway buys none.
That claim was wrong in the first version of the reader, which counted every watered day with room left and
reported 10,908 coins a season mostly from wheat and melon cycles that were already going to reach their
cap. These are the cases that decision turns on, read against CROPS from the installed engine.
"""
from __future__ import annotations

import sys
from pathlib import Path

from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.experiments.results.fertilizer_spend_versus_sell_20260927.bound_cycle_cap import (  # noqa: E402
    cycles_for_plant, produces_that_day, split_cycles)


def event(day, yield_at_dusk, watered=True, fertilized=False):
    return {"day": day, "yield_at_dusk": yield_at_dusk, "watered": watered, "in_window": True,
            "fertilized_active": fertilized, "price": 25.0}


def test_wheat_harvests_four_units_unfertilised_and_six_when_every_day_is_fertilised():
    """Three production waterings, one unit already on the tile at planting, cap six."""
    cycle = [event(2, 2), event(3, 3), event(4, 4)]
    extra, events, _ = cycles_for_plant(CROPS["WHEAT"], cycle)
    assert events == 3
    assert extra == 2, "wheat 4 without fertiliser, 6 with, so the whole cycle is worth two extra units"


def test_carrot_gains_one_unit_and_no_more():
    cycle = [event(2, 2), event(3, 3)]
    extra, events, _ = cycles_for_plant(CROPS["CARROT"], cycle)
    assert (events, extra) == (2, 1), "carrot goes 3 unfertilised to 4, which is its cap"


def test_a_melon_watered_through_its_whole_window_gains_nothing():
    """Melon caps at six and its window holds seven waterings, so fertiliser only moves the date."""
    cycle = [event(day, 2 + (day - 6)) for day in range(6, 11)]
    extra, events, _ = cycles_for_plant(CROPS["MELON"], cycle)
    assert events == 5
    assert extra == 0


def test_an_ongoing_cycle_that_would_fill_anyway_gains_nothing():
    cycle = [event(10 + 2 * step, step + 1) for step in range(4)]
    extra, events, unfinished = cycles_for_plant(CROPS["STRAWBERRY"], cycle)
    assert (events, extra, unfinished) == (4, 0, False)


def test_an_ongoing_cycle_cut_short_by_the_season_does_gain_units():
    cycle = [event(26, 1), event(28, 2)]
    extra, events, unfinished = cycles_for_plant(CROPS["STRAWBERRY"], cycle)
    assert (events, extra) == (2, 2)
    assert unfinished is True, "a cycle still short of its cap at the end of the season is reported as a " \
                               "count, because the time it saves is not priced here"


def test_a_day_that_already_had_fertiliser_active_cannot_be_credited_again():
    cycle = [event(2, 3, fertilized=True), event(3, 4)]
    extra, events, _ = cycles_for_plant(CROPS["WHEAT"], cycle)
    assert events == 1, "the first day was already fertilised, so only the second is still available"


def test_the_production_windows_match_the_pinned_lifecycles():
    """Wheat and carrot produce on the days the source says, tomato and strawberry on their intervals."""
    assert [produces_that_day(CROPS["WHEAT"], day, 0) for day in (1, 2, 3, 4, 5)] == \
        [False, True, True, True, False]
    assert [produces_that_day(CROPS["CARROT"], day, 0) for day in (1, 2, 3, 4)] == \
        [False, True, True, False]
    assert [produces_that_day(CROPS["TOMATO"], day, 0) for day in (7, 8, 9, 10, 11)] == \
        [True, True, True, True, False], "tomato stops once it has had its four production events"
    assert [produces_that_day(CROPS["STRAWBERRY"], day, 0)
            for day in (9, 10, 11, 12, 13, 15, 16, 17)] == \
        [True, False, True, False, True, True, False, False], \
        "strawberry fires every second day from day nine and stops after its fourth event"


def test_a_drop_in_yield_units_at_dusk_is_read_as_a_harvest_boundary():
    records = [event(10, 1), event(12, 2), event(14, 1), event(16, 2)]
    cycles = split_cycles(records)
    assert [len(cycle) for cycle in cycles] == [2, 2]
