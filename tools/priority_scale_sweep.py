#!/usr/bin/env python3
"""Dose-response over routing.PRIORITY_SCALE -- how much walking is a rank worth?

WHY THIS EXISTS
---------------
tools/labour_audit.py localised our biggest behavioural gap to a mechanism rather
than a label. Seed 0 against the top-20 cached seats:

    metric            ours     top
    work             1995.0  2928.8      <-- a third less work done
    move             2995.0  3047.6      <-- from the SAME walking budget
    idle             1122.0   760.1
    mean hands          8.0     8.9      <-- capacity is NOT the gap
    travel tax         1.50    1.04      <-- moves spent per work action

We walk as much as the top players and get a third less done with it. That also
explains why tools/land_cap_sweep.py refuted buying the second quadrant every top
seat owns (it cost us 7-25%): at 1.04 moves per action a bigger board is
affordable, at 1.50 it is not. Their extra land is a CONSEQUENCE of cheap
movement, not the cause of their score.

THE MECHANISM UNDER TEST
------------------------
routing.task_cost is

    rank * PRIORITY_SCALE + manhattan(unit, target)

with PRIORITY_SCALE = 1000, ranks in 0..4 (assigned in _routing_tasks), and a
maximum Manhattan distance of 18 on a 10x10 board. So rank is LEXICOGRAPHIC:
distance is only ever a tie-break WITHIN a rank. A rank-1 harvest 18 tiles away
(cost 1018) always beats a rank-2 thirsty tile one step away (cost 2001). Every
turn, units are pulled across the farm toward the globally best task instead of
the locally cheapest one, and they pay a full unit-turn per tile to get there.

PRIORITY_SCALE is exactly the exchange rate between "one rank of urgency" and
"one tile of walking", so sweeping it is a direct causal test of that mechanism.
At 1000 the router is pure priority; at 0 it is pure locality; the interesting
region is 2..12, where a rank is worth a few tiles.

WHY THIS IS NOT JUST "TURN THE PRIORITY DOWN"
---------------------------------------------
Low values are genuinely dangerous, and the repo has already been burned once.
scheduler_turn documents an earlier version that chased the nearest free tile:

    "The crew then planted 2767 times, watered 665 and harvested 121: every crop
     died of thirst, turned to WEED, got dug up and replanted."

That is the failure mode a small PRIORITY_SCALE re-opens -- rank 3 ("free",
expansion) and rank 4 ("weed") becoming competitive with rank 2 (watering) and
rank 0 (a dying tile). So this sweep prints WATER and PLANT alongside reward: a
cell that lifts reward while collapsing WATER or exploding PLANT is the old bug
wearing a new number, and must be rejected regardless of its reward.

Note the lever is PARTIAL by construction. `assign()` supplies each unit a
preferred task, but _unit_action falls back to _nearest_task when that target is
already claimed or fails the cap test, and _nearest_task is a STRICT bucket order
(dying > mature > thirsty > fertilize > free > weed) that no scalar here touches.
A null result therefore refutes "priority-over-distance in the assignment kernel"
and not "travel tax is the problem" -- the bucket order would be the next
suspect.

DECISION RULE (anti-overfitting)
--------------------------------
Report min-over-seeds as well as mean and take the argmax on the MIN, the same
rule land_cap_sweep and fertilizer_ablation use: a cell that wins on the mean
while losing a seed is seed luck. A winner is a CANDIDATE only -- promotion needs
tools/winrate_gate.py --mode file to return STRICTLY_BETTER.

Usage:
    ./.venv/bin/python tools/priority_scale_sweep.py
    ./.venv/bin/python tools/priority_scale_sweep.py --seeds 0,1,2 --scales 1000,12,6,2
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

from src.agent import routing  # noqa: E402

MOVES = {"NORTH", "SOUTH", "EAST", "WEST"}
MARKET_OPS = {"BUY_SEED", "BUY_ANIMAL", "BUY_PRODUCT", "BUY_LAND", "SELL", "HIRE"}
VERBS_OF_INTEREST = ("WATER", "PLANT", "HARVEST", "FERTILIZE", "DIG", "SELL")


def _tally(env):
    """Verb counts plus the move/work/idle split used by tools/labour_audit.py."""
    verbs = Counter()
    split = Counter()
    for step in env.steps:
        action = step[0].action
        if not isinstance(action, dict):
            continue
        units = []
        farmer = action.get("farmer")
        if isinstance(farmer, list) and farmer:
            units.append(farmer)
        for sub in (action.get("hands") or []):
            if isinstance(sub, list) and sub:
                units.append(sub)
        for op in units:
            verb = op[0] if isinstance(op[0], str) else None
            if verb is None:
                continue
            verbs[verb] += 1
            if verb == "PASS":
                split["idle"] += 1
            elif verb in MOVES:
                split["move"] += 1
            else:
                split["work"] += 1
        for sub in (action.get("market") or []):
            if isinstance(sub, list) and sub and isinstance(sub[0], str):
                verbs[sub[0]] += 1
    return verbs, split


def run_cell(scale, seed):
    routing.PRIORITY_SCALE = scale

    from src.agent.policy import agent as live_agent

    env = make("kaggriculture", configuration={"seed": seed})
    t0 = time.perf_counter()
    env.run([live_agent, "pass"])
    elapsed = time.perf_counter() - t0

    verbs, split = _tally(env)
    work = split.get("work", 0)
    return {
        "scale": scale,
        "seed": seed,
        "reward": float(env.state[0].reward or 0.0),
        "statuses": [s.status for s in env.state],
        "work": work,
        "move": split.get("move", 0),
        "idle": split.get("idle", 0),
        "travel_tax": (split.get("move", 0) / work) if work else 0.0,
        "elapsed_s": round(elapsed, 1),
        "verbs": {v: verbs.get(v, 0) for v in VERBS_OF_INTEREST},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--scales", default="1000,24,12,8,6,4,2,0")
    ap.add_argument("--output", default=None)
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    scales = [int(s) for s in args.scales.split(",") if s.strip()]

    rows = []
    for scale in scales:
        for seed in seeds:
            row = run_cell(scale, seed)
            rows.append(row)
            print(f"scale={scale:>4} seed={seed} reward={row['reward']:>9.0f} "
                  f"water={row['verbs']['WATER']:>4} "
                  f"plant={row['verbs']['PLANT']:>4} "
                  f"harv={row['verbs']['HARVEST']:>4} "
                  f"tax={row['travel_tax']:.2f} "
                  f"work={row['work']:>5} idle={row['idle']:>5} "
                  f"({row['elapsed_s']}s) {row['statuses']}", flush=True)

    print()
    print(f"{'scale':>6}{'min':>10}{'mean':>10}{'max':>10}"
          f"{'water':>8}{'plant':>8}{'tax':>7}{'work':>8}")
    summary = []
    for scale in scales:
        cells = [r for r in rows if r["scale"] == scale]
        vals = [r["reward"] for r in cells]
        row = {
            "scale": scale,
            "min": min(vals),
            "mean": statistics.fmean(vals),
            "max": max(vals),
            "water": statistics.fmean([r["verbs"]["WATER"] for r in cells]),
            "plant": statistics.fmean([r["verbs"]["PLANT"] for r in cells]),
            "tax": statistics.fmean([r["travel_tax"] for r in cells]),
            "work": statistics.fmean([r["work"] for r in cells]),
        }
        summary.append(row)
        print(f"{scale:>6}{row['min']:>10.0f}{row['mean']:>10.0f}{row['max']:>10.0f}"
              f"{row['water']:>8.0f}{row['plant']:>8.0f}{row['tax']:>7.2f}"
              f"{row['work']:>8.0f}")

    base = next((s for s in summary if s["scale"] == 1000), summary[0])
    best_min = max(summary, key=lambda s: s["min"])
    best_mean = max(summary, key=lambda s: s["mean"])
    print()
    print(f"control scale 1000: min {base['min']:.0f} mean {base['mean']:.0f} "
          f"tax {base['tax']:.2f}")
    print(f"argmax(min)  = scale {best_min['scale']} "
          f"(min {best_min['min']:.0f}, mean {best_min['mean']:.0f}, "
          f"tax {best_min['tax']:.2f})")
    print(f"argmax(mean) = scale {best_mean['scale']} "
          f"(min {best_mean['min']:.0f}, mean {best_mean['mean']:.0f}, "
          f"tax {best_mean['tax']:.2f})")
    if best_min["scale"] != best_mean["scale"]:
        print("DISAGREEMENT: mean and min pick different cells -> trust min, "
              "widen seeds before promoting.")
    if best_min["scale"] != base["scale"]:
        dw = best_min["water"] / base["water"] if base["water"] else 0
        dp = best_min["plant"] / base["plant"] if base["plant"] else 0
        print(f"sanity vs control: WATER x{dw:.2f}  PLANT x{dp:.2f}  "
              f"(a WATER collapse or PLANT explosion is the 2767-plant bug "
              f"returning -- reject on that alone)")
    print("NOTE: candidate only; promote via tools/winrate_gate.py --mode file "
          "(require STRICTLY_BETTER).")

    if args.output:
        with open(args.output, "w") as fh:
            json.dump({"rows": rows, "summary": summary,
                       "seeds": seeds, "scales": scales}, fh, indent=2)
        print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
