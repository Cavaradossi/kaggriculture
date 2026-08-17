"""CHAMP-P4 offline horizon assigner. assignment_cache stays OFF."""
from pathlib import Path
import json

from src.agent.strategy import is_enabled
from tools.horizon_assign import rolling_assign, logistics_binding


def test_assignment_cache_still_off():
    assert is_enabled("assignment_cache") is False


def test_deadline_prefers_urgent_task():
    units = [(0, 0), (9, 9)]
    tasks = [
        {"target": (8, 8), "kind": "harvest", "rank": 2, "deadline": 100},
        {"target": (1, 0), "kind": "water", "rank": 2, "deadline": 1},
    ]
    assign, how = rolling_assign(units, tasks, now_turn=0, timeout=False)
    assert how == "deadline_hungarian"
    assert assign[0] == 1


def test_timeout_uses_greedy_not_assignment_cache():
    units = [(0, 0)]
    tasks = [{"target": (1, 0), "kind": "water", "rank": 0, "deadline": 1}]
    assign, how = rolling_assign(units, tasks, timeout=True)
    assert how == "greedy_timeout_fallback"
    assert assign[0] == 0


def test_do_not_promote_without_logistics_binding():
    assert logistics_binding({}) is False
    assert logistics_binding({"logistics_binding": True}) is True


def test_phase4_prereg_forbids_cache_promotion():
    data = json.loads(
        Path("src/agent/experiments/prereg/championship_phase4_horizon.json")
        .read_text(encoding="utf-8")
    )
    assert "assignment_cache remains false" in data["production"]
