"""Default-OFF deadline-aware scheduler v2.

Phase 0 identity: return None so scheduler_turn keeps Hungarian. The time-expanded
successive-shortest-path solver is filled by the scheduler lane.
"""
from src.agent.strategy import is_enabled, L_DEADLINE_SCHEDULER_V2

_LAST_STATS = {
    "nodes": 0, "edges": 0, "augmentations": 0,
    "fallback": "layer_off", "elapsed_ms": 0.0,
}


def last_stats():
    return dict(_LAST_STATS)


def assign_or_none(units, tasks, state=None):
    """Return an assignment list or None to request Hungarian fallback."""
    try:
        if not is_enabled(L_DEADLINE_SCHEDULER_V2):
            _LAST_STATS["fallback"] = "layer_off"
            return None
    except Exception:
        _LAST_STATS["fallback"] = "exception"
        return None
    _LAST_STATS["fallback"] = "identity_pending_lane"
    return None
