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
from src.agent.constants import TURNS_PER_DAY
import json
import os

_PROFILE = None
# E6 opponent trackers, keyed by player index. Module scope (not per-call) so the
# inventory-conservation signal can actually accumulate across turns; keyed by
# player because self-play runs BOTH seats through this same function.
_TRACKERS = {}


def _tracker_for(player, step):
    """Persistent per-player OpponentTracker, reset at episode start.

    A new episode is detected by the step counter restarting or moving
    backwards, which also keeps repeated in-process runs (self-play harnesses,
    tests) from leaking belief state between episodes.
    """
    from src.agent.opponent_tracker import OpponentTracker
    entry = _TRACKERS.get(player)
    if entry is None or step is None or step <= 0 or step <= entry[0]:
        entry = [-1 if step is None else int(step), OpponentTracker()]
        _TRACKERS[player] = entry
    else:
        entry[0] = int(step)
    return entry[1]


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


def _track_opponent(observation, state, action):
    """E6: update opponent flow intervals from the PUBLIC observation.

    Runs AFTER sanitize on purpose: safety_layer._clean_market rewrites the
    market orders (SELL clamped to shed, list truncated), and the
    inventory-conservation signal must subtract what the env will ACTUALLY
    execute, not what the planner proposed.

    Observational only -- nothing downstream reads the intervals, so a failure
    here must never cost a live turn. Errors are contained online and surfaced
    everywhere else so tests cannot go false-green.
    """
    try:
        if not isinstance(observation, dict):
            return
        farms = observation.get("farms") or []
        opp_idx = 1 - state.player
        opp_public = farms[opp_idx] if 0 <= opp_idx < len(farms) else {}
        # The env reads its step counter as day*turnsPerDay + hour
        # (kaggriculture.py:887,926-927); both fields are public.
        step = (int(observation.get("day", 0)) * TURNS_PER_DAY
                + int(observation.get("hour", 0)))
        _tracker_for(state.player, step).update(
            opp_public or {},
            market=observation.get("market"),
            own_orders=action.get("market"),
            town=observation.get("town"),
            step=step,
        )
    except Exception:
        if get_run_mode() != RunMode.ONLINE:
            raise


def agent(observation, configuration):
    # ONLINE: never raise; deterministic fallback to PASS (INV-001/015).
    # Other modes: surface the exception instead of masking it as a false green.
    try:
        state = GameState(observation)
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
        action = sanitize(action, state)
        _track_opponent(observation, state, action)
        return action
    except Exception:
        if get_run_mode() == RunMode.ONLINE:
            return empty_action()
        raise
