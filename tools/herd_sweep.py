#!/usr/bin/env python3
"""Targeted herd-size A/B: sweep the REAL herd control param and report both
throughput (PASS opponent) and the resulting endgame herd size.

Discovery (2026-08-13): _staged_animal_targets() has two branches. When
YARN_STORE is an unlocked town shop (true for most of the game), the YARN
branch is taken and `yarn_branch_animals` (default 18) sets the herd ceiling
-> our agent runs 18-19 animals. Top-1 players hold ~13-14. The cap2 param
search's DEFAULT_GRID only swept `cow_branch_animals` (the OTHER branch), so it
missed the dominant lever. This tool isolates it.

Usage:
  ./.venv/bin/python tools/herd_sweep.py --param yarn_branch_animals \
      --values 12,14,18 --seeds 0,1,2
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _final_herd(obs):
    farm = (obs.get("farms") or [{}])[0]
    return len(farm.get("animal_structures", []) or [])


def run_one(param, value, seeds):
    from src.agent import strategy as strat
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from main import agent as live_agent
    from kaggle_environments import make

    with strat.temporary_overrides(
            params_by_layer={"staged_cap2": {"max_paid_land": 2, param: value}}):
        rewards, herds = [], []
        for seed in seeds:
            set_run_mode(RunMode.LOCAL_DEV)
            reset_sessions()
            env = make("kaggriculture", configuration={"seed": seed})
            env.run([live_agent, "pass"])
            rewards.append(float(env.state[0].reward or 0.0))
            herds.append(_final_herd(env.steps[-1][0].observation))
    return {
        "param": param,
        "value": value,
        "mean_reward": round(statistics.fmean(rewards), 1),
        "min_reward": round(min(rewards), 1),
        "mean_herd": round(statistics.fmean(herds), 1),
        "rewards": [round(r, 1) for r in rewards],
        "herds": herds,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--param", default="yarn_branch_animals")
    ap.add_argument("--values", default="12,14,18")
    ap.add_argument("--seeds", default="0,1,2")
    args = ap.parse_args()
    values = [int(v) for v in args.values.split(",") if v != ""]
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    print(f"sweeping {args.param} over {values}, seeds {seeds}", flush=True)
    rows = []
    for v in values:
        r = run_one(args.param, v, seeds)
        rows.append(r)
        print(f"  {args.param}={v:>3}  mean_reward={r['mean_reward']:>9.1f}  "
              f"mean_herd={r['mean_herd']:>5.1f}  herds={r['herds']}", flush=True)
    # Baseline (no override) for reference.
    base = run_one("__none__", 0, seeds)
    # __none__ is a no-op key; re-run cleanly without override:
    from src.agent import strategy as strat
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from main import agent as live_agent
    from kaggle_environments import make
    rewards, herds = [], []
    for seed in seeds:
        set_run_mode(RunMode.LOCAL_DEV); reset_sessions()
        env = make("kaggriculture", configuration={"seed": seed})
        env.run([live_agent, "pass"])
        rewards.append(float(env.state[0].reward or 0.0))
        herds.append(_final_herd(env.steps[-1][0].observation))
    print(f"  baseline      mean_reward={statistics.fmean(rewards):>9.1f}  "
          f"mean_herd={statistics.fmean(herds):>5.1f}  herds={herds}", flush=True)
    out = {"param": args.param, "rows": rows,
           "baseline": {"mean_reward": round(statistics.fmean(rewards), 1),
                        "mean_herd": round(statistics.fmean(herds), 1)}}
    with open("replay_catalog/references/herd_sweep.json", "w") as fh:
        json.dump(out, fh, indent=2)
    print("wrote replay_catalog/references/herd_sweep.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
