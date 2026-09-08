#!/usr/bin/env python3
"""Dose-response over (STRAWBERRY cap, MELON cap) now that fertilizer is wired.

WHY THIS EXISTS
---------------
tools/fertilizer_flow.py diagnosed the fertilizer programme as ACREAGE-bound,
not supply-bound: the pair rate is already 87.5% and we collect ~285 FERTILIZER
units while using only ~24, but the farm owns just 12 STRAWBERRY tiles and does
not plant the first one until day 10, so the first settle day is day 19 and the
season yields only 48 settle days total.

The 12-tile cap (planner_day.ONE_LAND_STRAWBERRY_CAP) was tuned BEFORE the pair
existed, when a strawberry tile produced 1 unit per settle. It now produces 2.
A cap chosen under the old marginal value is not the argmax under the new one,
so this re-measures rather than assuming the old number still holds.

MELON is swept jointly because it is FIRST in the one-land plant priority
(planner_day:235) and therefore the thing actually crowding strawberry out of
the early board: caps already oversubscribe the 50 tiles of a 2-quadrant farm
(25W+15M+8C+8T+12S = 68), so priority, not the cap, decides what gets planted.

Known failure mode this must respect: a strawberry-VOLUME build previously
scored 212 by dumping into the price floor. STRAWBERRY has strong town demand (4
of 8 shop types list it) but the market only recovers through slow town
consumption, so more tiles is not automatically more money. Hence a measured
surface with a min-over-seeds rule, not a theory.

Usage:
    ./.venv/bin/python tools/strawberry_acreage_sweep.py [--seeds 0,1,2]
                       [--straw 12,18,24] [--melon 15,8,0]
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from src.agent import planner_day  # noqa: E402


def run_cell(straw, melon, seed):
    # planner_day reads these module globals inside decide(), so patching the
    # module attribute is enough -- but it MUST be the module attribute, not
    # src.agent.constants, because the caps are assembled from these locals.
    planner_day.ONE_LAND_STRAWBERRY_CAP = straw
    planner_day.ONE_LAND_MELON_CAP = melon

    from src.agent.policy import agent as live_agent

    env = make("kaggriculture", configuration={"seed": seed})
    t0 = time.perf_counter()
    env.run([live_agent, "pass"])
    elapsed = time.perf_counter() - t0

    us = float(env.state[0].reward or 0.0)
    status = [s.status for s in env.state]

    fert = 0
    for step in env.steps:
        action = step[0].action
        if not isinstance(action, dict):
            continue
        for key in ("farmer", "hands"):
            val = action.get(key)
            if not val:
                continue
            for act in ([val] if key == "farmer" else val):
                if act and (act[0] if isinstance(act, (list, tuple)) else act) == "FERTILIZE":
                    fert += 1

    obs = env.steps[-1][0].observation
    farm = obs["farms"][0]
    tiles = farm.get("tiles", [])
    weeds = sum(1 for row in tiles for t in row
                if isinstance(t, dict) and t.get("kind") == "WEED")
    # Price ratio of strawberry at the end: the glut canary. A cell that scores
    # well while cratering this is living on inventory it cannot sell again.
    mkt = (obs.get("market", {}) or {}).get("inventory", {}) or {}
    return {
        "straw_cap": straw, "melon_cap": melon, "seed": seed,
        "reward": us, "status": status, "fertilize_actions": fert,
        "final_weeds": weeds, "mkt_strawberry": int(mkt.get("STRAWBERRY", 0)),
        "secs": round(elapsed, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--straw", default="12,18,24")
    ap.add_argument("--melon", default="15,8,0")
    ap.add_argument("--out", default=os.path.join(
        ROOT, "replay_catalog", "references", "strawberry-acreage-sweep.json"))
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    straw_grid = [int(s) for s in args.straw.split(",") if s.strip()]
    melon_grid = [int(s) for s in args.melon.split(",") if s.strip()]

    rows = []
    print(f"cells {len(straw_grid)}x{len(melon_grid)} over {len(seeds)} seeds "
          f"= {len(straw_grid) * len(melon_grid) * len(seeds)} episodes")
    print(f"{'straw':>6} {'melon':>6} {'seed':>4} {'reward':>10} {'FERT':>5} "
          f"{'weeds':>6} {'mktS':>6} {'s':>5}")
    for straw in straw_grid:
        for melon in melon_grid:
            for seed in seeds:
                r = run_cell(straw, melon, seed)
                rows.append(r)
                print(f"{r['straw_cap']:>6} {r['melon_cap']:>6} {r['seed']:>4} "
                      f"{r['reward']:>10.0f} {r['fertilize_actions']:>5} "
                      f"{r['final_weeds']:>6} {r['mkt_strawberry']:>6} "
                      f"{r['secs']:>5.1f}"
                      + ("" if r["status"] == ["DONE", "DONE"] else f"  !! {r['status']}"))

    # A cell only counts if it wins on the WORST seed too: a mean-only winner is
    # the seed-luck artefact this whole methodology exists to reject.
    print(f"\n{'straw':>6} {'melon':>6} {'min':>10} {'mean':>10}")
    agg = []
    for straw in straw_grid:
        for melon in melon_grid:
            vals = [r["reward"] for r in rows
                    if r["straw_cap"] == straw and r["melon_cap"] == melon]
            agg.append((straw, melon, min(vals), statistics.mean(vals)))
    for straw, melon, mn, mean in agg:
        print(f"{straw:>6} {melon:>6} {mn:>10.0f} {mean:>10.0f}")

    best_min = max(agg, key=lambda a: a[2])
    best_mean = max(agg, key=lambda a: a[3])
    print(f"\nargmax min-over-seeds : straw={best_min[0]} melon={best_min[1]} "
          f"min={best_min[2]:.0f} mean={best_min[3]:.0f}")
    print(f"argmax mean           : straw={best_mean[0]} melon={best_mean[1]} "
          f"min={best_mean[2]:.0f} mean={best_mean[3]:.0f}")
    if (best_min[0], best_min[1]) != (best_mean[0], best_mean[1]):
        print("  NOTE: min and mean disagree -> prefer the min cell "
              "(robustness over seed luck).")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"rows": rows,
                   "agg": [{"straw": a[0], "melon": a[1], "min": a[2],
                            "mean": a[3]} for a in agg]}, fh, indent=2)
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
