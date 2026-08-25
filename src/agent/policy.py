"""L1 agent policy -- a fixed, scripted heuristic (NOT a learned RL policy).

Owns the `agent(observation, configuration)` entry function plus the RunMode
safety guard. It composes the deterministic pipeline
(planner_day -> scheduler_turn + market_planner -> safety_layer) and applies the
BLUEPRINT §3 degrade ladder on top of it.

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
from src.agent import budget as budget_mod
from src.agent import degrade
from src.agent import strategy as _strategy
from src.agent.opening_book import opening_action
import os

_PROFILE = None


class _Session:
    """Per-seat, per-episode scratch state.

    Module scope (not per-call) so the E6 inventory-conservation signal can
    accumulate across turns and the degrade controller can latch across turns.
    Keyed by player because self-play runs BOTH seats through this function.
    """

    __slots__ = ("turn", "_tracker", "controller", "plan", "opp_window",
                 "plan_day", "plan_quadrants", "missions", "assign_state",
                 "intent_day", "intent_name")

    def __init__(self, turn):
        self.turn = turn
        self._tracker = None
        self.controller = degrade.DegradeController()
        self.plan = None
        self.opp_window = None
        self.plan_day = -1
        self.plan_quadrants = ()
        self.missions = []
        self.assign_state = {}
        self.intent_day = -1
        self.intent_name = "production_continuation"

    def tracker(self):
        # Imported lazily: PERF-001 forbids paying for E6 at import time.
        if self._tracker is None:
            from src.agent.opponent_tracker import OpponentTracker
            self._tracker = OpponentTracker()
        return self._tracker


_SESSIONS = {}


def reset_sessions():
    """Test hook: forget every seat's belief/degrade/plan state."""
    _SESSIONS.clear()
    try:
        from src.agent.planner_day import reset_q56_feature_log
        reset_q56_feature_log()
    except Exception:
        pass
    try:
        from src.agent.interval_cvar_consumer import reset_history
        reset_history()
    except Exception:
        pass
    try:
        from src.agent.overlay_lookup import reset_overlay_state
        reset_overlay_state()
    except Exception:
        pass


def _session_for(player, turn):
    """Persistent per-player session, reset at episode start.

    A new episode is detected by the turn counter restarting or moving
    backwards, which also keeps repeated in-process runs (self-play harnesses,
    tests) from leaking belief state between episodes.
    """
    s = _SESSIONS.get(player)
    if s is None or turn is None or turn <= 0 or turn <= s.turn:
        s = _Session(-1 if turn is None else int(turn))
        _SESSIONS[player] = s
    else:
        s.turn = int(turn)
    return s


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


def _profile():
    global _PROFILE
    if _PROFILE is None:
        _PROFILE = CapabilityProfile(_caps_path())
    return _PROFILE


def _load_budget():
    # Single source of truth: src.agent.budget owns parsing, validation and
    # caching. Reading params/budget.json here on every turn cost two disk
    # reads per turn (this call plus planner_day's animal config) and left no
    # single place to enforce PKG-004's "do not ship a broken artifact".
    return budget_mod.load()


def _track_opponent(observation, state, action, session):
    """E6: update opponent flow intervals from the PUBLIC observation.

    Runs AFTER sanitize on purpose: safety_layer._clean_market rewrites the
    market orders (SELL clamped to shed, list truncated), and the
    inventory-conservation signal must subtract what the env will ACTUALLY
    execute, not what the planner proposed.

    The next turn's day planner may consume the intervals, but tracker failure
    must still never cost a live turn. Errors are contained online and surfaced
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
        step = state.day * TURNS_PER_DAY + state.hour
        tracker = session.tracker()
        tracker.update(
            opp_public or {},
            market=observation.get("market"),
            own_orders=action.get("market"),
            town=observation.get("town"),
            step=step,
        )
        # Fold the hour-23 -> hour-0 transition first, then begin the new daily
        # window while preserving the inventory baseline and pending action.
        if state.day > 0 and state.hour == 0:
            session.opp_window = tracker.as_ledger_values()
            tracker.start_new_window()
    except Exception:
        if get_run_mode() != RunMode.ONLINE:
            raise


def _compose(observation, state, session):
    """Build one turn's action under the current degrade level.

    The level is re-read before each optional stage rather than frozen at turn
    start: a planner that ate the whole allowance must not also be granted the
    market layer. Because the ladder is a prefix of a fixed list, re-reading can
    only ever strip more, never resurrect an already-cut stage.
    """
    ctl = session.controller
    profile = _profile()
    budget = _load_budget()

    if ctl.stage_on(degrade.STAGE_CACHED_L1):
        opp_intervals = session.opp_window if state.hour <= 1 else None
        if opp_intervals is None and session._tracker is not None:
            opp_intervals = session._tracker.as_ledger_values()
        # C1: cache the day-level plan across turns. The plan (crop caps,
        # land target, hire count, animal targets) is a daily quantity;
        # rebuilding it 24x/day churns task assignment and wastes budget.
        # Invalidate on day boundary, quadrant growth, or first call.
        # When plan_cache is OFF, needs_replan is always True (byte-identical
        # to the original per-turn rebuild).
        current_quads = tuple(state.farm.get("unlocked_quadrants") or ["NW"])
        plan_cache_on = _strategy.is_enabled(_strategy.L_PLAN_CACHE)
        needs_replan = (
            session.plan is None
            or not plan_cache_on
            or state.day != session.plan_day
            or current_quads != session.plan_quadrants
        )
        if needs_replan:
            opp_recent_net = None
            opp_confidence = None
            if session._tracker is not None:
                opp_confidence = session._tracker
                window = 1
                try:
                    window = int(_strategy.params(
                        _strategy.L_OPTION_CONSUMER_Q56).get(
                            "recent_net_window_days", 1) or 1)
                except Exception:
                    window = 1
                opp_recent_net = {
                    crop: session._tracker.recent_net_sell(crop, window)
                    for crop in ("WHEAT", "STRAWBERRY", "MELON", "CARROT", "TOMATO")
                }
            plan = decide(state,
                          allow_rescore=ctl.stage_on(degrade.STAGE_CANDIDATE_RESCORE),
                          opp_intervals=opp_intervals,
                          market=observation.get("market"),
                          opp_recent_net=opp_recent_net,
                          opp_confidence=opp_confidence)
            session.plan = plan
            session.plan_day = state.day
            session.plan_quadrants = current_quads
        else:
            plan = session.plan
    else:
        plan = session.plan
        if plan is None:
            # Starved before any plan was ever cached. PASS is the documented
            # last resort (TESTING.md PERF-004 "cache/PASS"), and it still goes
            # out through safety so the schema guarantee is unchanged.
            return sanitize(empty_action(), state)

    book = opening_action(state, plan)
    if book is not None:
        action = sanitize(book, state)
        if ctl.stage_on(degrade.STAGE_OPP_INTERVAL):
            _track_opponent(observation, state, action, session)
        return action

    if ctl.stage_on(degrade.STAGE_CACHED_L1):
        market = build_market_orders(state, plan, budget, profile,
                                     opp_intervals=opp_intervals,
                                     opp_confidence=(
                                         session._tracker
                                         if session._tracker is not None else None
                                     ))
    else:
        market = []

    unit_actions = build_turn_actions(state, plan, missions=session.missions,
                                      assign_state=session.assign_state)
    action = {
        "farmer": unit_actions[0] if unit_actions else ["PASS"],
        "hands": unit_actions[1:] if len(unit_actions) > 1 else [],
        "market": market,
    }
    # safety_layer is NOT a rung -- BLUEPRINT §3 "最后才动 safety".
    action = sanitize(action, state)
    if _strategy.is_enabled(_strategy.L_OVERLAY_LOOKUP):
        from src.agent.overlay_lookup import apply_overlay
        action = apply_overlay(action, observation, state.player)
    if ctl.stage_on(degrade.STAGE_OPP_INTERVAL):
        _track_opponent(observation, state, action, session)
    return action


def agent(observation, configuration):
    # ONLINE: never raise; deterministic fallback to PASS (INV-001/015).
    # Other modes: surface the exception instead of masking it as a false green.
    try:
        state = GameState(observation)
        if not state.parse_valid:
            return empty_action()
        session = _session_for(state.player, state.day * TURNS_PER_DAY + state.hour)
        ctl = session.controller
        ctl.begin_turn(state.remaining_overage, state.step, state.hour)
        try:
            if not _strategy.is_enabled(_strategy.L_CONSERVATIVE_INTENT_POLICY):
                return _compose(observation, state, session)
            from src.agent import conservative_intent_policy as intent_policy
            if session.intent_day != state.day:
                session.intent_day = state.day
                intent_params = _strategy.params(
                    _strategy.L_CONSERVATIVE_INTENT_POLICY
                )
                model_name = intent_params.get("model", "shallow_pairwise_cart")
                session.intent_name = intent_policy.allowed_intent(
                    intent_policy.predict(observation, model_name=model_name),
                    intent_params.get("allowed_intents", ()),
                )
            with intent_policy.intent_overrides(session.intent_name):
                action = _compose(observation, state, session)
            return sanitize(
                intent_policy.apply_action(session.intent_name, action, state), state
            )
        finally:
            ctl.end_turn()
    except Exception:
        if get_run_mode() == RunMode.ONLINE:
            return empty_action()
        raise
