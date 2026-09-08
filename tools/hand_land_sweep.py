#!/usr/bin/env python3
"""Joint dose-response over (crew size, extra quadrants).

WHY THIS EXISTS (anti-overfitting note)
---------------------------------------
Top-replay seats show ~10-14 hands AND 3-4 quadrants by mid-game. Copying
either coordinate ALONE regressed the smoke baseline of 101457:

    hands 8 -> 14, land cap 1  ->  91968   (wages burn, board saturated)
    hands 8,      land cap 2   ->  72729   (tiles unwatered, weeds)

Both failures are consistent with hands and land being COMPLEMENTS: a quadrant
is 25 tiles that must be watered every day or the crop dies (kaggriculture.py:770),
and the hire ladder is convex (fib: a 14-crew costs 986/day vs 54 for eight).
Neither coordinate pays for itself at the other's old value. So the thing to
imitate is not a tile count or a head count -- it is the RATIO between them.

This tool measures the surface instead of asserting a point, so the promoted
cell is an argmax over measured rewards rather than a replay artefact.

Usage:
    ./.venv/bin/python tools/hand_land_sweep.py [--seeds 0,1,2] [--hands 6,8,10,12,14]
                                                [--land 1,2,3] [--out FILE]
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

from src.agent import planner_day, market_planner  # noqa: E402


def _force_land(n):
    """Pin the land target to `n` extra quadrants.

    ANIMAL_MAX_EXTRA_LAND is NOT the binding cap: `decide` takes
    min(_live_land_target(...), ANIMAL_MAX_EXTRA_LAND) and _live_land_target is
    itself ceilinged by `want = _land_winner_buy()`, the ledger search's answer
    (currently 1). Patching only the ANIMAL_* constant therefore changed nothing
    -- the first sweep returned byte-identical rewards for land 1/2/3 with
    quadrants==2 in every cell. Both gates have to move together.
    """
    planner_day._WINNER_CACHE = n
    planner_day._land_winner_buy = lambda allow_rescore=True: n
    planner_day.ANIMAL_MAX_EXTRA_LAND = n
    planner_day.FALLBACK_BUY_LAND = n


def run_cell(hands, land, seed):
    """One episode of the live agent vs `pass` at a patched (hands, land)."""
    # planner_day/market_planner bind these by VALUE at import, so patch the
    # module attributes rather than src.agent.constants.
    planner_day.HANDS_PER_DAY = hands
    market_planner.HANDS_PER_DAY = hands
    _force_land(land)

    # In-process agent: env.run([<file>, ...]) re-imports main.py in a fresh
    # namespace and would discard the patches above.
    from src.agent.policy import agent as live_agent

    env = make("kaggriculture", configuration={"seed": seed})
    t0 = time.perf_counter()
    env.run([live_agent, "pass"])
    elapsed = time.perf_counter() - t0

    us = float(env.state[0].reward or 0.0)
    them = float(env.state[1].reward or 0.0)
    status = [s.status for s in env.state]

    # Diagnostics that tell us WHY a cell won or lost.
    farm = env.steps[-1][0].observation["farms"][0]
    tiles = farm.get("tiles", [])
    weeds = sum(
        1 for row in tiles for t in row
        if isinstance(t, dict) and t.get("kind") == "WEED"
    )
    planted = sum(
        1 for row in tiles for t in row
        if isinstance(t, dict) and t.get("kind") == "PLANT"
    )
    quads = len(farm.get("unlocked_quadrants", ["NW"]))
    return {
        "hands": hands, "land": land, "seed": seed,
        "reward": us, "opp": them, "status": status,
        "final_weeds": weeds, "final_planted": planted, "quadrants": quads,
        "secs": round(elapsed, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--hands", default="6,8,10,12,14")
    ap.add_argument("--land", default="1,2")
    ap.add_argument("--out", default=os.path.join(ROOT, "replay_catalog", "references", "hand-land-sweep.json"))
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    hands_grid = [int(s) for s in args.hands.split(",") if s.strip()]
    land_grid = [int(s) for s in args.land.split(",") if s.strip()]

    rows = []
    total = len(seeds) * len(hands_grid) * len(land_grid)
    n = 0
    print(f"cells: {len(hands_grid)}x{len(land_grid)} over {len(seeds)} seeds = {total} episodes")
    print(f"{'hands':>5} {'land':>4} {'seed':>4} {'reward':>10} {'weeds':>6} {'plant':>6} {'quad':>4} {'s':>5}")
    for hands in hands_grid:
        for land in land_grid:
            for seed in seeds:
                r = run_cell(hands, land, seed)
                rows.append(r)
                n += 1
                print(f"{r['hands']:>5} {r['land']:>4} {r['seed']:>4} {r['reward']:>10.0f} "
                      f"{r['final_weeds']:>6} {r['final_planted']:>6} {r['quadrants']:>4} {r['secs']:>5.1f}"
                      + ("" if r["status"] == ["DONE", "DONE"] else f"  !! {r['status']}"))

    # Aggregate: a cell is only interesting if it wins on the MINIMUM seed too
    # (a mean-only winner is a seed-luck artefact, which is the overfitting mode
    # this whole exercise is trying to avoid).
    print("\n=== aggregate (sorted by min reward) ===")
    print(f"{'hands':>5} {'land':>4} {'min':>10} {'mean':>10} {'max':>10} {'weeds':>6}")
    agg = []
    for hands in hands_grid:
        for land in land_grid:
            vals = [r["reward"] for r in rows if r["hands"] == hands and r["land"] == land]
            wd = [r["final_weeds"] for r in rows if r["hands"] == hands and r["land"] == land]
            if not vals:
                continue
            agg.append({
                "hands": hands, "land": land,
                "min": min(vals), "mean": statistics.mean(vals), "max": max(vals),
                "mean_weeds": statistics.mean(wd) if wd else 0,
            })
    for a in sorted(agg, key=lambda d: -d["min"]):
        print(f"{a['hands']:>5} {a['land']:>4} {a['min']:>10.0f} {a['mean']:>10.0f} "
              f"{a['max']:>10.0f} {a['mean_weeds']:>6.1f}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"rows": rows, "aggregate": agg, "seeds": seeds}, fh, indent=2)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
