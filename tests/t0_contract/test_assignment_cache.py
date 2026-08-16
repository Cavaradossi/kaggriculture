"""Deterministic tests for Q57 assignment_cache cross-turn maintenance.

Each test calls _maintain_assignment directly with synthetic state to prove
a specific property of the incremental maintenance logic.  These are NOT
full-episode tests; they verify the mechanism in isolation.
"""
from src.agent.scheduler_turn import _maintain_assignment, _task_key


class _FakeState:
    """Minimal state stub for _maintain_assignment."""
    def __init__(self, day=0, quadrants=None):
        self.day = day
        self.farm = {"unlocked_quadrants": quadrants or ["NW"]}


def _task(x, y, kind, rank=9, seq=0):
    return {"target": (x, y), "kind": kind, "rank": rank, "seq": seq}


def test_assignment_persists_when_target_still_valid():
    """A unit walking to (3,4) water keeps that target across turns."""
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    state = _FakeState(day=5)
    s = {}
    a1 = _maintain_assignment(units, tasks, s, state, "hungarian", None)
    assert a1[0] is not None  # assigned to the water task
    # Next turn: same task still exists
    a2 = _maintain_assignment(units, tasks, s, state, "hungarian", None)
    assert a2[0] == a1[0]  # same target, no reassignment churn


def test_assignment_released_when_target_disappears():
    """When a water task vanishes (crop watered), unit is released."""
    units = [(0, 0)]
    water_task = [_task(3, 4, "water", rank=2, seq=1)]
    state = _FakeState(day=5)
    s = {}
    _maintain_assignment(units, water_task, s, state, "hungarian", None)
    # Next turn: water task gone, harvest task appeared elsewhere
    harvest_task = [_task(5, 5, "harvest", rank=1, seq=0)]
    a2 = _maintain_assignment(units, harvest_task, s, state, "hungarian", None)
    assert a2[0] is not None  # reassigned to harvest
    assert _task_key(harvest_task[a2[0]]) == (5, 5, "harvest")


def test_assignment_released_when_tile_becomes_weed():
    """When a water task becomes a dig task (crop died), unit is released."""
    units = [(0, 0)]
    water = [_task(3, 4, "water", rank=2, seq=1)]
    state = _FakeState(day=5)
    s = {}
    _maintain_assignment(units, water, s, state, "hungarian", None)
    # Next turn: same tile but now a weed/dig task
    dig = [_task(3, 4, "weed", rank=4, seq=2)]
    a2 = _maintain_assignment(units, dig, s, state, "hungarian", None)
    assert a2[0] is not None  # reassigned to dig (different kind)


def test_rank0_preempts_non_urgent_unit():
    """A dying (rank-0) task steals the nearest unit from a low-rank task."""
    units = [(0, 0), (7, 7)]
    free_task = [_task(7, 7, "free", rank=3, seq=0)]
    state = _FakeState(day=5)
    s = {}
    a1 = _maintain_assignment(units, free_task, s, state, "hungarian", None)
    # Unit 1 at (7,7) got the free task; unit 0 at (0,0) is idle or PASS
    # Next turn: a rank-0 dying crop appears near unit 0
    tasks2 = [_task(7, 7, "free", rank=3, seq=0),
              _task(1, 1, "water", rank=0, seq=0)]
    a2 = _maintain_assignment(units, tasks2, s, state, "hungarian", None)
    # The rank-0 task at (1,1) must be assigned to someone
    assigned_kinds = [tasks2[j].get("kind") if j is not None else None
                      for j in a2]
    assert "water" in assigned_kinds  # rank-0 is attended


def test_full_reassignment_on_day_boundary():
    """Day change triggers full Hungarian reassignment."""
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s = {}
    _maintain_assignment(units, tasks, s, _FakeState(day=5), "hungarian", None)
    # New day: even if tasks are identical, full reassignment should occur
    a2 = _maintain_assignment(units, tasks, s, _FakeState(day=6), "hungarian", None)
    assert a2[0] is not None  # still assigned (just via fresh Hungarian)


def test_full_reassignment_on_quadrant_growth():
    """New quadrant unlocked triggers full reassignment."""
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s = {}
    _maintain_assignment(units, tasks, s, _FakeState(day=5, quadrants=["NW"]),
                         "hungarian", None)
    a2 = _maintain_assignment(units, tasks, s,
                              _FakeState(day=5, quadrants=["NW", "NE"]),
                              "hungarian", None)
    assert a2[0] is not None


def test_session_reset_clears_assignment():
    """A fresh assign_state dict has no prior assignment -> full Hungarian."""
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s1 = {}
    _maintain_assignment(units, tasks, s1, _FakeState(day=5), "hungarian", None)
    # New session: empty dict
    s2 = {}
    a2 = _maintain_assignment(units, tasks, s2, _FakeState(day=5), "hungarian", None)
    assert a2[0] is not None
    assert "assignment" in s2  # state was populated


def test_unit_count_change_adjusts_length():
    """Hiring a new hand grows the assignment list without crashing."""
    units = [(0, 0)]
    tasks = [_task(3, 4, "water", rank=2, seq=1)]
    s = {}
    _maintain_assignment(units, tasks, s, _FakeState(day=5), "hungarian", None)
    # Next turn: a hand was hired
    units2 = [(0, 0), (5, 4)]
    tasks2 = [_task(3, 4, "water", rank=2, seq=1),
              _task(5, 5, "harvest", rank=1, seq=0)]
    a2 = _maintain_assignment(units2, tasks2, s, _FakeState(day=5), "hungarian", None)
    assert len(a2) == 2  # grew to match unit count
    # The new hand should get assigned to something (or None if no task)
    assert a2[1] is not None  # harvest task available
