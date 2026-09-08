"""T1 differential tests for MODELING B.2 P1 bullet #3:
"crop production count, un-harvested decay, and the fertilizer effect boundary".

These drive the pinned engine's own helpers rather than re-implementing them, so
a version bump that changes the crop lifecycle fails here instead of silently
invalidating the ledger's yield assumptions.

Why T1 and not T2: nothing here reads `src/agent/ledger`. These are statements
about the *engine*, exactly like `test_runtime_capabilities.py`. The ledger consumes the
numbers proven here; T2 checks the ledger's arithmetic on top of them.
"""
import json
from pathlib import Path

import pytest

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

CAPS = json.loads(Path("src/agent/params/caps.json").read_text())

BOARD = 10
TPD = 24


@pytest.fixture(autouse=True)
def _pinned_engine():
    """Every assertion below is version_specific; refuse to run against a drifted
    engine rather than reporting a green that means nothing."""
    import hashlib

    src = Path(kg.__file__).read_bytes()
    assert hashlib.sha256(src).hexdigest() == CAPS["source_hash"], (
        "engine source hash drifted from caps.json; re-verify MODELING B.3 "
        "before trusting these crop-lifecycle assertions"
    )


def _farm_with(crop, day=0):
    """A farm whose farmer stands on a freshly planted `crop` tile."""
    farm = kg._new_farm(BOARD, 1000)
    fx, fy = farm["farmer"]
    farm["tiles"][fy][fx] = kg._new_plant(crop, day, TPD)
    return farm, (fx, fy)


def _act(farm, private, action, day):
    kg._apply_unit_action(farm, private, 0, action, BOARD, day, TPD)


def _tile(farm, pos):
    return farm["tiles"][pos[1]][pos[0]]


# --- one-time crops: yield accrues on WATER, inside a window ----------------

def test_onetime_yield_only_accrues_inside_the_water_window():
    """CROP-PROD-001. WHEAT max_yield_day=4 -> window_start=(4+1)//2=2, so
    watering on day 0/1 must NOT add yield; day 2 must."""
    cd = kg.CROPS["WHEAT"]
    assert (cd["max_yield_day"] + 1) // 2 == 2 and not cd["ongoing"]

    farm, pos = _farm_with("WHEAT", day=0)
    private = kg._new_private()
    base = _tile(farm, pos)["yield_units"]

    for day in (0, 1):
        _tile(farm, pos)["watered_today"] = False
        _act(farm, private, ["WATER"], day)
        assert _tile(farm, pos)["yield_units"] == base, f"day {day} is pre-window"

    _tile(farm, pos)["watered_today"] = False
    _act(farm, private, ["WATER"], 2)
    assert _tile(farm, pos)["yield_units"] == base + 1


def test_onetime_water_past_max_yield_day_adds_nothing():
    """CROP-PROD-002. The window is closed-closed; day max_yield_day+1 is out."""
    farm, pos = _farm_with("WHEAT", day=0)
    private = kg._new_private()
    _tile(farm, pos)["watered_today"] = False
    _act(farm, private, ["WATER"], kg.CROPS["WHEAT"]["max_yield_day"] + 1)
    assert _tile(farm, pos)["yield_units"] == 1  # planting seed unit only


def test_onetime_fertilizer_doubles_the_water_bonus():
    """CROP-FERT-001. Inside the window, fertilized water is +2 instead of +1."""
    farm, pos = _farm_with("WHEAT", day=0)
    private = kg._new_private()
    inv = kg._farmer_inventory(private, 0)
    inv["FERTILIZER"] = 1

    _act(farm, private, ["FERTILIZE"], 2)
    assert _tile(farm, pos)["fertilized_until_day"] == 4  # day, day+1, day+2
    assert "FERTILIZER" not in inv, "FERTILIZE must consume exactly one unit"

    before = _tile(farm, pos)["yield_units"]
    _tile(farm, pos)["watered_today"] = False
    _act(farm, private, ["WATER"], 2)
    assert _tile(farm, pos)["yield_units"] == before + 2


def test_fertilizer_window_is_three_days_inclusive_then_expires():
    """CROP-FERT-002. FERTILIZE on day d covers d, d+1, d+2 -- and not d+3."""
    farm, pos = _farm_with("WHEAT", day=0)
    private = kg._new_private()
    kg._farmer_inventory(private, 0)["FERTILIZER"] = 1
    _act(farm, private, ["FERTILIZE"], 2)

    # day 4 is the last covered day and is still inside the yield window (<=4).
    tile = _tile(farm, pos)
    tile["yield_units"] = 0
    tile["watered_today"] = False
    _act(farm, private, ["WATER"], 4)
    assert tile["yield_units"] == 2, "day+2 must still be fertilized"

    # Re-run the same water on an unfertilized clone at the same age: +1 only.
    farm2, pos2 = _farm_with("WHEAT", day=0)
    t2 = _tile(farm2, pos2)
    t2["yield_units"] = 0
    t2["watered_today"] = False
    _act(farm2, kg._new_private(), ["WATER"], 4)
    assert t2["yield_units"] == 1


def test_onetime_yield_is_capped_at_max_yield():
    """CROP-PROD-003. Repeated fertilized waters never exceed max_yield."""
    cd = kg.CROPS["WHEAT"]
    farm, pos = _farm_with("WHEAT", day=0)
    private = kg._new_private()
    tile = _tile(farm, pos)
    for day in range(2, cd["max_yield_day"] + 1):
        tile["fertilized_until_day"] = day  # keep it permanently fertilized
        tile["watered_today"] = False
        _act(farm, private, ["WATER"], day)
    assert tile["yield_units"] == cd["max_yield"]


# --- ongoing crops: yield accrues at end of day -----------------------------

def test_ongoing_production_stops_after_max_yield_events():
    """CROP-PROD-004. TOMATO: interval=1, max_yield=4 -> exactly 4 production
    events, then the schedule is exhausted even if watering continues."""
    cd = kg.CROPS["TOMATO"]
    assert cd["ongoing"] and cd["interval"] == 1

    farm, pos = _farm_with("TOMATO", day=0)
    tile = _tile(farm, pos)
    gains = []
    for day in range(0, 20):
        tile = _tile(farm, pos)
        if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
            break
        tile["watered_today"] = True          # keep it alive
        before = tile["yield_units"]
        kg._daily_refresh_plants(farm, day, TPD)
        tile = _tile(farm, pos)
        gains.append(tile["yield_units"] - before)
        tile["yield_units"] = 0               # harvest, so max_held never masks the cap

    assert sum(1 for g in gains if g > 0) == cd["max_yield"]


def test_ongoing_fertilizer_requires_water_that_same_day():
    """CROP-FERT-003. "Basic needs first": on a production day the fertilizer
    bonus applies only if the tile was watered that day."""
    farm, pos = _farm_with("TOMATO", day=0)
    tile = _tile(farm, pos)
    first = kg.CROPS["TOMATO"]["first_yield_day"]      # production at next_day-planted==8
    day = first - 1                                     # next_day == first

    tile["fertilized_until_day"] = day + 5
    tile["watered_today"] = True
    kg._daily_refresh_plants(farm, day, TPD)
    watered_gain = _tile(farm, pos)["yield_units"]

    farm2, pos2 = _farm_with("TOMATO", day=0)
    t2 = _tile(farm2, pos2)
    t2["fertilized_until_day"] = day + 5
    t2["watered_today"] = False
    t2["consecutive_unwatered"] = 0                     # avoid the weed path
    kg._daily_refresh_plants(farm2, day, TPD)
    dry_gain = _tile(farm2, pos2)["yield_units"]

    assert watered_gain == 2 and dry_gain == 1


# --- neglect and decay ------------------------------------------------------

def test_two_consecutive_unwatered_days_turn_the_plant_into_a_weed():
    """CROP-DECAY-001. `_new_plant` starts at consecutive_unwatered=1 (planting
    day counts as unwatered), so one further dry day already weeds the tile."""
    farm, pos = _farm_with("WHEAT", day=0)
    assert _tile(farm, pos)["consecutive_unwatered"] == 1
    kg._daily_refresh_plants(farm, 0, TPD)
    assert _tile(farm, pos) == {"kind": "WEED"}


def test_watering_resets_the_neglect_counter():
    """CROP-DECAY-002. Mutation guard for the test above: a watered day must
    clear the counter, otherwise every plant would weed on schedule."""
    farm, pos = _farm_with("WHEAT", day=0)
    _tile(farm, pos)["watered_today"] = True
    kg._daily_refresh_plants(farm, 0, TPD)
    tile = _tile(farm, pos)
    assert tile.get("kind") == "PLANT" and tile["consecutive_unwatered"] == 0


def test_unharvested_yield_decays_every_other_step_then_weeds():
    """CROP-DECAY-003. Past max_lifespan_step the tile sheds one unit every 2
    steps; at zero it becomes a WEED. This is the cost of not harvesting."""
    farm, pos = _farm_with("WHEAT", day=0)
    tile = _tile(farm, pos)
    tile["yield_units"] = 3
    mls = tile["max_lifespan_step"]
    assert mls == (0 + kg.CROPS["WHEAT"]["max_yield_day"] + 1) * TPD

    kg._decay_plants(farm, mls - 1)
    assert _tile(farm, pos)["yield_units"] == 3, "no decay before max_lifespan_step"

    seen = []
    for step in range(mls, mls + 8):
        kg._decay_plants(farm, step)
        t = _tile(farm, pos)
        seen.append(t["yield_units"] if t.get("kind") == "PLANT" else "WEED")

    # steps mls, mls+2, mls+4 decay; odd offsets are skipped.
    assert seen[:6] == [2, 2, 1, 1, "WEED", "WEED"]
