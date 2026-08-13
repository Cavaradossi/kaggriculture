#!/usr/bin/env python3
"""Brute-force parameter search over the staged_cap2 bundle (Point #3).

"力大砖飞" search: enumerate a grid of cap2-bundle parameter combinations,
score each by absolute throughput (coins) against a PASS opponent across several
seeds, PRUNE regressions vs the current production baseline, and rank survivors.
A second stage (winrate_gate) verifies the top survivors against real opponents;
this tool emits the ranked shortlist for that stage.

Why PASS-throughput first: it is a fast, seed-reproducible proxy for per-tile
efficiency. The real objective is paired win-rate, but running 12x2 winrate gates
per combo is too expensive to screen hundreds of cells, so we screen cheaply and
verify expensively. The pruning rule (mean AND min non-regression vs baseline)
mirrors the BLUEPRINT double-gate discipline to avoid seed-luck false positives.

Per Point #1, `max_paid_land` is pinned to 2 (3 quadrants) for every combo: the
evidence (land-cap-sweep, top-live-phase-profile) shows 4 quadrants is suboptimal,
so the search stays in the verified 3-quadrant regime.

Usage:
  ./.venv/bin/python tools/param_search.py --seeds 0,1,2,3,4,5 \
      --output replay_catalog/references/param_search.json
  ./.venv/bin/python tools/param_search.py --grid grid.json --workers 8
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import sys
import time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import multiprocessing as mp  # noqa: E402

# Fixed baseline params (current production, 3 quadrants).
BASE_OVERRIDES = {"max_paid_land": 2}

DEFAULT_GRID = {
    "first_land_day": [6, 7],
    "second_land_day": [10, 11],
    "second_land_min_herd": [10, 12],
    "cow_branch_animals": [12, 14],
    "yarn_branch_animals": [18],
    "strawberry_full_cap": [24, 30, 34],
    "wheat_full_cap": [40],
    "melon_early_cap": [20],
    "feed_pickup_batch": [2, 3],
}


def build_grid(spec):
    keys = list(spec.keys())
    combos = []
    for vals in itertools.product(*(spec[k] for k in keys)):
        combos.append(dict(zip(keys, vals)))
    return combos


# ---- per-process worker state -------------------------------------------
_AGENT = None
_STRATEGY = None


def _init_worker():
    global _AGENT, _STRATEGY
    os.chdir(ROOT)
    from main import agent as live_agent  # noqa: E402
    from src.agent import strategy as strat  # noqa: E402
    from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
    from src.agent.policy import reset_sessions  # noqa: E402
    _AGENT = live_agent
    _STRATEGY = strat
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()


def _run_one(combo, seeds):
    """Run one combo across seeds; return aggregated stats."""
    from src.agent import planner_day as pd  # local import for cache reset
    from kaggle_environments import make

    # Reset any cross-combo module caches that persist across games.
    pd._WINNER_CACHE = None
    pd.FALLBACK_BUY_LAND = 1

    with _STRATEGY.temporary_overrides(
            params_by_layer={"staged_cap2": {**BASE_OVERRIDES, **combo}}):
        rewards, verbs_total = [], Counter()
        quads_seen = []
        crashed = 0
        for seed in seeds:
            try:
                from src.agent.contracts import RunMode, set_run_mode
                from src.agent.policy import reset_sessions
                set_run_mode(RunMode.LOCAL_DEV)
                reset_sessions()
                env = make("kaggriculture", configuration={"seed": seed})
                env.run([_AGENT, "pass"])
                r = float(env.state[0].reward or 0.0)
                rewards.append(r)
                obs = env.steps[-1][0].observation
                farm = (obs.get("farms") or [{}])[0]
                quads_seen.append(len(farm.get("unlocked_quadrants", ["NW"])))
                for step in env.steps:
                    if not isinstance(step, list) or not isinstance(step[0], dict):
                        continue
                    act = step[0].get("action")
                    if isinstance(act, dict):
                        for ch in ("farmer", "hands", "market"):
                            v = act.get(ch)
                            cmds = [v] if ch == "farmer" else (v or [])
                            for c in cmds:
                                if isinstance(c, list) and c:
                                    verbs_total[c[0]] += 1
            except BaseException:
                crashed += 1
        if not rewards:
            return {"crashed": crashed, "mean": 0.0, "min": 0.0,
                    "max": 0.0, "quads": 0, "verbs": {}}
        return {
            "crashed": crashed,
            "mean": statistics_fmean(rewards),
            "min": min(rewards),
            "max": max(rewards),
            "quads": statistics_fmean(quads_seen),
            "verbs": {v: verbs_total.get(v, 0) for v in
                      ("WATER", "PLANT", "HARVEST", "FERTILIZE", "DIG",
                       "BUY_LAND", "SELL", "HIRE")},
        }


def statistics_fmean(xs):
    return sum(xs) / len(xs)


def worker_job(args):
    combo, seeds = args
    try:
        return (combo, _run_one(combo, seeds))
    except BaseException as e:  # never kill the pool
        return (combo, {"crashed": 1, "error": str(e), "mean": 0.0,
                        "min": 0.0, "max": 0.0, "quads": 0, "verbs": {}})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4,5")
    ap.add_argument("--grid", default=None, help="path to JSON grid spec")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument("--min-improvement", type=float, default=0.0,
                    help="min mean uplift over baseline to be a 'survivor'")
    ap.add_argument("--output", default="replay_catalog/references/param_search.json")
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    spec = json.load(open(args.grid)) if args.grid else DEFAULT_GRID
    combos = build_grid(spec)
    print(f"grid: {len(combos)} combos x {len(seeds)} seeds, "
          f"{args.workers} workers", flush=True)

    # Baseline (current production params, 3 quadrants).
    baseline = _baseline(spec, seeds)
    print(f"baseline mean={baseline['mean']:.0f} min={baseline['min']:.0f} "
          f"quads={baseline['quads']:.1f}", flush=True)

    jobs = [(c, seeds) for c in combos]
    ctx = mp.get_context("fork")
    with ctx.Pool(args.workers, initializer=_init_worker) as pool:
        results = pool.map(worker_job, jobs)

    rows = []
    for combo, stats in results:
        row = {"combo": combo, **stats}
        row["delta_mean"] = stats["mean"] - baseline["mean"]
        row["delta_min"] = stats["min"] - baseline["min"]
        rows.append(row)

    survivors = [r for r in rows
                 if r["crashed"] == 0
                 and r["delta_mean"] >= args.min_improvement
                 and r["min"] >= baseline["min"] * 0.98]
    survivors.sort(key=lambda r: (r["mean"], r["min"]), reverse=True)

    print(f"\nsurvivors (mean>=baseline, min>=0.98x): {len(survivors)}/{len(rows)}")
    print(f"{'rank':>4} {'mean':>10} {'min':>10} {'dmean':>9} {'quads':>5}  combo")
    for i, r in enumerate(survivors[:20]):
        c = r["combo"]
        short = ",".join(f"{k}={v}" for k, v in c.items())
        print(f"{i:>4} {r['mean']:>10.0f} {r['min']:>10.0f} "
              f"{r['delta_mean']:>+9.0f} {r['quads']:>5.1f}  {short}")

    report = {
        "seeds": seeds,
        "baseline": baseline,
        "n_combos": len(rows),
        "n_survivors": len(survivors),
        "survivors": survivors[:50],
        "all_rows": rows,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"\nwrote {args.output}")
    return 0


def _baseline(spec, seeds):
    """Measure the current production config (no overrides) for pruning."""
    # Import here so the worker initializer order doesn't matter for the parent.
    os.chdir(ROOT)
    from main import agent as live_agent  # noqa: E402
    from src.agent import strategy as strat  # noqa: E402
    from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
    from src.agent.policy import reset_sessions  # noqa: E402
    from kaggle_environments import make  # noqa: E402
    set_run_mode(RunMode.LOCAL_DEV)
    rewards, quads = [], []
    for seed in seeds:
        reset_sessions()
        env = make("kaggriculture", configuration={"seed": seed})
        env.run([live_agent, "pass"])
        rewards.append(float(env.state[0].reward or 0.0))
        obs = env.steps[-1][0].observation
        farm = (obs.get("farms") or [{}])[0]
        quads.append(len(farm.get("unlocked_quadrants", ["NW"])))
    return {"mean": statistics_fmean(rewards), "min": min(rewards),
            "max": max(rewards), "quads": statistics_fmean(quads),
            "note": "current production (strategy.json as-is)"}


if __name__ == "__main__":
    raise SystemExit(main())
