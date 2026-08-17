"""Q59: per-turn Hungarian with (x,y,kind) continuation bonus."""
from src.agent.routing import PRIORITY_SCALE, hungarian_assignment, task_cost
from src.agent.scheduler_turn import (
    _assign_with_key_preference, _task_key, _stick_bonus,
)


class _FakeState:
    def __init__(self, day=0, quadrants=None):
        self.day = day
        self.farm = {"unlocked_quadrants": quadrants or ["NW"]}


def _task(x, y, kind, rank=9, seq=0):
    return {"target": (x, y), "kind": kind, "rank": rank, "seq": seq}


def test_stick_bonus_less_than_rank_gap():
    assert 0 < _stick_bonus() < PRIORITY_SCALE


def test_same_rank_prefers_previous_key_when_walk_is_short():
    units = [(0, 0)]
    far = _task(6, 0, "water", rank=2, seq=0)
    near = _task(1, 0, "water", rank=2, seq=1)
    state = _FakeState(day=5)
    s = {"task_keys": [(6, 0, "water")], "day": 5, "quadrants": ("NW",)}
    assignment = _assign_with_key_preference(
        units, [far, near], s, state, "hungarian", None)
    assert _task_key([far, near][assignment[0]]) == (6, 0, "water")


def test_rank0_beats_stuck_low_rank():
    units = [(0, 0)]
    stuck = _task(0, 0, "free", rank=3, seq=0)
    dying = _task(2, 0, "water", rank=0, seq=1)
    state = _FakeState(day=5)
    s = {"task_keys": [(0, 0, "free")], "day": 5, "quadrants": ("NW",)}
    assignment = _assign_with_key_preference(
        units, [stuck, dying], s, state, "hungarian", None)
    assert _task_key([stuck, dying][assignment[0]]) == (2, 0, "water")


def test_vanished_key_gets_no_bonus():
    units = [(0, 0)]
    near = _task(1, 0, "harvest", rank=2, seq=0)
    far = _task(8, 0, "harvest", rank=2, seq=1)
    state = _FakeState(day=5)
    s = {"task_keys": [(9, 9, "water")], "day": 5, "quadrants": ("NW",)}
    assignment = _assign_with_key_preference(
        units, [near, far], s, state, "hungarian", None)
    assert _task_key([near, far][assignment[0]]) == (1, 0, "harvest")


def test_day_boundary_clears_preference():
    units = [(0, 0)]
    far = _task(6, 0, "water", rank=2, seq=0)
    near = _task(1, 0, "water", rank=2, seq=1)
    s = {"task_keys": [(6, 0, "water")], "day": 5, "quadrants": ("NW",)}
    assignment = _assign_with_key_preference(
        units, [far, near], s, _FakeState(day=6), "hungarian", None)
    assert _task_key([far, near][assignment[0]]) == (1, 0, "water")


def test_stock_hungarian_without_keys_matches_plain_assign():
    units = [(0, 0), (3, 3)]
    tasks = [_task(5, 0, "water", rank=2, seq=0),
             _task(3, 4, "harvest", rank=1, seq=1)]
    plain = hungarian_assignment(units, tasks)
    s = {}
    prefer = _assign_with_key_preference(
        units, tasks, s, _FakeState(day=1), "hungarian", None)
    assert prefer == plain
