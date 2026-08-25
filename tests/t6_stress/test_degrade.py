"""T6 degrade ladder (TESTING.md PERF-003/PERF-004, INV-013).

What these tests are actually trying to falsify
-----------------------------------------------

PERF-003 claims "按固定顺序降级，safety 永不被关闭". Two failure modes make that
claim easy to fake:

  * asserting on the controller's own bookkeeping ("the controller says it
    stripped stage X") instead of on the call sites. The table test below spies
    on the REAL functions -- decide / build_market_orders / _track_opponent /
    sanitize -- so a controller that reports beautifully but gates nothing fails.
  * asserting only that "some degradation happened" as pressure rises. The
    table pins the exact observable at every level, so a reordered ladder fails
    instead of passing under a weaker claim.

PERF-004 claims "超时返回 cache/PASS，episode 不 Error". Asserting "no Error"
alone is false green: with actTimeout=1s a planner sleeping 360ms never errors
with or without a ladder, so the assertion would hold on a ladder that does
nothing. The differential test therefore runs the SAME injected slowness twice,
once with the budget raised out of reach so the ladder cannot engage, and
compares how many times the slow component is actually paid for.
"""
import os
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent import budget as budget_mod  # noqa: E402
from src.agent import degrade  # noqa: E402
from src.agent import planner_day  # noqa: E402
from src.agent import policy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.safety_layer import sanitize  # noqa: E402

THRESHOLD = 10.0  # matches params/budget.json; asserted against the loader below


@pytest.fixture(autouse=True)
def clean_state():
    """Every test starts from a cold agent: no cached plan, no warm winner, no
    latched degrade floor. Without this the tests leak into each other and a
    'grid was not called' assertion passes for the wrong reason."""
    set_run_mode(RunMode.LOCAL_DEV)
    budget_mod.reset_cache()
    policy.reset_sessions()
    planner_day._WINNER_CACHE = None
    yield
    policy.reset_sessions()
    planner_day._WINNER_CACHE = None
    set_run_mode(RunMode.LOCAL_DEV)


@pytest.fixture(scope="module")
def base_obs():
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": 0})
    return dict(env.state[0].observation), env.configuration


def _obs(base, day=0, hour=0, overage=60.0):
    o = dict(base)
    o["day"] = day
    o["hour"] = hour
    o["step"] = day * 24 + hour
    o["remainingOverageTime"] = overage
    return o


@pytest.fixture
def spy(monkeypatch):
    """Count calls at the REAL stage boundaries, not inside the controller."""
    calls = {"decide": 0, "rescore_allowed": [], "grid": 0,
             "track": 0, "sanitize": 0, "market": 0}

    real_decide = policy.decide

    def decide(state, allow_rescore=True, opp_intervals=None, **kwargs):
        calls["decide"] += 1
        calls["rescore_allowed"].append(allow_rescore)
        return real_decide(state, allow_rescore=allow_rescore,
                           opp_intervals=opp_intervals, **kwargs)

    real_track = policy._track_opponent

    def track(*a, **k):
        calls["track"] += 1
        return real_track(*a, **k)

    real_sanitize = policy.sanitize

    def spy_sanitize(action, state=None):
        calls["sanitize"] += 1
        return real_sanitize(action, state)

    real_market = policy.build_market_orders

    def market(*a, **k):
        calls["market"] += 1
        return real_market(*a, **k)

    real_grid = planner_day.build_param_grid

    def grid(*a, **k):
        calls["grid"] += 1
        return real_grid(*a, **k)

    monkeypatch.setattr(policy, "decide", decide)
    monkeypatch.setattr(policy, "_track_opponent", track)
    monkeypatch.setattr(policy, "sanitize", spy_sanitize)
    monkeypatch.setattr(policy, "build_market_orders", market)
    monkeypatch.setattr(planner_day, "build_param_grid", grid)
    return calls


# ============================================================ PERF-003: order

def test_perf003_ladder_order_matches_the_blueprint_text():
    """BLUEPRINT §3: L3 deny -> 对手区间细化 -> 候选重评分 -> 退化 L1/L2 cached."""
    assert [r.name for r in degrade.LADDER] == [
        degrade.STAGE_L3_DENY,
        degrade.STAGE_OPP_INTERVAL,
        degrade.STAGE_CANDIDATE_RESCORE,
        degrade.STAGE_CACHED_L1,
    ]
    assert degrade.STAGE_SAFETY not in [r.name for r in degrade.LADDER], (
        "safety must not be a rung -- '最后才动 safety' means it is never a rung "
        "at all, otherwise some level can switch it off")


def test_perf003_unimplemented_rungs_are_declared_as_such():
    """L3 deny is reserved for E7. Recording it as implemented would advertise
    protection that no code provides."""
    by_name = {r.name: r for r in degrade.LADDER}
    assert by_name[degrade.STAGE_L3_DENY].implemented is False
    for name in (degrade.STAGE_OPP_INTERVAL, degrade.STAGE_CANDIDATE_RESCORE,
                 degrade.STAGE_CACHED_L1):
        assert by_name[name].implemented is True, name


def test_perf003_stripping_is_always_a_prefix_of_the_fixed_order():
    """The invariant that makes the order structural rather than conventional:
    the stripped set is a prefix, so rung k+1 can never go before rung k."""
    names = [r.name for r in degrade.LADDER]
    for level in range(degrade.MAX_LEVEL + 1):
        assert degrade.stripped_stages(level) == tuple(names[:level])
        off = [n for n in names if not degrade.enabled(n, level)]
        assert off == names[:level], (level, off)


def test_perf003_safety_is_enabled_at_every_level():
    for level in range(-1, degrade.MAX_LEVEL + 3):
        assert degrade.enabled(degrade.STAGE_SAFETY, level) is True, level


def test_perf003_unknown_stage_raises_offline_and_is_inert_online():
    with pytest.raises(KeyError):
        degrade.enabled("no_such_stage", 0)
    set_run_mode(RunMode.ONLINE)
    assert degrade.enabled("no_such_stage", 0) is True


# ==================================================== PERF-003: overage -> level

def test_perf003_threshold_matches_the_frozen_budget():
    """The table below hardcodes 10s; if budget.json moves, the table is stale."""
    assert budget_mod.overage_degrade_threshold() == THRESHOLD


@pytest.mark.parametrize("remaining,expected", [
    (60.0, 0),   # healthy: full strength
    (10.5, 0),   # just above the threshold: still full strength
    (10.0, 1),   # "at or below which the ladder engages"
    (5.0, 2),
    (2.5, 3),
    (0.1, 4),
    (0.0, 4),    # bank exhausted: everything but safety
])
def test_perf003_overage_maps_to_the_documented_levels(remaining, expected):
    assert degrade.level_for_overage(remaining, THRESHOLD) == expected


def test_perf003_level_is_monotone_in_remaining_overage():
    prev = degrade.MAX_LEVEL
    for i in range(0, 6001):
        lvl = degrade.level_for_overage(i / 100.0, THRESHOLD)
        assert lvl <= prev, "level rose as overage rose at %.2f" % (i / 100.0)
        prev = lvl
    assert prev == 0


@pytest.mark.parametrize("bad", [None, "abc", float("nan")])
def test_perf003_unreadable_overage_uses_conservative_degrade(bad):
    assert degrade.level_for_overage(bad, THRESHOLD) == degrade.MAX_LEVEL


def test_perf003_zero_threshold_disables_the_predictive_trigger():
    assert degrade.level_for_overage(0.0, 0) == 0
    assert degrade.level_for_overage(60.0, 0) == 0


@pytest.mark.parametrize("step,hour,bucket", [
    (0, 0, "step0"), (24, 0, "day_boundary"), (25, 1, "normal"),
    (719, 23, "normal"), (None, None, "normal"),
])
def test_perf003_perf_bucket_selection(step, hour, bucket):
    assert degrade.bucket_for(step, hour) == bucket


# ============================================ PERF-003: what the agent really does

# level:                       0      1      2      3      4
# overage:                    60     10      5    2.5      0
_LEVEL_TABLE = [
    #  overage, level, track, rescore_allowed, market, decide
    (60.0, 0, True, True, True, True),
    (10.0, 1, True, True, True, True),
    (5.0, 2, False, True, True, True),
    (2.5, 3, False, False, True, True),
    (0.0, 4, False, None, False, False),
]


@pytest.mark.parametrize("overage,level,track,rescore,market,decide", _LEVEL_TABLE)
def test_perf003_agent_strips_exactly_the_documented_stages(
        base_obs, spy, overage, level, track, rescore, market, decide):
    obs, cfg = base_obs
    # Use the first post-book turn. During the frozen opening market actions are
    # intentionally supplied by opening_book rather than market_planner, so a
    # step-0 spy would not exercise this ladder boundary.
    action = policy.agent(_obs(obs, day=2, hour=1, overage=overage), cfg)

    assert degrade.level_for_overage(overage, THRESHOLD) == level
    assert (spy["decide"] > 0) is decide, spy
    assert (spy["market"] > 0) is market, spy
    assert (spy["track"] > 0) is track, spy
    if rescore is not None:
        assert spy["rescore_allowed"] == [rescore], spy
    # safety runs at every single level -- this is the "永不被关闭" claim
    assert spy["sanitize"] > 0, spy
    assert action == sanitize(action), "action left the pipeline unsanitised"


def test_perf003_max_degrade_without_a_cached_plan_returns_pass(base_obs, spy):
    """PERF-004's "cache/PASS": starved on the very first turn, there is nothing
    to reuse, so the agent must emit a well-formed PASS rather than improvise."""
    obs, cfg = base_obs
    action = policy.agent(_obs(obs, overage=0.0), cfg)
    assert action["farmer"] == ["PASS"]
    assert action["market"] == []
    assert spy["decide"] == 0 and spy["market"] == 0
    assert spy["sanitize"] > 0


def test_perf003_max_degrade_reuses_the_cached_plan(base_obs, spy):
    """With a plan already cached, rung 4 keeps the unit actions running off it
    and only drops the market layer."""
    obs, cfg = base_obs
    policy.agent(_obs(obs, day=2, hour=1, overage=60.0), cfg)   # warm post-book cache
    assert spy["decide"] == 1
    action = policy.agent(_obs(obs, day=2, hour=2, overage=0.0), cfg)
    assert spy["decide"] == 1, "rung 4 must not re-plan"
    assert spy["market"] == 1, "rung 4 must not compose market orders"
    assert action["market"] == []
    assert action == sanitize(action)


def test_perf003_degraded_rescore_uses_the_pinned_winner_not_the_search(
        base_obs, spy):
    obs, cfg = base_obs
    policy.agent(_obs(obs, overage=2.5), cfg)  # level 3
    assert spy["rescore_allowed"] == [False]
    assert spy["grid"] == 0, "the param-grid search must not run at level 3"


def test_perf003_full_strength_turn_still_runs_the_search(base_obs, spy):
    obs, cfg = base_obs
    policy.agent(_obs(obs, overage=60.0), cfg)
    assert spy["grid"] == 1, "level 0 must not skip the candidate re-score"


def test_perf003_pinned_fallback_matches_the_live_grid_winner():
    """Anti-drift: fallback, online proxy, and promoted E5 A/B must agree.

    The detailed E4 winner is a mean-field feasibility score and may select a
    different land count; it must not overwrite the independent live E5 gate.
    """
    import json
    import os
    from src.agent.ledger.param_grid import build_param_grid
    winner = build_param_grid(detailed=False).get("winner")
    assert winner is not None
    result_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "src", "agent", "experiments", "results", "e5_land.json",
    )
    with open(result_path, encoding="utf-8") as handle:
        selected = json.load(handle)["decision"]["selected_cap"]
    assert (planner_day.FALLBACK_BUY_LAND
            == winner["params"].get("buy_land")
            == planner_day.ANIMAL_MAX_EXTRA_LAND
            == selected)


def test_perf003_frozen_opening_survives_early_degrade_rungs(base_obs):
    """The verified opening action remains available when optional refinement
    and candidate re-scoring are stripped."""
    obs, cfg = base_obs
    a0 = policy.agent(_obs(obs, overage=60.0), cfg)
    policy.reset_sessions()
    planner_day._WINNER_CACHE = None
    a2 = policy.agent(_obs(obs, overage=5.0), cfg)
    assert a0 == a2


# ================================================================== PERF-004

def _drive(base, cfg, turns, sleep_s, budgets=None, monkeypatch=None):
    """Drive policy.agent over `turns` synthetic turns with a slow planner.

    Returns (slow_calls, actions). `budgets` is injected through the budget
    loader, which is where the controller reads its allowance from.
    """
    calls = {"n": 0}
    real_decide = policy.decide

    def slow_decide(state, allow_rescore=True, opp_intervals=None, **kwargs):
        calls["n"] += 1
        time.sleep(sleep_s)
        return real_decide(state, allow_rescore=allow_rescore,
                           opp_intervals=opp_intervals, **kwargs)

    monkeypatch.setattr(policy, "decide", slow_decide)
    if budgets is not None:
        monkeypatch.setattr(budget_mod, "perf_budget", lambda path=None: dict(budgets))

    actions = []
    for t in range(turns):
        actions.append(policy.agent(_obs(base, day=t // 24, hour=t % 24), cfg))
    return calls["n"], actions


TURNS = 40
SLEEP = 0.36  # > the frozen 0.30s normal-turn allowance in budget.json


def test_perf004_slow_planner_is_shed_instead_of_being_paid_every_turn(
        base_obs, monkeypatch):
    """Differential against the SAME injected slowness.

    The control arm raises the allowance out of reach so the ladder cannot
    engage; it therefore pays for the slow planner on every turn. If the
    treatment arm pays the same amount, the ladder is decorative.
    """
    obs, cfg = base_obs

    with monkeypatch.context() as m:
        control, _ = _drive(obs, cfg, TURNS, SLEEP, monkeypatch=m,
                            budgets={"step0": 999.0, "normal": 999.0,
                                     "day_boundary": 999.0})
    assert control == TURNS, (
        "control arm should pay on every turn; got %d/%d" % (control, TURNS))

    policy.reset_sessions()
    planner_day._WINNER_CACHE = None

    with monkeypatch.context() as m:
        treated, actions = _drive(obs, cfg, TURNS, SLEEP, monkeypatch=m)

    assert treated < control / 2.0, (
        "the ladder shed only %d of %d slow calls -- it is not reacting"
        % (control - treated, control))
    assert treated >= 1, "the ladder must still re-probe, not give up forever"
    assert all(a == sanitize(a) for a in actions), "degraded action left unsanitised"
    assert all(isinstance(a, dict) and "farmer" in a and "market" in a
               for a in actions)


def test_perf004_the_latch_recovers_when_the_slowness_goes_away(base_obs):
    """Hysteresis: a transient stall must not be a life sentence."""
    # A 1e-9s allowance makes every turn an overrun without any sleeping.
    # (A literal 0 would be falsy and read as "no allowance configured".)
    ctl = degrade.DegradeController(threshold=THRESHOLD,
                                    budgets={"step0": 0.5, "normal": 1e-9,
                                             "day_boundary": 0.1},
                                    recover_turns=3)
    for _ in range(degrade.MAX_LEVEL):
        ctl.begin_turn(60.0, 5, 5)
        # Windows QPC can return a 0 delta for two back-to-back calls; 1ms is
        # well above that granularity and still << the 1e-9 "always overrun"
        # budget the test is trying to force.
        time.sleep(0.001)
        ctl.end_turn()
    assert ctl.floor == degrade.MAX_LEVEL, ctl.snapshot()

    ctl._budgets = {"step0": 0.5, "normal": 10.0, "day_boundary": 0.1}
    for _ in range(3 * degrade.MAX_LEVEL):
        ctl.begin_turn(60.0, 5, 5)
        ctl.end_turn()
    assert ctl.floor == 0, ctl.snapshot()


def test_perf004_in_turn_escalation_cannot_resurrect_a_cut_stage():
    """level_now() is re-read mid-turn, so it must be monotone within a turn."""
    ctl = degrade.DegradeController(threshold=THRESHOLD,
                                    budgets={"step0": 0.02, "normal": 0.02,
                                             "day_boundary": 0.02})
    ctl.begin_turn(60.0, 5, 5)
    seen = [ctl.level_now()]
    for _ in range(4):
        time.sleep(0.015)
        seen.append(ctl.level_now())
    assert seen == sorted(seen), seen
    assert seen[0] == 0 and seen[-1] == degrade.MAX_LEVEL, seen


def test_perf004_episode_survives_a_slow_planner_without_error(monkeypatch):
    """Full 720-turn episode with a planner that blows the normal-turn
    allowance every time it runs. The ladder is what keeps this affordable."""
    from kaggle_environments import make
    import main

    real_decide = policy.decide
    calls = {"n": 0}

    def slow_decide(state, allow_rescore=True, opp_intervals=None, **kwargs):
        calls["n"] += 1
        time.sleep(SLEEP)
        return real_decide(state, allow_rescore=allow_rescore,
                           opp_intervals=opp_intervals, **kwargs)

    monkeypatch.setattr(policy, "decide", slow_decide)

    env = make("kaggriculture", configuration={"seed": 0})
    env.run([main.agent, "pass"])

    assert [s.status for s in env.state] == ["DONE", "DONE"], [s.status for s in env.state]
    assert env.state[0].reward is not None, "reward is None -> the env flagged the agent"
    assert calls["n"] < 720 / 4.0, (
        "the slow planner ran %d/720 turns; the latch is not shedding it" % calls["n"])
    # The framework debits max(0, duration - actTimeout) from a 60s bank.
    assert env.state[0].observation["remainingOverageTime"] > 0


def test_perf004_a_raising_planner_still_yields_a_valid_action_online(base_obs, monkeypatch):
    """ONLINE must never surface an exception, degraded or not (INV-001/015)."""
    obs, cfg = base_obs

    def boom(*a, **k):
        raise RuntimeError("injected planner failure")

    monkeypatch.setattr(policy, "decide", boom)
    set_run_mode(RunMode.ONLINE)
    action = policy.agent(_obs(obs, overage=60.0), cfg)
    assert action == {"farmer": ["PASS"], "hands": [], "market": []}


# ============================================================ no-pressure guard

# Exact seed-0 reward of the current healthy agent-vs-PASS reference episode.
# This is a joint code/config/engine anchor, so any intentional strategy change
# must re-derive it and explain the new behavior rather than mechanically nudging
# the number. The historical pure-crop 1.32.6 anchor was 5135.0; the previous
# cow/sheep financing strategy was 25282.0; the no-expansion terminal-logistics
# anchor history: 76222.0 (pre-structure-commit) -> 69723.0 (structure-commit
# removed the old occasional overbuild) -> 80825.0 (SELL_CAP_PER_TURN 8 -> 16:
# the paired win-rate gate proved *throttling* regresses, so loosening the
# steady-state sell cap captures more of the produced surplus without losing
# head-to-head -- mean balance vs the champion rose ~+2200 while win/loss stayed
# a tie) -> 79605.0. The final step promotes the Hungarian min-cost router
# (routing_mode="hungarian" in strategy.json): on seed0-vs-PASS the legacy
# greedy router edges it by ~1.5% (79605 < 80825), but that single seed is not
# representative -- multi-seed head-to-head means are substantially higher and
# the win-rate gate vs the champion is non-regressed (tie). This is a routing
# behaviour change, not an overage-budget perturbation. The corrected isolated
# gate then promoted the diversified 25W/15M/12C/8T/12S one-land crop mix;
# seed0-vs-PASS rose from 79605 to 101457 without changing the degrade ladder.
#
# 101457 -> 111948 (2026-08-12 take-over, two independent causal fixes; the
# degrade ladder itself is untouched -- both tests below still assert inertness):
#
#   1. HIRE-QUEUE-001 (+5738, measured in isolation at the OLD crew size of 8).
#      Only MAX_MARKET_ORDERS==10 orders are honoured per turn and the engine
#      silently DROPS the rest. The entire morning hire batch was emitted at
#      hour 0 ahead of the animal feed and BUY_ANIMAL orders, so on any day the
#      crew exceeded ~7 the feed order fell off the end of the queue and the
#      herd went unfed. Hires are now spread over hours 0..HIRE_LAST_HOUR with
#      the SELL side reserving room for them, and plan["hire_count"] became a
#      set-point (target crew) that prices the Fibonacci ladder from the live
#      `hires_today` instead of restarting it at fib(0) on every top-up call.
#
#   2. HANDS_PER_DAY 8 -> 10 (+4753 on this seed). Measured dose-response, NOT
#      replay imitation: tools/hand_land_sweep.py over seeds 0/1/2 gives
#      min-over-seeds 103025 (crew 8), 106366 (crew 10), 102547 (crew 12), and
#      91968 (crew 14, seed 0) -- an INTERIOR optimum at 10 that wins on all
#      three seeds individually. The hire ladder is convex (cumulative fib 54 /
#      143 / 376 / 986 for crews of 8/10/12/14) while the 50 tiles of a
#      2-quadrant farm are already saturated at about ten actors, so hands 11+
#      are pure wage burn. Buying land to feed a larger crew does not rescue it
#      either (crew 10, seed 0: 1 extra quadrant 111948, 2 extra 102066, 3 extra
#      89310), which is why the replay-shaped "top seats run 14 hands and 3-4
#      quadrants" reading was rejected rather than copied.
#
# 111948 -> 122717 (2026-08-12, FERT-PAIR-001: the strawberry fertilizer pair).
#   The engine settles an ongoing production event as
#       yield_units += 2 if (was_watered and fertilized_until_day >= day) else 1
#   (kaggriculture.py:786-787), so water ALONE is worth nothing on an ongoing
#   tile and fertilizer ALONE is worth nothing: only the PAIR pays, and only on
#   a settle day. We were doing neither -- `_needs_water` explicitly skipped
#   ongoing tiles ("ongoing crops gain no yield from water", half true and
#   therefore expensive) and market_planner SOLD every collected FERTILIZER,
#   despite FERTILIZER having NO town sink (excluded from TOWN_CENTER_PRODUCTS,
#   listed by no shop) so that our own dumping walked its quote toward
#   0.40*base. We were converting a 240-per-unit input into ~40-70 of cash.
#
#   Derived before it was measured (tools/fertilizer_roi.py): STRAWBERRY +280
#   per tile, TOMATO +40, and every one-shot crop NEGATIVE because max_yield
#   clamps away the doubling. Only STRAWBERRY was adopted -- see FERTILIZE_CROPS
#   in constants.py for why tomato's +40 is inside the noise.
#
#   Paired ablation, lever as the ONLY difference (tools/fertilizer_ablation.py,
#   replay_catalog/references/fertilizer-ablation.json):
#       seed 0  111948 -> 122717  (+9.62%)      seed 3  123876 -> 130861 (+5.64%)
#       seed 1  106366 -> 118215 (+11.14%)      seed 4  107328 -> 114788 (+6.95%)
#       seed 2  113265 -> 124459  (+9.88%)
#   5/5 seeds improved, worst +6985, mean +9651. The paired design matters: the
#   single-seed number alone is indistinguishable from a seed lottery, which is
#   how the 14-hand candidate previously fooled us.
#
# STRAW-ACRE-001 re-pin (122717 -> 122441): planner_day.ONE_LAND_STRAWBERRY_CAP
#   12 -> 18. The 12-tile cap predates the pair lever above, when a strawberry
#   settle produced 1 unit; it now produces 2, so the cap was no longer the
#   argmax of its own objective. tools/strawberry_acreage_sweep.py over
#   (straw, melon) found (18, 15) best on the min-over-seeds rule:
#       (12,15) min 118215 mean 121797   <- previous
#       (18,15) min 122441 mean 123928   <- adopted
#       (24,15) byte-identical to (18,15) -> 18 is an interior optimum; the
#                planner asked for more tiles and the board had none left.
#   Dropping MELON to 8 raised the FERTILIZE count but LOWERED reward: melon's
#   250 base still beats a marginal strawberry tile, so this is not "more
#   strawberry is better".
#
#   NOTE seed 0 gets slightly WORSE (122717 -> 122441) while the min over seeds
#   improves by +4226. Promotion was decided by the gate, not by seed 0:
#   tools/winrate_gate.py --mode file vs the FERT-PAIR-001 build (af14b0f),
#   seeds 0..11 -> 17W/0D/7L, paired 0.708, Wilson95% [0.508, 0.851],
#   0 crashes, VERDICT=STRICTLY_BETTER. Sum of paired deltas +31964 over 24
#   games (~+1.6%/game). Caveat for whoever revisits this: the Wilson lower
#   bound is only just clear of 0.5, and seeds 0/4/6/10/11 returned identical
#   results in both seat orientations, so the effective independent sample is
#   nearer 12 than 24. This is a real but SMALL edge -- do not treat it as
#   settled headroom, and re-measure it if the crop mix moves again.
# TOP1-CAP2-001 production re-pin: conditional mixed herd, capped at three
# total quadrants. Strict file gate vs online anchor 55471421: 8/8 clusters.
# Distilled-v1 production (wheat=50, melon=15) plus promoted terminal_sweep.
# Keep deliberate production changes visible in SUBMISSIONS/RESEARCH before
# updating this oracle.
HEALTHY_SEED0_REWARD = 151561.0


@pytest.mark.release
def test_degrade_is_inert_on_a_healthy_episode(monkeypatch):
    """INV-013's other half: the ladder must cost nothing when nothing is wrong.

    Compare the current candidate with and without the degrade trigger. This
    owns degrade inertness, not a particular production strategy fingerprint.
    """
    from kaggle_environments import make
    import main

    def run_once():
        policy.reset_sessions()
        actions = []

        def recording_agent(observation, configuration):
            action = main.agent(observation, configuration)
            actions.append(action)
            return action

        env = make("kaggriculture", configuration={"seed": 0})
        env.run([recording_agent, "pass"])
        snapshots = [s.controller.snapshot() for s in policy._SESSIONS.values()]
        return env, actions, snapshots

    normal_env, normal_actions, normal_snapshots = run_once()

    real_controller = degrade.DegradeController

    def no_degrade_controller():
        return real_controller(
            threshold=0,
            budgets={"step0": float("inf"), "day_boundary": float("inf"),
                     "normal": float("inf")},
        )

    monkeypatch.setattr(degrade, "DegradeController", no_degrade_controller)
    reference_env, reference_actions, _ = run_once()

    assert [s.status for s in normal_env.state] == ["DONE", "DONE"]
    assert [s.status for s in reference_env.state] == ["DONE", "DONE"]
    assert normal_actions == reference_actions
    assert [s.reward for s in normal_env.state] == [
        s.reward for s in reference_env.state
    ]
    assert normal_snapshots, "no session was recorded"
    for snap in normal_snapshots:
        assert snap["floor"] == 0, snap
        assert snap["peak_level"] == 0, snap
        assert snap["stripped"] == (), snap
