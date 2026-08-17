"""Deterministic tests for Q58 assignment_keys identity.

Q57 stored ordered_tasks indices. These tests require (x, y, kind) to survive
a rebuild/reorder of the task list — the failure Q57's tests never covered.
"""
from src.agent.scheduler_turn import _maintain_assignment_by_key, _task_key


class _FakeState:
    def __init__(self, day=0, quadrants=None):
        self.day = day
        self.farm = {"unlocked_quadrants": quadrants or ["NW"]}


def _task(x, y, kind, rank=9, seq=0):
    return {"target": (x, y), "kind": kind, "rank": rank, "seq": seq}


def _kind(tasks, assignment, idx=0):
    j = assignment[idx]
    if j is None:
        return None
    return _task_key(tasks[j])


def test_assignment_persists_when_target_still_valid():
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    state = _FakeState(day=5)
    s = {}
    a1 = _maintain_assignment_by_key(units, tasks, s, state, "hungarian", None)
    a2 = _maintain_assignment_by_key(units, tasks, s, state, "hungarian", None)
    assert _kind(tasks, a2) == _kind(tasks, a1) == (3, 4, "water")


def test_assignment_survives_task_list_reorder():
    """Q57 failure: same jobs, different seq-sort order, must keep the key."""
    units = [(0, 0), (8, 8)]
    t_water = _task(3, 4, "water", rank=2, seq=1)
    t_harvest = _task(8, 8, "harvest", rank=1, seq=0)
    state = _FakeState(day=5)
    s = {}
    first = [t_harvest, t_water]
    a1 = _maintain_assignment_by_key(units, first, s, state, "hungarian", None)
    keys1 = [_kind(first, a1, i) for i in range(2)]
    assert set(keys1) == {(3, 4, "water"), (8, 8, "harvest")}
    # Reverse seq so sort order flips if a caller forgets to sort.
    second = [_task(3, 4, "water", rank=2, seq=0),
              _task(8, 8, "harvest", rank=1, seq=1)]
    a2 = _maintain_assignment_by_key(units, second, s, state, "hungarian", None)
    keys2 = [_kind(second, a2, i) for i in range(2)]
    assert keys2 == keys1


def test_assignment_released_when_target_disappears():
    units = [(0, 0)]
    water_task = [_task(3, 4, "water", rank=2, seq=1)]
    state = _FakeState(day=5)
    s = {}
    _maintain_assignment_by_key(units, water_task, s, state, "hungarian", None)
    harvest_task = [_task(5, 5, "harvest", rank=1, seq=0)]
    a2 = _maintain_assignment_by_key(units, harvest_task, s, state, "hungarian", None)
    assert _kind(harvest_task, a2) == (5, 5, "harvest")


def test_assignment_released_when_kind_changes_on_same_tile():
    units = [(0, 0)]
    water = [_task(3, 4, "water", rank=2, seq=1)]
    state = _FakeState(day=5)
    s = {}
    _maintain_assignment_by_key(units, water, s, state, "hungarian", None)
    dig = [_task(3, 4, "weed", rank=4, seq=2)]
    a2 = _maintain_assignment_by_key(units, dig, s, state, "hungarian", None)
    assert _kind(dig, a2) == (3, 4, "weed")


def test_rank0_preempts_non_urgent_unit():
    units = [(0, 0), (7, 7)]
    free_task = [_task(7, 7, "free", rank=3, seq=0)]
    state = _FakeState(day=5)
    s = {}
    _maintain_assignment_by_key(units, free_task, s, state, "hungarian", None)
    tasks2 = [_task(7, 7, "free", rank=3, seq=0),
              _task(1, 1, "water", rank=0, seq=0)]
    a2 = _maintain_assignment_by_key(units, tasks2, s, state, "hungarian", None)
    assigned_kinds = [tasks2[j].get("kind") if j is not None else None for j in a2]
    assert "water" in assigned_kinds


def test_full_reassignment_on_day_boundary():
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s = {}
    _maintain_assignment_by_key(units, tasks, s, _FakeState(day=5), "hungarian", None)
    a2 = _maintain_assignment_by_key(units, tasks, s, _FakeState(day=6), "hungarian", None)
    assert _kind(tasks, a2) == (3, 4, "water")


def test_full_reassignment_on_quadrant_growth():
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s = {}
    _maintain_assignment_by_key(units, tasks, s, _FakeState(day=5, quadrants=["NW"]),
                                "hungarian", None)
    a2 = _maintain_assignment_by_key(units, tasks, s,
                                     _FakeState(day=5, quadrants=["NW", "NE"]),
                                     "hungarian", None)
    assert a2[0] is not None


def test_unit_count_change_full_reassign():
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s = {}
    _maintain_assignment_by_key(units, tasks, s, _FakeState(day=5), "hungarian", None)
    units2 = [(0, 0), (5, 4)]
    tasks2 = [_task(3, 4, "water", rank=2, seq=1),
              _task(5, 5, "harvest", rank=1, seq=0)]
    a2 = _maintain_assignment_by_key(units2, tasks2, s, _FakeState(day=5),
                                     "hungarian", None)
    assert len(a2) == 2
    assert a2[1] is not None
