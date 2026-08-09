"""T6 performance (TESTING.md PERF-001/002).

The budgets come from ``params/budget.json`` -- never hardcoded here, so a
budget change cannot leave a stale assertion behind (BLUEPRINT §10: thresholds
live in prereg or the frozen budget, not in the test body).

Measurement lives in ``tools/perf_baseline.py`` so the same numbers can be
regenerated as a standalone report.
"""
import importlib.util
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent import budget as budget_mod  # noqa: E402


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


perf = _load_tool("perf_baseline")


@pytest.fixture(scope="module")
def budget():
    budget_mod.reset_cache()
    return budget_mod.perf_budget()


@pytest.fixture(scope="module")
def episode():
    return perf.measure_episode(seed=0)


@pytest.fixture(scope="module")
def cold():
    return perf.measure_cold_start(seed=0)


# ---------------------------------------------------------------- PERF-001

def test_perf001_cold_start_within_budget(cold, budget):
    """import + init + first action, measured in a FRESH interpreter.

    Measuring in-process would time a warm `planner_day._WINNER_CACHE` and
    report a number two orders of magnitude too good.
    """
    assert cold["action_ok"], "cold start did not produce a usable action"
    assert cold["cold_s"] <= budget["step0"], (
        "cold start %.4fs exceeds the step0 budget %.3fs -- online actTimeout is "
        "1s on slower hardware, so this is a submission risk, not a nit"
        % (cold["cold_s"], budget["step0"])
    )


def test_perf001_no_heavy_table_build_at_import_time():
    """Importing the agent must not do the work; §10/PERF-001 forbid building
    big tables or JIT-ing online. Import stays cheap and lazy."""
    import subprocess
    import time

    code = (
        "import time,sys; sys.path.insert(0, %r);"
        "t=time.perf_counter();"
        "import src.agent.policy;"
        "print('%%.4f' %% (time.perf_counter()-t))" % ROOT
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                         capture_output=True, text=True, timeout=120)
    elapsed = float(out.stdout.strip().splitlines()[-1])
    assert elapsed < 0.25, "importing policy took %.4fs (work leaked to import time)" % elapsed


# ---------------------------------------------------------------- PERF-002

def test_perf002_normal_turn_p99_within_budget(episode, budget):
    s = episode["normal"]
    assert s["n"] > 600, "expected the bulk of an episode to be normal turns, got %d" % s["n"]
    assert s["p99"] <= budget["normal"], (
        "normal-turn p99 %.5fs exceeds budget %.3fs" % (s["p99"], budget["normal"]))


def test_perf002_day_boundary_p99_within_budget(episode, budget):
    s = episode["day_boundary"]
    assert s["n"] >= 28, "expected ~29 day boundaries in a 720-turn episode, got %d" % s["n"]
    assert s["p99"] <= budget["day_boundary"], (
        "day-boundary p99 %.5fs exceeds budget %.3fs"
        % (s["p99"], budget["day_boundary"]))


def test_perf002_normal_turns_do_not_recompute_the_grid(episode):
    """"普通回合无全量重算": asserted with a call counter, not a stopwatch.

    A wall-clock assertion would pass on a fast machine even if the grid were
    rebuilt every turn; the counter cannot be fooled that way.
    """
    assert episode["param_grid_calls"] <= 1, (
        "param_grid was rebuilt %d times in one episode -- the day planner is "
        "recomputing on normal turns" % episode["param_grid_calls"])


def test_perf002_episode_completes_cleanly(episode):
    assert episode["status"] == ["DONE", "DONE"], episode["status"]
    assert episode["turns"] >= 700, episode["turns"]
    # false-green guard: a crashed agent would also be "fast"
    assert episode["reward"][0] > 3500, episode["reward"]
