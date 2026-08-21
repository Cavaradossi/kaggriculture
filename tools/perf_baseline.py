"""T6 performance baseline (TESTING.md PERF-001/002).

Produces the numbers that ``tests/t6_stress/test_perf.py`` asserts on, and is
re-runnable as a standalone report:

    .venv/bin/python tools/perf_baseline.py            # report + budget verdict
    .venv/bin/python tools/perf_baseline.py --json     # machine readable
    .venv/bin/python tools/perf_baseline.py --child    # internal: cold-start probe

Why the cold start needs a subprocess: PERF-001 is "import + init + first
action inside budget". Once ``src.agent`` is imported and ``planner_day``'s
winner cache is warm, an in-process measurement reports the warm number and the
check goes false green. The child process measures a genuinely cold agent.

The env harness (`import kaggle_environments`, `make`, building observation 0)
is set up BEFORE the timer starts: that cost belongs to Kaggle's runner, not to
our actTimeout budget.

Exits non-zero when a measured bucket exceeds its budget.json allowance.
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

MARKER = "PERF_JSON "


def _pct(sorted_vals, q):
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(round(q * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def _summary(vals):
    s = sorted(vals)
    return {
        "n": len(s),
        "p50": _pct(s, 0.50),
        "p95": _pct(s, 0.95),
        "p99": _pct(s, 0.99),
        "max": s[-1] if s else 0.0,
    }


# ---------------------------------------------------------------- cold start

def _child_cold_start(seed=0):
    """Runs inside the child process; prints one MARKER line."""
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"seed": seed})
    obs = env.state[0].observation
    cfg = env.configuration

    t0 = time.perf_counter()
    import main  # noqa: F401  -- import cost is part of the first-act budget
    action = main.agent(obs, cfg)
    dt = time.perf_counter() - t0

    ok = isinstance(action, dict) and "farmer" in action and "market" in action
    print(MARKER + json.dumps({"cold_s": dt, "action_ok": bool(ok)}))


def measure_cold_start(seed=0, python=None):
    """Spawn a fresh interpreter and time `import main` + first `agent()`."""
    python = python or sys.executable
    out = subprocess.run(
        [python, os.path.abspath(__file__), "--child", "--seed", str(seed)],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    for line in out.stdout.splitlines():
        if line.startswith(MARKER):
            return json.loads(line[len(MARKER):])
    raise RuntimeError(
        "cold-start child produced no result\nstdout:\n%s\nstderr:\n%s"
        % (out.stdout, out.stderr)
    )


# ------------------------------------------------------------ episode buckets

def measure_episode(seed=0, steps=720):
    """One full episode, per-turn agent latency split into three buckets.

    Also counts param_grid rebuilds: PERF-002 requires that a normal turn does
    no full recompute, and a call counter is the only way to assert that
    without trusting the wall clock.
    """
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent import planner_day
    import main

    set_run_mode(RunMode.LOCAL_DEV)

    grid_calls = {"n": 0}
    real_grid = planner_day.build_param_grid

    def counting_grid(*a, **kw):
        grid_calls["n"] += 1
        return real_grid(*a, **kw)

    planner_day.build_param_grid = counting_grid
    planner_day._WINNER_CACHE = None  # force a cold search inside this episode

    samples = []  # (step, hour, seconds)

    def timed(observation, configuration):
        t0 = time.perf_counter()
        act = main.agent(observation, configuration)
        samples.append((int(observation.get("step", len(samples))),
                        int(observation.get("hour", -1)),
                        time.perf_counter() - t0))
        return act

    try:
        env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": steps})
        t0 = time.perf_counter()
        env.run([timed, "pass"])
        wall = time.perf_counter() - t0
    finally:
        planner_day.build_param_grid = real_grid

    step0 = samples[0][2] if samples else 0.0
    day_boundary = [s for (st, hr, s) in samples[1:] if hr == 0]
    normal = [s for (st, hr, s) in samples[1:] if hr != 0]

    return {
        "seed": seed,
        "turns": len(samples),
        "episode_wall_s": wall,
        "step0_s": step0,
        "day_boundary": _summary(day_boundary),
        "normal": _summary(normal),
        "param_grid_calls": grid_calls["n"],
        "status": [s.status for s in env.state],
        "reward": [s.reward for s in env.state],
    }


# ------------------------------------------------------------------- reporting

def collect(seed=0):
    from src.agent import budget as budget_mod

    budget_mod.reset_cache()
    pb = budget_mod.perf_budget()
    cold = measure_cold_start(seed)
    ep = measure_episode(seed)
    verdict = {
        "step0": cold["cold_s"] <= pb["step0"],
        "normal_p99": ep["normal"]["p99"] <= pb["normal"],
        "day_boundary_p99": ep["day_boundary"]["p99"] <= pb["day_boundary"],
        "single_grid_build": ep["param_grid_calls"] <= 1,
    }
    return {"budget": pb, "cold_start": cold, "episode": ep, "verdict": verdict}


def render(rep):
    pb, cold, ep = rep["budget"], rep["cold_start"], rep["episode"]
    lines = [
        "T6 PERF BASELINE (seed=%d, %d turns)" % (ep["seed"], ep["turns"]),
        "",
        "%-18s %10s %10s %10s %10s %10s  %s" % (
            "bucket", "p50", "p95", "p99", "max", "budget", "verdict"),
        "-" * 88,
        "%-18s %10s %10s %10.4f %10.4f %10.3f  %s" % (
            "step0 (cold proc)", "-", "-", cold["cold_s"], cold["cold_s"],
            pb["step0"], "PASS" if rep["verdict"]["step0"] else "OVER BUDGET"),
        "%-18s %10.5f %10.5f %10.5f %10.5f %10.3f  %s" % (
            "day_boundary",
            ep["day_boundary"]["p50"], ep["day_boundary"]["p95"],
            ep["day_boundary"]["p99"], ep["day_boundary"]["max"],
            pb["day_boundary"],
            "PASS" if rep["verdict"]["day_boundary_p99"] else "OVER BUDGET"),
        "%-18s %10.5f %10.5f %10.5f %10.5f %10.3f  %s" % (
            "normal",
            ep["normal"]["p50"], ep["normal"]["p95"],
            ep["normal"]["p99"], ep["normal"]["max"], pb["normal"],
            "PASS" if rep["verdict"]["normal_p99"] else "OVER BUDGET"),
        "",
        "param_grid builds per episode : %d (PERF-002 requires <= 1)" % ep["param_grid_calls"],
        "episode wall                  : %.3fs" % ep["episode_wall_s"],
        "status / reward               : %s / %s" % (ep["status"], ep["reward"]),
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.child:
        _child_cold_start(args.seed)
        return 0

    rep = collect(args.seed)
    print(json.dumps(rep, indent=2) if args.json else render(rep))
    return 0 if all(rep["verdict"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
