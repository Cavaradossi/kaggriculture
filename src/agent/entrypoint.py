from src.agent.contracts import RunMode, get_run_mode, empty_action
from src.agent.state_parser import GameState
from src.agent.planner_day import decide
from src.agent.scheduler_turn import build as schedule_turn
from src.agent.market_planner import build as build_market
from src.agent.safety_layer import sanitize
from src.agent.consumption import CapabilityProfile
import os

_PROFILE = None


def _caps_path():
    """Resolve the path to caps.json.

    Works whether this module is imported normally (where __file__ is defined)
    or exec'd by a test harness (where __file__ is absent). The latter previously
    raised NameError -> swallowed by agent()'s except -> silent empty_action ->
    the [3000, 3000] false green.
    """
    base = globals().get("__file__") or os.path.join(
        os.getcwd(), "src", "agent", "entrypoint.py"
    )
    return os.path.join(os.path.dirname(base), "params", "caps.json")


def _profile():
    global _PROFILE
    if _PROFILE is None:
        _PROFILE = CapabilityProfile(_caps_path())
    return _PROFILE



def _budget():
    # minimal inline; replace with params/budget.json load if desired
    return {"cash_reserve": 0.0, "shed_buffer": 10, "shed_warn": 90}


def agent(observation, configuration):
    # ONLINE: never raise; deterministic fallback to PASS (INV-001/015).
    # Other modes: surface the exception instead of masking it as a false green.
    try:
        state = GameState(observation)
        plan = decide(state)
        profile = _profile()
        budget = _budget()
        market = build_market(state, plan, budget, profile)
        unit_actions = schedule_turn(state, plan)
        action = {
            "farmer": unit_actions[0] if unit_actions else ["PASS"],
            "hands": unit_actions[1:] if len(unit_actions) > 1 else [],
            "market": market,
        }
        return sanitize(action, state)
    except Exception:
        if get_run_mode() == RunMode.ONLINE:
            return empty_action()
        raise
