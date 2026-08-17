"""Deadline-aware rolling assignment. Offline; does not enable assignment_cache.

Cost = manhattan + deadline_penalty * max(0, slack)^{-1} style urgency.
If the solver raises or the matrix is empty, fall back to
``src.agent.routing.hungarian_assignment``.
"""
from __future__ import annotations

from src.agent.routing import hungarian_assignment, greedy_assignment, task_cost


def deadline_cost(unit_index, position, task, now_turn=0):
    base = task_cost(unit_index, position, task)
    deadline = task.get("deadline")
    if deadline is None:
        return base
    slack = int(deadline) - int(now_turn)
    if slack <= 0:
        return base - 50_000
    return base + slack


def rolling_assign(units, tasks, now_turn=0, timeout=False):
    """Assign units to deadline-tagged tasks.

    ``timeout=True`` simulates budget expiry: return greedy then document that
    production should use Hungarian, not assignment_cache.
    """
    if timeout or not units:
        return greedy_assignment(units, tasks), "greedy_timeout_fallback"

    def cost_fn(i, j):
        return deadline_cost(i, units[i], tasks[j], now_turn=now_turn)

    try:
        return hungarian_assignment(units, tasks, cost_fn=cost_fn), "deadline_hungarian"
    except Exception:
        return hungarian_assignment(units, tasks), "hungarian_fallback"


def logistics_binding(report):
    """Whether teacher evidence says execution, not macro, is the bottleneck."""
    return bool(report.get("logistics_binding"))
