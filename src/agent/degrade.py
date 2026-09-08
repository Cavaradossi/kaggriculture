"""Performance degrade ladder (BLUEPRINT §3, layer 0).

BLUEPRINT §3 fixes the strip order, not just the fact that we degrade:

    "越版本化安全阈值按固定序剥离：L3 deny -> 对手区间细化 -> 候选重评分
     -> 退化 L1/L2 cached；最后才动 safety。"

and §4 pins the dependency direction that makes the ladder trustworthy:

    "`safety_layer` 只依赖第 0-1 层与 capability profile，不依赖对手区间细化
     与 L3 deny（保证降级路径不被上层污染）。"

Design notes that matter for review
-----------------------------------

1. **The order is structural, not conventional.** The degrade state is a single
   integer ``level``; the stripped set is always the first ``level`` entries of
   ``LADDER``. It is therefore impossible to strip rung 3 while rung 2 is still
   running, which is the failure mode a per-flag design invites. ``safety`` is
   deliberately NOT a rung, so no level can turn it off.

2. **Two independent triggers, combined with max().**

   * *Predictive* -- ``remainingOverageTime`` from the observation compared with
     ``budget.overage_degrade_threshold()``. This is the signal Kaggle actually
     gives us: the framework debits ``max(0, duration - actTimeout)`` from a 60s
     bank, so a falling bank means we have already been overrunning the 1s
     ``actTimeout`` and are heading for a hard timeout.
   * *Reactive* -- our own wall clock against ``budget.perf_budget_s[bucket]``.
     The overage bank only moves after a turn breaches the full 1s actTimeout,
     which is far too late; the self-imposed per-bucket allowance (0.30s on a
     normal turn in the current profile) trips before actTimeout and gives us
     room to shed load first.

   The reactive trigger works at two timescales: *within* a turn it escalates
   immediately (a slow planner must not also buy us a slow market layer), and
   *across* turns it latches a floor with hysteresis so one GC pause cannot
   permanently cripple the agent, while a persistent slowdown is only re-probed
   once every ``recover_turns`` turns.

3. **What this cannot do.** There is no preemption. A single call that blocks
   for 5s cannot be interrupted from pure Python without threads, and killing a
   CPU-bound thread is not possible under the GIL. The ladder therefore shrinks
   the *number* of expensive calls, it does not bound the duration of one call
   already in flight. This is stated plainly so no test claims otherwise.
"""
import time
from collections import namedtuple

from src.agent import budget as budget_mod
from src.agent.contracts import RunMode, get_run_mode

# ``implemented`` records whether stripping the rung currently changes what the
# agent does. A rung that no code queries yet must say so, otherwise a future
# reader assumes protection that does not exist.
Rung = namedtuple("Rung", "name implemented note")

STAGE_MARKET_DENIAL = "l3_deny"
STAGE_OPP_INTERVAL = "opponent_interval"
STAGE_CANDIDATE_RESCORE = "candidate_rescore"
STAGE_PLAN_REBUILD = "cached_l1_plan"
STAGE_SAFETY = "safety"

#: Fixed strip order, first stripped first. Mirrors BLUEPRINT §3 verbatim.
LADDER = (
    Rung(STAGE_MARKET_DENIAL, False,
         "E7 has not landed. The rung is reserved so the documented order does "
         "not shift under later work; nothing queries it yet."),
    Rung(STAGE_OPP_INTERVAL, True,
         "opponent_tracker.update; the day planner keeps the last cached "
         "intervals while fresh refinement is stripped."),
    Rung(STAGE_CANDIDATE_RESCORE, True,
         "the ledger param-grid search; falls back to the pinned winner."),
    Rung(STAGE_PLAN_REBUILD, True,
         "reuse the cached day plan and drop the market layer (TESTING.md "
         "PERF-004 'return cache/PASS')."),
)

MAX_LEVEL = len(LADDER)

_STAGE_INDEX = {rung.name: i for i, rung in enumerate(LADDER)}

#: In-turn escalation thresholds, as multiples of the bucket allowance.
_OVER_ALLOWANCE_LEVEL = MAX_LEVEL - 1   # spent the allowance: shed everything cheap
_HARD_OVER_MULTIPLE = 2.0               # 2x the allowance: cached plan only
_DEFAULT_RECOVER_TURNS = 8


# ----------------------------------------------------------------- stage gate

def enabled(stage, level):
    """Is ``stage`` still running at degrade ``level``?

    ``safety`` is not a rung and is always True -- that is the whole point of
    "最后才动 safety". An unknown stage name is a programming error: it raises
    everywhere except ONLINE, where a typo must not cost the episode.
    """
    if stage == STAGE_SAFETY:
        return True
    idx = _STAGE_INDEX.get(stage)
    if idx is None:
        if get_run_mode() == RunMode.ONLINE:
            return True
        raise KeyError(
            "unknown degrade stage %r; known stages: %s"
            % (stage, [r.name for r in LADDER] + [STAGE_SAFETY])
        )
    return int(level) < idx + 1


def stripped_stages(level):
    """The stages stripped at ``level``, in strip order."""
    n = max(0, min(int(level), MAX_LEVEL))
    return tuple(r.name for r in LADDER[:n])


# ------------------------------------------------------------ predictive level

def level_for_overage(remaining, threshold):
    """Map the remaining overage bank onto a degrade level.

    Monotone non-increasing in ``remaining``: more time left never degrades
    harder. Engages at ``remaining <= threshold`` (the wording budget.json
    commits to) and reaches MAX_LEVEL only when the bank is exhausted.

    An unreadable signal maps to MAX_LEVEL. The parser should normalize the
    ordinary server field before this point; if a malformed value reaches the
    ladder, the conservative choice is to keep safety and shed optional work.
    """
    try:
        r = float(remaining)
        thr = float(threshold)
    except (TypeError, ValueError):
        return MAX_LEVEL
    if r != r or thr != thr:  # NaN
        return MAX_LEVEL
    if thr <= 0:
        # A zero/negative threshold disables the predictive trigger rather than
        # pinning every turn at max degrade. The reactive latch still applies.
        return 0
    if r > thr:
        return 0
    if r <= 0:
        return MAX_LEVEL
    band = thr / float(MAX_LEVEL)
    return max(1, min(MAX_LEVEL, MAX_LEVEL - int(r // band)))


def bucket_for(step, hour):
    """Which perf_budget_s bucket this turn is measured against."""
    try:
        step = int(step)
        hour = int(hour)
    except (TypeError, ValueError):
        return "normal"
    if step <= 0:
        return "step0"
    return "day_boundary" if hour == 0 else "normal"


# -------------------------------------------------------------- the controller

class DegradeController:
    """Per-episode, per-player degrade state.

    ``threshold`` / ``budgets`` default to the frozen budget.json values and are
    injectable so tests can drive the ladder without editing shipped params.
    """

    def __init__(self, threshold=None, budgets=None,
                 recover_turns=_DEFAULT_RECOVER_TURNS):
        self._threshold = threshold
        self._budgets = budgets
        self._recover_turns = max(1, int(recover_turns))
        # latched floor from cross-turn overruns
        self._floor = 0
        self._clean_streak = 0
        # per-turn state
        self._t0 = None
        self._allowance = None
        self.bucket = "step0"
        self.entry_level = 0
        self.peak_level = 0
        # counters, for tests and for the offline perf report
        self.turns = 0
        self.overruns = 0
        self.last_elapsed = 0.0

    # -- config ------------------------------------------------------------
    def _threshold_value(self):
        if self._threshold is not None:
            return self._threshold
        return budget_mod.overage_degrade_threshold()

    def _allowance_for(self, bucket):
        table = self._budgets if self._budgets is not None else budget_mod.perf_budget()
        try:
            return float(table.get(bucket))
        except (TypeError, ValueError):
            return None

    @property
    def floor(self):
        return self._floor

    # -- turn lifecycle ----------------------------------------------------
    def begin_turn(self, remaining_overage, step, hour):
        """Start the turn clock and return the entry degrade level."""
        self.bucket = bucket_for(step, hour)
        self._allowance = self._allowance_for(self.bucket)
        predictive = level_for_overage(remaining_overage, self._threshold_value())
        self.entry_level = max(predictive, self._floor)
        self.peak_level = self.entry_level
        self._t0 = time.perf_counter()
        return self.entry_level

    def elapsed(self):
        return 0.0 if self._t0 is None else time.perf_counter() - self._t0

    def _in_turn_level(self):
        """Escalation from the wall clock *inside* the current turn."""
        if self._t0 is None or not self._allowance:
            return 0
        used = (time.perf_counter() - self._t0) / self._allowance
        if used < 1.0:
            return 0
        return MAX_LEVEL if used >= _HARD_OVER_MULTIPLE else _OVER_ALLOWANCE_LEVEL

    def level_now(self):
        """Effective level at this instant. Re-read before each optional stage.

        Monotone within a turn: the clock only moves forward, and the entry
        level is a floor, so a stage can never be re-enabled after being cut.
        """
        lvl = max(self.entry_level, self._in_turn_level())
        if lvl > self.peak_level:
            self.peak_level = lvl
        return lvl

    def stage_on(self, stage):
        return enabled(stage, self.level_now())

    def end_turn(self):
        """Close the turn clock and update the latched floor. Never raises."""
        if self._t0 is None:
            return self._floor
        elapsed = time.perf_counter() - self._t0
        self._t0 = None
        self.last_elapsed = elapsed
        self.turns += 1
        if self._allowance and elapsed > self._allowance:
            self.overruns += 1
            self._clean_streak = 0
            if self._floor < MAX_LEVEL:
                self._floor += 1
        else:
            self._clean_streak += 1
            if self._floor > 0 and self._clean_streak >= self._recover_turns:
                # Re-probe: a transient slowdown must not be a life sentence,
                # and a persistent one is re-paid only once every N turns.
                self._floor -= 1
                self._clean_streak = 0
        return self._floor

    # -- reporting ---------------------------------------------------------
    def snapshot(self):
        return {
            "bucket": self.bucket,
            "entry_level": self.entry_level,
            "peak_level": self.peak_level,
            "floor": self._floor,
            "turns": self.turns,
            "overruns": self.overruns,
            "last_elapsed": self.last_elapsed,
            "stripped": stripped_stages(self.peak_level),
        }
