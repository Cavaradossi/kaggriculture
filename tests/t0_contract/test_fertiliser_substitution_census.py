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
             farmer_at=(0, 0), hand_at=((1, 0),), after_tiles=None):
    """One seat, one step. `bags` is the engine's list: index 0 is the farmer, then one per hand.

    `after_tiles` is the board the action LEFT BEHIND - row i of the replay carries the observation after
    the action landed, and whether a fertilise actually moved `fertilized_until_day` can only be read there.
    """
    observation = {"day": day,
                   "farms": [{"farmer": list(farmer_at), "hands": [list(p) for p in hand_at],
                              "tiles": tiles if tiles is not None else [[_crop()]],
                              "money": 1000.0, "unlocked_quadrants": ["NW"]}],
                   "private": {"shed": dict(shed or {}),
                               "inventories": [dict(bag) for bag in bags], "seeds": {}}}
    deciding = {"action": {"farmer": farmer_action or ["PASS"],
                           "hands": [list(a) for a in hand_actions], "market": []},
                "observation": observation, "reward": 0, "status": "ACTIVE"}
    if after_tiles is None:
        landed = deciding
    else:
        # Row i carries the action AND the board after it landed; the action has to stay in the row.
        landed = dict(deciding, observation=dict(
            observation, farms=[dict(observation["farms"][0], tiles=after_tiles)]))
    # Row i carries the action decided from row i-1's view, so the fixture needs both rows: the board the
    # agent saw, then the decision taken on it.
    seen = dict(deciding, action={})
    return {"steps": [[seen, seen], [landed, landed]]}


def test_a_hand_that_could_fertilise_but_chooses_another_verb_is_a_substitution_chance():
    # The hand holds fertiliser, stands on a crop whose cover has lapsed, and spends the step watering.
    episode = _episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}],
                       tiles=[[None, _crop(cover=9)]])
    out = sub.census(episode, seat=0)
    assert out["chances"] == 1
    assert out["chance_verbs"] == {"WATER": 1}
    assert out["fertilize_attempted"] == 0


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
    assert out["fertilize_attempted"] == 1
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


def test_a_free_hand_that_could_reach_fertiliser_is_counted_as_a_gratis_chance():
    # Row 48's wrapper may only take a step that is already idle, and it also demanded the item be in the
    # hand. A hand standing on a crop with nothing to do, whose fertiliser is one PICKUP away in the shed,
    # is the only kind of capture that displaces nothing - so the census has to separate it out, otherwise
    # "fertiliser is scarce" and "our hands are busy" stay tangled in one number.
    episode = _episode(hand_actions=[["PASS"]], bags=[{}, {}], shed={"FERTILIZER": 6},
                       tiles=[[None, _crop(cover=9)]])
    out = sub.census(episode, seat=0)
    assert out["chances"] == 0            # nothing in this hand's own bag
    assert out["gratis_chances"] == 1     # but the shed holds it and the hand is free


def test_a_busy_hand_with_fertiliser_only_in_the_shed_is_not_gratis():
    episode = _episode(hand_actions=[["WATER"]], bags=[{}, {}], shed={"FERTILIZER": 6},
                       tiles=[[None, _crop(cover=9)]])
    out = sub.census(episode, seat=0)
    assert out["chances"] == 0
    assert out["gratis_chances"] == 0


def test_an_action_is_judged_against_the_observation_it_was_taken_from():
    # The engine records at row i "the action issued against obs[i-1]" and "the observation AFTER it
    # landed". Judging a FERTILIZE against obs[i] therefore sees a tile that this very action already
    # covered, and reports a season of fertilising as almost no lapsed tiles - which is what the first
    # version did (112 fertilise actions, 0.9 of them apparently taken on a lapsed tile).
    before = {"action": {"farmer": ["PASS"], "hands": [], "market": []},
              "observation": {"day": 10,
                              "farms": [{"farmer": [0, 0], "hands": [[1, 0]], "tiles": [[_crop(cover=9)] * 2],
                                         "money": 1.0, "unlocked_quadrants": ["NW"]}],
                              "private": {"shed": {}, "inventories": [{}, {"FERTILIZER": 2}], "seeds": {}}},
              "reward": 0, "status": "ACTIVE"}
    after = {"action": {"farmer": ["PASS"], "hands": [["FERTILIZE"]], "market": []},
             "observation": {"day": 10,
                             "farms": [{"farmer": [0, 0], "hands": [[1, 0]],
                                        "tiles": [[_crop(cover=12)] * 2], "money": 1.0,
                                        "unlocked_quadrants": ["NW"]}],
                             "private": {"shed": {}, "inventories": [{}, {}], "seeds": {}}},
             "reward": 0, "status": "ACTIVE"}
    out = sub.census({"steps": [[before, before], [after, after]]}, seat=0)
    assert out["fertilize_attempted"] == 1
    assert out["fertilize_actions_taken_under_lapsed_cover"] == 1
    assert out["chances"] == 0


def test_a_chance_is_split_by_whether_the_cover_has_already_lapsed():
    # The engine's bonus is `2 if fertilized_until_day >= day else 1`, so re-covering a tile that lapsed
    # yesterday buys back growth that is being lost NOW, while topping up a tile still covered until
    # tomorrow buys the same +2 with no day of loss in between. One `chances` column cannot tell those
    # apart, and the whole "how much is a missed chance worth" question turns on which kind we have.
    lapsed = sub.census(_episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}],
                                 tiles=[[None, _crop(cover=9)]]), seat=0)
    assert (lapsed["chances_on_lapsed_tile"], lapsed["chances_on_still_covered_tile"]) == (1, 0)

    running = sub.census(_episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}],
                                  tiles=[[None, _crop(cover=11)]]), seat=0)
    assert (running["chances_on_lapsed_tile"], running["chances_on_still_covered_tile"]) == (0, 1)
    assert running["chances"] == 1, "a tile covered until tomorrow is still a chance, just a cheap one"


def test_the_written_document_records_the_command_that_made_it(tmp_path):
    """Three re-runs of this census happened in one morning, and the artifact could not say which was which.

    A derived number without its command is not reproducible, so `source` and `captured_at` are part of
    the contract, not a nicety - `tools/action_stream_divergence.py` already carries both.
    """
    import json
    episode = _episode(hand_actions=[["WATER"]], bags=[{}, {"FERTILIZER": 2}], tiles=[[None, _crop(cover=9)]])
    tape = tmp_path / "one.json"
    tape.write_text(json.dumps(episode), encoding="utf-8")
    listing = tmp_path / "list.txt"
    listing.write_text(str(tape) + "\n", encoding="utf-8")
    out = tmp_path / "census.json"
    sub.main(["--episode-list", str(listing), "--out", str(out)])
    document = json.loads(out.read_text(encoding="utf-8"))
    assert "fertiliser_substitution_census.py" in document["source"]
    assert "--episode-list" in document["source"] and "--out" in document["source"]
    assert document["captured_at"].endswith("Z") and "T" in document["captured_at"]


def test_a_fertilise_verb_is_reported_as_attempted_executed_and_effective_separately():
    """The engine silently no-ops an illegal action, so counting verbs overstates what the package did.

    `docs/RESEARCH.md` harness rule: a silently rejected action must be counted as "attempted" and
    "executed" separately. Three states, all read against the observation the action was issued from:
    attempted - the verb was there; executed - the tile was a crop and THIS bag held fertiliser, so the
    engine consumed it; effective - the tile's cover actually moved, which is what growth depends on.
    """
    legal = _episode(hand_actions=[["FERTILIZE"]], bags=[{}, {"FERTILIZER": 2}],
                     tiles=[[None, _crop(cover=9)]], after_tiles=[[None, _crop(cover=12)]])
    out = sub.census(legal, seat=0)
    assert (out["fertilize_attempted"], out["fertilize_executed"], out["fertilize_effective"]) == (1, 1, 1)

    empty_bag = _episode(hand_actions=[["FERTILIZE"]], bags=[{}, {}], tiles=[[None, _crop(cover=9)]])
    out = sub.census(empty_bag, seat=0)
    assert (out["fertilize_attempted"], out["fertilize_executed"], out["fertilize_effective"]) == (1, 0, 0)

    # Cover already runs to day+2, so `max(cover, day+2)` changes nothing even though the action is legal:
    # a real fertiliser unit spent for no growth. The verb count cannot see this, the cover delta can.
    already_covered = _episode(hand_actions=[["FERTILIZE"]], bags=[{}, {"FERTILIZER": 2}],
                               tiles=[[None, _crop(cover=12)]])
    out = sub.census(already_covered, seat=0)
    assert (out["fertilize_attempted"], out["fertilize_executed"], out["fertilize_effective"]) == (1, 1, 0)
