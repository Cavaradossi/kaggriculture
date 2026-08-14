"""Default-OFF day-start capital planner v2.

Phase 0 ships an identity fallback so production is unchanged. The rolling-horizon
beam is filled by the capital lane; ONLINE exceptions return the incoming plan.
"""
from src.agent.strategy import is_enabled, L_CAPITAL_PLANNER_V2

_LAST_STATS = {
    "expanded": 0, "feas_pruned": 0, "dom_pruned": 0,
    "horizon": 0, "beam_width": 0, "fallback": "layer_off",
}


def last_stats():
    return dict(_LAST_STATS)


def apply(state, plan):
    """Mutate a day plan only when the layer is ON. Phase 0: identity."""
    if plan is None:
        return plan
    try:
        if not is_enabled(L_CAPITAL_PLANNER_V2):
            _LAST_STATS["fallback"] = "layer_off"
            return plan
    except Exception:
        _LAST_STATS["fallback"] = "exception"
        return plan
    _LAST_STATS["fallback"] = "identity_pending_lane"
    return plan
