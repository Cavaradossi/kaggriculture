"""T1 handle test for CARD-LOCKED-QUADRANT-ASK-20260921.

The shipped tape buys two of the three paid quadrants and never asks for the third, and the S0 census
shows every unlocked tile on this plan is already worked. Before spending a season on a chain that
would farm the last quadrant, drive the pinned engine's own helpers on a synthetic state and ask the
three questions that could make the whole idea moot:

  does a locked tile really refuse a field verb while still letting a unit walk over it;
  does buying the third quadrant really clear its 25 tiles;
  can a unit plant, water and harvest there afterwards.

Same convention as test_crop_lifecycle.py: the engine is the oracle, and the source hash is pinned so
a drifted version fails here rather than licensing a plan built on behaviour that has moved.
"""
import hashlib
import json
from pathlib import Path

import pytest

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

CAPS = json.loads(Path("src/agent/params/caps.json").read_text())
BOARD = 10
TPD = 24
SE_TILE = (7, 7)


@pytest.fixture(autouse=True)
def _pinned_engine():
    src = Path(kg.__file__).read_bytes()
    assert hashlib.sha256(src).hexdigest() == CAPS["source_hash"], (
        "engine source hash drifted from caps.json; the locked-quadrant handle must be re-verified "
        "before any plan relies on it")


def _unit_on(pos, money=10_000):
    farm = kg._new_farm(BOARD, money)
    kg._set_farmer_position(farm, 0, pos)
    private = kg._new_private()
    private["seeds"]["WHEAT"] = 4
    return farm, private


def _tile(farm, pos):
    return farm["tiles"][pos[1]][pos[0]]


def _act(farm, private, action, day):
    kg._apply_unit_action(farm, private, 0, action, BOARD, day, TPD)


def test_a_locked_tile_refuses_planting_but_not_walking():
    farm, private = _unit_on(SE_TILE)
    assert _tile(farm, SE_TILE) == "LOCKED"
    _act(farm, private, ["PLANT", "WHEAT"], 0)
    assert _tile(farm, SE_TILE) == "LOCKED", "a locked tile must refuse a field verb"
    assert private["seeds"]["WHEAT"] == 4, "a refused PLANT must not consume the seed"

    _act(farm, private, ["EAST"], 0)
    assert tuple(farm["farmer"]) == (SE_TILE[0] + 1, SE_TILE[1]), (
        "movement onto locked ground is allowed, which is why S0 shows units standing on it already")

    # The engine reads bare direction verbs and treats anything else as a silent no-op, which is how
    # a wrong verb name looks like a working plan.
    _act(farm, private, ["MOVE_RIGHT"], 0)
    assert tuple(farm["farmer"]) == (SE_TILE[0] + 1, SE_TILE[1])



def test_the_three_paid_quadrants_cost_the_ladder_and_the_last_one_clears_its_tiles():
    farm, _private = _unit_on(SE_TILE, money=10_000)
    for expected in (1000, 2000, 4000):
        before = farm["money"]
        kg._do_buy_land(farm, BOARD)
        assert before - farm["money"] == expected

    assert sorted(farm["unlocked_quadrants"]) == ["NE", "NW", "SE", "SW"]
    assert _tile(farm, SE_TILE) is None
    still_locked = sum(1 for y in range(BOARD) for x in range(BOARD)
                       if _tile(farm, (x, y)) == "LOCKED")
    assert still_locked == 0, "all four quadrants unlocked leaves no locked tile"


def test_a_fourth_purchase_is_a_silent_no_op_at_any_cash():
    farm, _private = _unit_on(SE_TILE, money=99_000)
    for _ in range(3):
        kg._do_buy_land(farm, BOARD)
    money, quadrants = farm["money"], list(farm["unlocked_quadrants"])
    kg._do_buy_land(farm, BOARD)
    assert farm["money"] == money and farm["unlocked_quadrants"] == quadrants, (
        "the ladder is the whole map: there is no fourth quadrant to buy")


def test_the_newly_unlocked_ground_grows_and_harvests():
    farm, private = _unit_on(SE_TILE, money=10_000)
    for _ in range(3):
        kg._do_buy_land(farm, BOARD)

    _act(farm, private, ["PLANT", "WHEAT"], 0)
    planted = _tile(farm, SE_TILE)
    assert isinstance(planted, dict) and planted.get("kind") != "LOCKED", (
        "the tile must accept a planting once the quadrant is paid for")
    assert private["seeds"]["WHEAT"] == 3, "planting consumes exactly one seed"

    window = (kg.CROPS["WHEAT"]["max_yield_day"] + 1) // 2
    planted["watered_today"] = False
    _act(farm, private, ["WATER"], window)
    assert planted["yield_units"] >= 2

    _act(farm, private, ["HARVEST"], kg.CROPS["WHEAT"]["first_yield_day"])
    knapsack = kg._farmer_inventory(private, 0)
    assert knapsack.get("WHEAT", 0) >= 1, (
        "harvest on the last quadrant must put real units in the unit's hands")
