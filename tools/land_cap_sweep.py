#!/usr/bin/env python3
"""Dose-response over the number of extra quadrants we allow ourselves to own.

WHY THIS EXISTS
---------------
`tools/verb_profile.py` put our realised action mix next to the top-20 seats of
the cached top-live replay set and found one structural gap that dominates all
the tactical ones:

    verb                ours     top    ratio
    WATER              527.0  1025.3     0.51   <-- our engine runs at half scale
    BUY_LAND             1.0     2.0     0.50
    DIG                  6.0    40.5     0.15
    BUY_PRODUCT         12.0   118.6     0.10

Every top seat buys 2 extra quadrants (a few buy 3).  We buy 1.  On a 10x10
board a quadrant is 25 tiles, and LAND_PRICES = [1000, 2000, 4000], so the
second quadrant costs 2000 against an endgame bank of ~110k.  Owning 50 tiles
instead of 75 is very close to the observed 0.51 WATER ratio -- i.e. the thing
throttling our throughput is plausibly board size, not routing skill.

WHY THE EXISTING GUARD IS SUSPECT RATHER THAN WRONG
---------------------------------------------------
planner_day pins `ANIMAL_MAX_EXTRA_LAND = 1` with this justification:

    # Paired local ablation (seeds 0..2) gave cap-1 17.9k..25.3k
    # versus cap-2 13.1k..18.3k.

Those reward levels (17k..25k) date that measurement to a regime we have since
left: we now score ~120k with HANDS_PER_DAY=10, a diversified crop mix, and the
FERT-PAIR-001 strawberry lever that doubles a fertilized settle.  A second
quadrant is only worth its route cost if there is enough crew to water it and
enough per-tile value to justify the walk.  Both of those inputs changed after
that ablation, so the guard is re-measured here rather than trusted or dropped.

Corroborating evidence that we are land-bound *now*:
`tools/strawberry_acreage_sweep.py` found cap 24 produced byte-identical output
to cap 18 -- the planner asked for more strawberry tiles and the board had none
left to give.

WHAT HAS TO BE PATCHED
----------------------
Two independent guards clamp the target, so lifting one alone is a silent no-op:
  1. `_land_winner_buy()` -> the ledger grid winner, currently 1, memoised in
     the module global `_WINNER_CACHE`.
  2. `ANIMAL_MAX_EXTRA_LAND` -> the empirical route-cost guard above.
We set `_WINNER_CACHE` directly (deterministic, and skips re-running the grid
search per cell) plus `FALLBACK_BUY_LAND` so the degrade path agrees.

Note the bootstrap purchase is still cash-limited: `_affordable_land(seed_cost)`
can only buy the 1000 quadrant on turn 0, so quadrant 2 is acquired later by
`_live_land_target` once money clears 2000 + WORKING_CAPITAL.  That is the
intended progressive behaviour, not a bug in the sweep.

DECISION RULE (anti-overfitting)
--------------------------------
Report min-over-seeds as well as mean, and take the argmax on the MIN.  A cell
that wins on the mean while losing a seed is a seed-luck artifact, which is the
same rule tools/fertilizer_ablation.py and strawberry_acreage_sweep.py use.
A winner here is still only a CANDIDATE: promotion requires
tools/winrate_gate.py --mode file to return STRICTLY_BETTER.

Usage:
    ./.venv/bin/python tools/land_cap_sweep.py [--seeds 0,1,2] [--lands 1,2,3]
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from src.agent import planner_day  # noqa: E402

VERBS_OF_INTEREST = ("WATER", "PLANT", "HARVEST", "FERTILIZE", "DIG",
                     "BUY_LAND", "SELL", "HIRE")


def _count_verbs(env):
    tot = Counter()
    for step in env.steps:
        action = step[0].action
        if not isinstance(action, dict):
            continue
        ops = []
        farmer = action.get("farmer")
        if isinstance(farmer, list) and farmer:
            ops.append(farmer)
        for group in ("hands", "market"):
            for sub in (action.get(group) or []):
                if isinstance(sub, list) and sub:
                    ops.append(sub)
        for op in ops:
            if op and isinstance(op[0], str):
                tot[op[0]] += 1
    return tot


def run_cell(lands, seed):
    # BOTH guards, or the cell is a silent no-op (see module docstring).
    planner_day._WINNER_CACHE = lands
    planner_day.FALLBACK_BUY_LAND = lands
    planner_day.ANIMAL_MAX_EXTRA_LAND = lands

    from src.agent.policy import agent as live_agent

    env = make("kaggriculture", configuration={"seed": seed})
    t0 = time.perf_counter()
    env.run([live_agent, "pass"])
    elapsed = time.perf_counter() - t0

    us = float(env.state[0].reward or 0.0)
    statuses = [s.status for s in env.state]
    verbs = _count_verbs(env)

    obs = env.steps[-1][0].observation
    farm = (obs.get("farms") or [{}])[0]
    quadrants = list(farm.get("unlocked_quadrants", ["NW"]))

    return {
        "lands": lands,
        "seed": seed,
        "reward": us,
        "statuses": statuses,
        "quadrants": quadrants,
        "elapsed_s": round(elapsed, 1),
        "verbs": {v: verbs.get(v, 0) for v in VERBS_OF_INTEREST},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--lands", default="1,2,3")
    ap.add_argument("--output", default=None)
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    lands = [int(s) for s in args.lands.split(",") if s.strip()]

    rows = []
    for n in lands:
        for seed in seeds:
            row = run_cell(n, seed)
            rows.append(row)
            print(f"lands={n} seed={seed} reward={row['reward']:>9.0f} "
                  f"quads={len(row['quadrants'])} "
                  f"water={row['verbs']['WATER']:>4} "
                  f"plant={row['verbs']['PLANT']:>4} "
                  f"dig={row['verbs']['DIG']:>3} "
                  f"buyland={row['verbs']['BUY_LAND']} "
                  f"({row['elapsed_s']}s) {row['statuses']}",
                  flush=True)

    print()
    print(f"{'lands':>6}{'min':>10}{'mean':>10}{'max':>10}{'water':>8}{'quads':>7}")
    summary = []
    for n in lands:
        vals = [r["reward"] for r in rows if r["lands"] == n]
        water = statistics.fmean([r["verbs"]["WATER"] for r in rows if r["lands"] == n])
        quads = statistics.fmean([len(r["quadrants"]) for r in rows if r["lands"] == n])
        summary.append({"lands": n, "min": min(vals), "mean": statistics.fmean(vals),
                        "max": max(vals), "water": water, "quads": quads})
        print(f"{n:>6}{min(vals):>10.0f}{statistics.fmean(vals):>10.0f}"
              f"{max(vals):>10.0f}{water:>8.0f}{quads:>7.1f}")

    best_min = max(summary, key=lambda s: s["min"])
    best_mean = max(summary, key=lambda s: s["mean"])
    print()
    print(f"argmax(min)  = lands {best_min['lands']}  "
          f"(min {best_min['min']:.0f}, mean {best_min['mean']:.0f})")
    print(f"argmax(mean) = lands {best_mean['lands']}  "
          f"(min {best_mean['min']:.0f}, mean {best_mean['mean']:.0f})")
    if best_min["lands"] != best_mean["lands"]:
        print("DISAGREEMENT: mean and min pick different cells -> trust min, "
              "widen seeds before promoting.")
    print("NOTE: a winner here is a CANDIDATE only; promote via "
          "tools/winrate_gate.py --mode file (require STRICTLY_BETTER).")

    if args.output:
        with open(args.output, "w") as fh:
            json.dump({"rows": rows, "summary": summary,
                       "seeds": seeds, "lands": lands}, fh, indent=2)
        print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
