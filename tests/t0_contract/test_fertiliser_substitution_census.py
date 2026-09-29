"""Tests for the fertiliser-substitution census (CARD-ACTION-DIVERGENCE-IN-THIN-LOSSES-20260929, 4.51).

Why this exists: `docs/CLOSED_AXES.md` row 48 closes the fertiliser axis as
`DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER` - of 194.4 crops a season only 3.2 fired, because
the wrapper may only act on a hand that was ALREADY idle in that step. The top pool's own games record
188.9 FERTILIZE actions a season per seat with FEWER workers and LESS idle time than ours, so they are not
waiting for free hands - they are substituting the verb. Nobody here has counted substitution chances, so
the closure's scope was assumed rather than measured.

Shape read off the pinned engine, not guessed:
  L292 `_farmer_inventory`: "Inventories list is [main_farmer, *hands]" - so unit index 0 is the farmer and
       a hand at `farm["hands"][i]` holds the bag at `private["inventories"][i + 1]`.
  L286-289: `farm["farmer"]` is the farmer's position, `farm["hands"][idx - 1]` a hired hand's.
  L475-481 FERTILIZE: needs a PLANT tile underfoot and one FERTILIZER taken from THAT unit's bag, and sets
       `fertilized_until_day = max(existing, day + 2)` - cover runs for three days, so re-applying to a tile
       that is still covered today is a real action, not a wasted one.
  L442: `bonus = 2 if fertilized_until_day >= day else 1` - what the cover is worth.

These tests also pin the first version's failure: hand `i` was matched against unit `i`'s bag, which made a
pool with 188.9 fertilise actions a season report `fired = 0.0`. The known-answer rule below is what catches
that class of mistake, so it stays in the instrument, not just here.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import fertiliser_substitution_census as sub


def _crop(cover=9, kind="PLANT"):
    return {"kind": kind, "crop": "STRAWBERRY", "planted_day": 5, "fertilized_until_day": cover,
            "watered_today": True, "yield_units": 3, "max_lifespan_step": 60}


def _episode(farmer_action=None, hand_actions=(), bags=(), tiles=None, shed=None, day=10,
             farmer_at=(0, 0), hand_at=((1, 0),)):
    """One seat, one step. `bags` is the engine's list: index 0 is the farmer, then one per hand."""
    return {"steps": [[{
        "action": {"farmer": farmer_action or ["PASS"], "hands": [list(a) for a in hand_actions],
                   "market": []},
        "observation": {"day": day,
                        "farms": [{"farmer": list(farmer_at), "hands": [list(p) for p in hand_at],
                                   "tiles": tiles if tiles is not None else [[_crop()]],
                                   "money": 1000.0, "unlocked_quadrants": ["NW"]}],
                        "private": {"shed": dict(shed or {}),
                                    "inventories": [dict(bag) for bag in bags], "seeds": {}}},
        "reward": 0, "status": "ACTIVE"}]]}


def test_a_hand_that_could_fertilise_but_chooses_another_verb_is_a_substitution_chance():
    # The hand holds fertiliser, stands on a crop whose cover has lapsed, and spends the step watering.
    episode = _episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}],
                       tiles=[[None, _crop(cover=9)]])
    out = sub.census(episode, seat=0)
    assert out["chances"] == 1
    assert out["chance_verbs"] == {"WATER": 1}
    assert out["fertilize_actions"] == 0


def test_the_farmer_is_a_unit_too_and_its_bag_is_index_zero():
    # `private["inventories"]` starts with the farmer, so a fertiliser-carrying farmer standing on a lapsed
    # crop is a chance even when no hired hand is anywhere near it.
    episode = _episode(farmer_action=["WATER"], hand_actions=[["PASS"]],
                       bags=[{"FERTILIZER": 1}, {}], tiles=[[_crop(cover=9), None]])
    out = sub.census(episode, seat=0)
    assert out["chances"] == 1
    assert out["chance_verbs"] == {"WATER": 1}


def test_a_step_that_fertilises_is_counted_as_an_action_not_as_a_missed_chance():
    episode = _episode(hand_actions=[["FERTILIZE"]], bags=[{}, {"FERTILIZER": 2}],
                       tiles=[[None, _crop(cover=9)]])
    out = sub.census(episode, seat=0)
    assert out["fertilize_actions"] == 1
    assert out["chances"] == 0
    assert out["fertilize_actions_taken_under_lapsed_cover"] == 1


def test_reapplying_to_a_tile_still_covered_today_is_a_real_action_not_a_waste():
    # Cover runs to day+2, so a tile covered through tomorrow still gains from being fertilised again:
    # the chance notion has to be "cover does not reach the end of the season", not "uncovered today".
    episode = _episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}],
                       tiles=[[None, _crop(cover=11)]])
    assert sub.census(episode, seat=0)["chances"] == 1


def test_a_unit_without_fertiliser_in_its_own_bag_gives_no_chance_however_live_the_crop():
    episode = _episode(hand_actions=[["WATER"]], bags=[{"FERTILIZER": 3}, {}],
                       tiles=[[None, _crop(cover=9)]])
    assert sub.census(episode, seat=0)["chances"] == 0


def test_locked_empty_pasture_and_out_of_range_cells_give_no_chance():
    for tiles in ([[None, "LOCKED"]], [[None, _crop(kind="EMPTY")]], [[None, _crop(kind="PASTURE")]],
                  [[None, None]]):
        episode = _episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}], tiles=tiles)
        assert sub.census(episode, seat=0)["chances"] == 0, tiles


def test_an_idle_unit_is_a_chance_and_is_reported_separately_from_a_substituted_one():
    # Row 48 counted only this case and found it rare; keeping the split is what lets the two readings be
    # compared instead of one silently replacing the other.
    episode = _episode(hand_actions=[["PASS"]], bags=[{}, {"FERTILIZER": 2}],
                       tiles=[[None, _crop(cover=9)]])
    out = sub.census(episode, seat=0)
    assert out["chances"] == 1
    assert out["chance_verbs"] == {"IDLE": 1}
