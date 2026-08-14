"""Constructed tests for time-expanded SSP: deadline, precedence, capacity, fallback."""
from src.agent.deadline_scheduler_v2 import (
    annotate_tasks, assign_or_none, last_stats, reload_model, solve,
)
from src.agent.strategy import L_DEADLINE_SCHEDULER_V2, temporary_overrides


def test_deadline_prefers_urgent_water():
    units = [(0, 0), (0, 1)]
    tasks = [
        {"target": (9, 9), "kind": "harvest", "rank": 3, "compatible": {0, 1},
         "release": 0, "deadline": 20, "value": 50, "fail_cost": 10, "duration": 1},
        {"target": (1, 0), "kind": "water", "rank": 0, "compatible": {0, 1},
         "release": 0, "deadline": 1, "value": 40, "fail_cost": 400, "duration": 1},
    ]
    with temporary_overrides(layers={L_DEADLINE_SCHEDULER_V2: True}):
        assignment, stats = solve(units, tasks, timeout_ms=200, max_augmentations=16)
        assert stats["augmentations"] >= 1
        assert stats["nodes"] > 0
        assigned = [a for a in assignment if a is not None]
        assert 1 in assigned


def test_precedence_plant_before_water():
    units = [(0, 0)]
    tasks = [
        {"target": (2, 2), "kind": "water", "rank": 0, "compatible": {0},
         "release": 0, "deadline": 8, "value": 80, "fail_cost": 40, "duration": 1},
        {"target": (2, 2), "kind": "plant", "rank": 1, "compatible": {0},
         "release": 0, "deadline": 8, "value": 70, "fail_cost": 20, "duration": 1},
    ]
    annotated = annotate_tasks(tasks)
    water = next(t for t in annotated if t["kind"] == "water")
    plant = next(t for t in annotated if t["kind"] == "plant")
    assert water.get("pred") == plant["_idx"]


def test_capacity_cannot_assign_more_tasks_than_units_in_one_slot():
    units = [(0, 0)]
    tasks = [
        {"target": (1, 0), "kind": "water", "rank": 0, "compatible": {0},
         "release": 0, "deadline": 3, "value": 100, "fail_cost": 50, "duration": 1},
        {"target": (2, 0), "kind": "water", "rank": 0, "compatible": {0},
         "release": 0, "deadline": 3, "value": 100, "fail_cost": 50, "duration": 1},
        {"target": (3, 0), "kind": "water", "rank": 0, "compatible": {0},
         "release": 0, "deadline": 3, "value": 100, "fail_cost": 50, "duration": 1},
    ]
    with temporary_overrides(layers={L_DEADLINE_SCHEDULER_V2: True}):
        assignment, stats = solve(units, tasks, timeout_ms=200)
        filled = [a for a in assignment if a is not None]
        assert len(filled) <= len(units)
        assert stats["flow"] <= len(units) * 8


def test_layer_off_and_exception_fallback_to_none():
    assert assign_or_none([(0, 0)], [{"target": (1, 1), "kind": "water"}]) is None
    assert last_stats()["fallback"] == "layer_off"
    with temporary_overrides(layers={L_DEADLINE_SCHEDULER_V2: True}):
        # empty units -> None-compatible empty assignment becomes None
        out = assign_or_none([], [{"target": (1, 1), "kind": "water"}])
        assert out is None


def test_wheat_feed_care_precedence_chain():
    tasks = [
        {"target": (4, 4), "kind": "harvest", "crop": "WHEAT", "rank": 1,
         "compatible": {0}},
        {"target": (5, 5), "kind": "feed", "rank": 0, "compatible": {0}},
        {"target": (5, 5), "kind": "care", "rank": 1, "compatible": {0}},
    ]
    annotated = annotate_tasks(tasks)
    feed = next(t for t in annotated if t["kind"] == "feed")
    care = next(t for t in annotated if t["kind"] == "care")
    harvest = next(t for t in annotated if t["kind"] == "harvest")
    assert feed.get("pred") == harvest["_idx"]
    assert care.get("pred") == feed["_idx"]


def test_reload_model_hash_stable_until_bytes_change():
    h1 = reload_model()
    h2 = reload_model()
    assert h1 == h2 and len(h1) == 64
