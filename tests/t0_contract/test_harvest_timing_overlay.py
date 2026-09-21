"""t0 contract tests for the harvest-timing overlay (card CARD-HARVEST-TIMING-OVERLAY-20260921).

Engine-faithful schema (prereg amendment A1): tile verbs carry no coordinates, workers act on
the tile they stand on; positions are farm.farmer=[x,y] and farm.hands=[[x,y],...]; tiles are
tiles[y][x]. Covers: empty table is byte identity, delay only onto PASS/HARVEST-repeat parked
tape turns, re-emit only while the worker still stands on a yielding plant and the slot is
parked, at most one pending delayed harvest per worker, and no mutation of the input.
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tools.harvest_timing_overlay import decide, look_ahead_clear, pattern_of

os.environ["HARVEST_OVERLAY_RERAISE"] = "1"

HARVEST = ["HARVEST"]
IDLE = ["PASS"]
POSITION = [4, 3]  # [x, y]: tiles[3][4]


def living_tile(crop="WHEAT", yield_units=3):
    return {"kind": "PLANT", "crop": crop, "yield_units": yield_units}


def observation(step=100, tile=None, farmer=POSITION, hands=None):
    grid = [[{} for _ in range(8)] for _ in range(8)]
    grid[POSITION[1]][POSITION[0]] = living_tile() if tile is None else tile
    farm = {"farmer": list(farmer) if farmer else None, "tiles": grid}
    if hands is not None:
        farm["hands"] = [list(pos) if pos else None for pos in hands]
    return {"player": 0, "step": step, "farms": [farm]}


def action(farmer=IDLE, hands=()):
    return {"farmer": list(farmer), "hands": [list(h) for h in hands]}


def tape_from(step, turns):
    """One-plan tape whose per-step index matches the absolute step; earlier turns are
    irrelevant PASSes."""
    return [[action() for _ in range(step)] + turns]


def test_pattern_names_crop_and_quartile():
    assert pattern_of(observation(100), -1) == "WHEAT|d0"
    assert pattern_of(observation(24 * 10), -1) == "WHEAT|d1"
    assert pattern_of(observation(24 * 18), -1) == "WHEAT|d2"
    assert pattern_of(observation(24 * 23), -1) == "WHEAT|d3"


def test_pattern_rejects_non_plant_empty_tile_and_off_grid():
    assert pattern_of(observation(100, tile={"kind": "DIRT"}), -1) is None
    assert pattern_of(observation(100, tile=living_tile(yield_units=0)), -1) is None
    assert pattern_of(observation(100, farmer=[0, 0]), -1) is None
    assert pattern_of(observation(100, farmer=None), -1) is None


def test_empty_table_is_identity_and_no_mutation():
    base = action(HARVEST, [["WATER"], IDLE])
    frozen = copy.deepcopy(base)
    emitted, event = decide(base, observation(100, hands=[POSITION, POSITION]), 100, {}, {},
                            tape=tape_from(100, [base, action(IDLE, [IDLE, IDLE])]))
    assert emitted == frozen
    assert base == frozen
    assert event is None


def test_delay_swaps_to_pass_and_reemits_verbatim_when_due():
    tape = tape_from(100, [action(HARVEST), action(IDLE), action(IDLE)])
    delayed, event = decide(action(HARVEST), observation(100), 100,
                            {"WHEAT|d0": "delay_1"}, {}, tape=tape)
    assert delayed["farmer"] == IDLE
    assert event["kind"] == "delayed" and event["delay"] == 1
    pending = {-1: {"verbs": list(HARVEST), "due_step": 101, "crop": "WHEAT",
                    "position": list(POSITION)}}
    reemitted, reemit_event = decide(action(IDLE), observation(101), 101,
                                     {"WHEAT|d0": "delay_1"}, pending, tape=tape)
    assert reemitted["farmer"] == HARVEST
    assert reemit_event["kind"] == "reemit"
    assert pending == {}


def test_reemit_dropped_when_tile_no_longer_stands():
    pending = {-1: {"verbs": list(HARVEST), "due_step": 101, "crop": "WHEAT",
                    "position": list(POSITION)}}
    tape = tape_from(100, [action(HARVEST), action(IDLE), action(IDLE)])
    emitted, event = decide(action(IDLE), observation(101, tile=living_tile(yield_units=0)),
                            101, {"WHEAT|d0": "delay_1"}, pending, tape=tape)
    assert emitted["farmer"] == IDLE
    assert event["kind"] == "reemit_dropped" and event["tile_ok"] is False


def test_reemit_dropped_when_worker_moved():
    pending = {-1: {"verbs": list(HARVEST), "due_step": 101, "crop": "WHEAT",
                    "position": list(POSITION)}}
    tape = tape_from(100, [action(HARVEST), action(IDLE), action(IDLE)])
    moved_obs = observation(101, farmer=[5, 3])
    emitted, event = decide(action(IDLE), moved_obs, 101,
                            {"WHEAT|d0": "delay_1"}, pending, tape=tape)
    assert emitted["farmer"] == IDLE
    assert event["kind"] == "reemit_dropped" and event["tile_ok"] is False


def test_reemit_dropped_when_slot_no_longer_parked():
    pending = {-1: {"verbs": list(HARVEST), "due_step": 101, "crop": "WHEAT",
                    "position": list(POSITION)}}
    tape = tape_from(100, [action(IDLE), action(IDLE), action(IDLE)])
    emitted, event = decide(action(["WATER"]), observation(101), 101,
                            {"WHEAT|d0": "delay_1"}, pending, tape=tape)
    assert emitted["farmer"] == ["WATER"]
    assert event["kind"] == "reemit_dropped" and event["slot_parked"] is False


def test_move_in_lookahead_blocks_delay():
    tape = tape_from(100, [action(HARVEST), action(["NORTH"]), action(IDLE)])
    emitted, event = decide(action(HARVEST), observation(100), 100,
                            {"WHEAT|d0": "delay_1"}, {}, tape=tape)
    assert emitted["farmer"] == HARVEST
    assert event["kind"] == "delay_blocked"


def test_water_in_lookahead_blocks_delay():
    tape = tape_from(100, [action(HARVEST), action(["WATER"]), action(IDLE)])
    assert look_ahead_clear(tape, 0, 100, -1, 1) is False


def test_harvest_repeat_counts_as_parked():
    tape = tape_from(100, [action(HARVEST), action(HARVEST), action(IDLE)])
    assert look_ahead_clear(tape, 0, 100, -1, 1) is True
    emitted, event = decide(action(HARVEST), observation(100), 100,
                            {"WHEAT|d0": "delay_1"}, {}, tape=tape)
    assert event["kind"] == "delayed"


def test_two_turn_delay_requires_both_turns_parked():
    clear = tape_from(100, [action(HARVEST), action(IDLE), action(IDLE)])
    assert look_ahead_clear(clear, 0, 100, -1, 2) is True
    blocked = tape_from(100, [action(HARVEST), action(IDLE), action(["EAST"])])
    assert look_ahead_clear(blocked, 0, 100, -1, 2) is False


def test_missing_slot_in_lookahead_blocks_delay():
    short_hands = tape_from(100, [action(IDLE, [HARVEST]), action(IDLE, [])])
    assert look_ahead_clear(short_hands, 0, 100, 0, 1) is False


def test_truncated_tape_blocks_delay():
    assert look_ahead_clear(tape_from(100, [action(HARVEST)]), 0, 100, -1, 1) is False


def test_missing_tape_blocks_delay():
    emitted, event = decide(action(HARVEST), observation(100), 100,
                            {"WHEAT|d0": "delay_1"}, {}, tape=None)
    assert emitted["farmer"] == HARVEST
    assert event["kind"] == "delay_blocked"


def test_single_pending_per_worker_blocks_second_delay():
    pending = {0: {"verbs": list(HARVEST), "due_step": 150, "crop": "WHEAT",
                   "position": list(POSITION)}}
    two_hands = action(IDLE, [HARVEST, HARVEST])
    tape = tape_from(100, [two_hands, action(IDLE, [IDLE, IDLE])])
    obs = observation(100, hands=[POSITION, POSITION])
    emitted, _ = decide(two_hands, obs, 100, {"WHEAT|d0": "delay_1"}, pending, tape=tape)
    assert emitted["hands"][0] == HARVEST
    assert emitted["hands"][1] == IDLE
    assert set(pending) == {0, 1}


def test_reemitted_harvest_is_not_re_delayed_same_step():
    pending = {-1: {"verbs": list(HARVEST), "due_step": 100, "crop": "WHEAT",
                    "position": list(POSITION)}}
    tape = tape_from(100, [action(IDLE), action(IDLE), action(IDLE)])
    emitted, event = decide(action(IDLE), observation(100), 100,
                            {"WHEAT|d0": "delay_1"}, pending, tape=tape)
    assert emitted["farmer"] == HARVEST
    assert event["kind"] == "reemit"
    assert pending == {}


def test_unknown_pattern_defaults_to_harvest_now():
    tape = tape_from(100, [action(HARVEST), action(IDLE), action(IDLE)])
    obs = observation(100, tile=living_tile(crop="MELON"))
    emitted, event = decide(action(HARVEST), obs, 100,
                            {"WHEAT|d0": "delay_2"}, {}, tape=tape)
    assert emitted["farmer"] == HARVEST
    assert event is None


def test_fallback_swallows_faults_without_reraise():
    os.environ.pop("HARVEST_OVERLAY_RERAISE", None)
    try:
        emitted, event = decide(action(HARVEST), "not-an-observation", 100,
                                {"WHEAT|d0": "delay_1"}, {}, tape=[None])
        assert emitted == action(HARVEST)
        assert event is None
    finally:
        os.environ["HARVEST_OVERLAY_RERAISE"] = "1"
