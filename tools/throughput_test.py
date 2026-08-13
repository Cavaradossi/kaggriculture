#!/usr/bin/env python3
"""Parallel simulator throughput probe -- set the scaling-curve starting point.

Measures full 30-day games/sec as a function of worker count, so we know the
compute budget for the offline search/distill pipeline (BLUEPRINT 16.19). The
endgame-solve prototype (16.19.4.1) showed the endgame lever is tiny, so the
"force" compute should go to MIDGAME strategic search; this probe tells us how
many games we can screen per hour of machine time.

Usage:
  ./.venv/bin/python tools/throughput_test.py --seeds 20 --max-workers 8
"""
from __future__ import annotations
import argparse
import json
import multiprocessing as mp
import os
import time

import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

_AGENT = None


def _init():
    global _AGENT
    os.chdir(ROOT)
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from main import agent as a
    _AGENT = a
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()


def _run(seed):
    import kaggle_environments
    env = kaggle_environments.make("kaggriculture", configuration={"seed": seed})
    env.run([_AGENT, "pass"])
    return float(env.state[0].reward or 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--max-workers", type=int,
                    default=min(8, (os.cpu_count() or 4)))
    args = ap.parse_args()
    os.chdir(ROOT)
    results = []
    for w in range(1, args.max_workers + 1):
        seeds = list(range(args.seeds))
        t0 = time.time()
        if w == 1:
            for s in seeds:
                _run(s)
        else:
            with mp.get_context("fork").Pool(w, initializer=_init) as p:
                p.map(_run, seeds)
        dt = time.time() - t0
        gps = args.seeds / dt
        results.append({"workers": w, "games": args.seeds,
                        "seconds": round(dt, 2), "games_per_sec": round(gps, 3)})
        print(f"workers={w:>2}  {args.seeds} games in {dt:>6.1f}s  -> "
              f"{gps:>5.2f} games/sec")
    os.makedirs("replay_catalog/references", exist_ok=True)
    with open("replay_catalog/references/throughput.json", "w") as fh:
        json.dump({"seeds_per_point": args.seeds, "results": results}, fh, indent=2)
    print("wrote replay_catalog/references/throughput.json")


if __name__ == "__main__":
    raise SystemExit(main())
