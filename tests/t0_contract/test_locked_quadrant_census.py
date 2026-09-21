"""The S0 census of CARD-LOCKED-QUADRANT-ASK-20260921 reimplements three engine facts. If any of the
three is wrong the census tells the card to build on a quadrant that is not really there, is not really
reachable at that price, or cannot really mature in the time left.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from kaggle_environments.envs.kaggriculture.kaggriculture import (  # noqa: E402
    CROPS, LAND_ORDER, LAND_PRICES, _quadrant_of)

from tools.locked_quadrant_census import TURNS_PER_DAY, quadrant_of  # noqa: E402


def test_the_census_slices_the_board_the_way_the_engine_does():
    for size in (10, 8):
        for y in range(size):
            for x in range(size):
                assert quadrant_of(x, y, size) == _quadrant_of(x, y, size), (x, y, size)


def test_the_locked_quadrant_is_the_one_the_tape_never_asks_for():
    assert LAND_ORDER == ["NE", "SW", "SE"]
    assert LAND_PRICES[len(LAND_ORDER) - 1] == 4000


def test_a_crop_counts_as_mature_only_when_its_first_yield_fits():
    def maturing(days_left):
        return sorted(crop for crop, table in CROPS.items()
                      if table["first_yield_day"] <= days_left)

    assert "STRAWBERRY" in maturing(18) and "MELON" in maturing(18)
    assert "WHEAT" in maturing(2) and "CARROT" in maturing(2)
    assert maturing(1) == [], "nothing yields inside a single day, so an unfunded late season must fail"



def test_a_day_is_twenty_four_steps():
    assert TURNS_PER_DAY == 24
