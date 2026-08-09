"""L1 agent policy -- a fixed, scripted heuristic (NOT a learned RL policy).

Owns the `agent(observation, configuration)` entry function plus the RunMode
safety guard. It composes the deterministic pipeline
(planner_day -> scheduler_turn + market_planner -> safety_layer).

The word "policy" here matches MODELING.md's usage (cached/crop/sell policy):
it is the agent's rule-based strategy, not a trained mapping pi(a|s). If a
learned policy is ever built per appendix D, it must live in a separate module
(e.g. policy_rl) and never replace this one.
"""

from src.agent.contracts import RunMode, get_run_mode, empty_action
from src.agent.state_parser import GameState
from src.agent.planner_day import decide
from src.agent.scheduler_turn import build_turn_actions
from src.agent.market_planner import build_market_orders
from src.agent.safety_layer import sanitize
from src.agent.consumption import CapabilityProfile
import json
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
        os.getcwd(), "src", "agent", "policy.py"
    )
    return os.path.join(os.path.dirname(base), "params", "caps.json")


def _budget_path():
    base = globals().get("__file__") or os.path.join(
        os.getcwd(), "src", "agent", "policy.py"
    )
    return os.path.join(os.path.dirname(base), "params", "budget.json")


def _profile():
    global _PROFILE
    if _PROFILE is None:
        _PROFILE = CapabilityProfile(_caps_path())
    return _PROFILE


def _load_budget():
    # Single source of truth: load params/budget.json instead of a hardcoded stub.
    # Note: budget.json uses "shed_warn_threshold" (not the old broken "shed_warn").
    try:
        with open(_budget_path()) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"cash_reserve": 0.0, "shed_buffer": 10, "shed_warn_threshold": 90}


def agent(observation, configuration):
    # ONLINE: never raise; deterministic fallback to PASS (INV-001/015).
    # Other modes: surface the exception instead of masking it as a false green.
    from src.agent.opponent_tracker import OpponentTracker
    _TRACKER = None
    def _tracker():
        nonlocal _TRACKER
        if _TRACKER is None:
            _TRACKER = OpponentTracker()
        return _TRACKER

    try:
        state = GameState(observation)
        # E6: track opponent flow intervals from the public observation. Must run
        # after state is built because state.player is needed for the opponent index.
        opp_idx = 1 - state.player
        opp_public = (observation.get("farms") or [])[opp_idx] if isinstance(observation, dict) else {}
        _tracker().update(opp_public or {})
        plan = decide(state)
        profile = _profile()
        budget = _load_budget()
        market = build_market_orders(state, plan, budget, profile)
        unit_actions = build_turn_actions(state, plan)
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
