"""Tests for the verb-execution screen (§4.52, branch `exp/win/verb-execution-screen`).

The question is narrow: after this seat issued a non-PASS action for a unit, did ANYTHING local to that
unit change in the world - its position, its own bag, or the tile under it. The engine processes illegal
actions as silent no-ops, so a verb can be issued and simply not happen, and nothing in the replay says
so. This screen is the cheapest way to find out how often that is true, verb by verb.

The reading is an UPPER BOUND on silent rejection, and the tests keep that honest: an idempotent legal
action and another unit's edit of the same tile both land in the "nothing changed" bucket, so a defect
claim needs the per-verb drill-down and the known-answer control on FERTILIZE, not this tally alone.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import verb_execution_screen as screen


def _row(actions, positions, tiles, bags, day=10):
    farm = {"farmer": list(positions[0]), "hands": [list(p) for p in positions[1:]], "tiles": tiles,
            "money": 500.0, "unlocked_quadrants": ["NW"]}
    private = {"inventories": [dict(bag) for bag in bags], "shed": {}, "seeds": {}}
    return {"action": {"farmer": list(actions[0]), "hands": [list(a) for a in actions[1:]], "market": []},
            "observation": {"day": day, "farms": [farm, {}], "private": private}}


def _episode(before, after):
    """Two consecutive rows: the board the agent decided from, then the board after it landed.

    Row `i` of a real replay carries the action decided against row `i-1` together with the observation
    AFTER that action, so the unit's own prior state is read from `before` and its effect from `after`.
    """
    seen = {"observation": before["observation"]}
    return {"steps": [[seen, seen], [after, after]]}


def _tally(before, after):
    return screen.tally(_episode(before, after), seat=0)


def test_a_move_that_moves_the_unit_counts_as_executed():
    before = _row([["EAST"], ["PASS"]], [[0, 0], [3, 3]], [[None, {"kind": "DIRT"}]], [[], []])
    after = _row([["EAST"], ["PASS"]], [[1, 0], [3, 3]], [[None, {"kind": "DIRT"}]], [[], []])
    out = _tally(before, after)
    assert out["verbs"]["EAST"] == {"attempted": 1, "local_change": 1}
    assert out["refused_steps"] == 0


def test_an_action_that_changes_nothing_local_is_counted_as_a_silent_no_op():
    # The hand holds nothing, stands on plain dirt, and "harvests" it: no engine rule applies, so the
    # position, the bag and the tile are all identical in the next row.
    both = lambda: _row([["PASS"], ["HARVEST"]], [[0, 0], [1, 0]], [[None, {"kind": "DIRT"}]], [[], []])
    assert _tally(both(), both())["verbs"]["HARVEST"] == {"attempted": 1, "local_change": 0}


def test_a_bag_change_counts_even_when_the_unit_never_moves():
    before = _row([["PASS"], ["PICKUP", "WHEAT", 1]], [[0, 0], [1, 0]],
                  [[None, {"kind": "WHEAT"}]], [[], {}])
    after = _row([["PASS"], ["PICKUP", "WHEAT", 1]], [[0, 0], [1, 0]],
                 [[None, {"kind": "WHEAT"}]], [[], {"WHEAT": 1}])
    assert _tally(before, after)["verbs"]["PICKUP"] == {"attempted": 1, "local_change": 1}


def test_the_tile_under_the_unit_is_part_of_its_local_state():
    # Same position, same bag, but the crop underfoot lost a unit to the harvest: that is the effect.
    before = _row([["PASS"], ["HARVEST"]], [[0, 0], [1, 0]],
                  [[None, {"kind": "PLANT", "crop": "WHEAT", "yield_units": 3, "planted_day": 5}]],
                  [[], []])
    after = _row([["PASS"], ["HARVEST"]], [[0, 0], [1, 0]],
                 [[None, {"kind": "PLANT", "crop": "WHEAT", "yield_units": 2, "planted_day": 5}]],
                 [[], []])
    assert _tally(before, after)["verbs"]["HARVEST"] == {"attempted": 1, "local_change": 1}


def test_pass_is_never_an_attempt_because_a_pass_asking_for_nothing_got_nothing():
    both = lambda: _row([["PASS"], ["PASS"]], [[0, 0], [1, 0]], [[None, None]], [[], []])
    assert _tally(both(), both())["verbs"] == {}


def test_each_unit_of_the_step_is_scored_by_its_own_verb():
    before = _row([["WATER"], ["PASS"]], [[0, 0], [1, 0]],
                  [[{"kind": "PLANT", "crop": "WHEAT", "watered_today": False, "yield_units": 1,
                     "planted_day": 5}, None]], [[], []])
    after = _row([["WATER"], ["PASS"]], [[0, 0], [1, 0]],
                 [[{"kind": "PLANT", "crop": "WHEAT", "watered_today": True, "yield_units": 1,
                    "planted_day": 5}, None]], [[], []])
    out = _tally(before, after)
    assert out["verbs"] == {"WATER": {"attempted": 1, "local_change": 1}}


def test_a_unit_that_is_gone_from_the_next_row_is_not_attributed_to_its_action():
    # The recorded roster shrinks at day boundaries for reasons that have nothing to do with the action,
    # and dropping the whole step with it hid 85 steps a season of the screen. Score what can be scored -
    # here the farmer's move - and report the unit that cannot be attributed instead of guessing.
    before = _row([["EAST"], ["HARVEST"]], [[0, 0], [1, 0]], [[None, None]], [[], []])
    after = _row([["EAST"], ["HARVEST"]], [[1, 0]], [[None, None]], [[]])
    out = _tally(before, after)
    assert out["verbs"] == {"EAST": {"attempted": 1, "local_change": 1}}
    assert out["unattributable_units"] == 1


def test_a_grown_roster_leaves_the_new_unit_out_of_this_step_reading():
    # A unit that did not exist in the observation the actions were decided from has no action to score,
    # so it must not be paired against the last issued action.
    before = _row([["EAST"]], [[0, 0]], [[None, None]], [[]])
    after = _row([["EAST"]], [[1, 0], [1, 1]], [[None, None, None]], [[], []])
    out = _tally(before, after)
    assert out["verbs"] == {"EAST": {"attempted": 1, "local_change": 1}}
    assert out["unattributable_units"] == 0


def test_a_row_without_an_observation_cannot_produce_a_reading():
    out = screen.tally({"steps": [[{}, {}], [{"action": {"farmer": ["DIG"], "hands": []},
                                                 "observation": {}}]]}, seat=0)
    assert out["verbs"] == {} and out["refused_steps"] == 1
