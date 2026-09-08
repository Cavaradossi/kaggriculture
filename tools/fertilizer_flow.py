#!/usr/bin/env python3
"""Where does the fertilizer programme leak? Supply vs acreage diagnosis.

The paired ablation (tools/fertilizer_ablation.py) says the strawberry pair is
worth ~+9651 mean, but the same run reports only 24 FERTILIZE actions against
the 43-72 seen in top-seat replays. That gap has exactly two possible causes and
they call for opposite fixes:

  SUPPLY-bound   settle days arrive with no FERTILIZER in reach (animals make
                 ~1/structure/day and the shed is shared with the feed loop)
                 -> fix by buying FERTILIZER (engine:585 permits BUY_PRODUCT)

  ACREAGE-bound  we simply own very few STRAWBERRY tiles, so there are few
                 settle days to pair in the first place
                 -> fix by shifting plant_caps, which has its own price-floor
                    risk since dumping strawberry craters its quote

This walks one episode and reports, per day: strawberry tiles alive, settle days
that occurred, how many were actually covered by a live fertilizer window, and
the fertilizer on hand. A missed settle day is a permanently lost 120.

Usage:
    ./.venv/bin/python tools/fertilizer_flow.py [--seed 0]
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from src.agent.constants import FERTILIZE_CROPS, is_production_day  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    from src.agent.policy import agent as live_agent

    env = make("kaggriculture", configuration={"seed": args.seed})
    env.run([live_agent, "pass"])

    turns_per_day = 24
    # Sample the LAST observation of each day: the settle happens that night, so
    # this is the state the engine is about to score.
    print(f"{'day':>4} {'straw':>6} {'settle':>7} {'covered':>8} {'missed':>7} "
          f"{'shed_F':>7} {'pack_F':>7} {'mkt_F':>7}")
    total_settle = total_covered = 0
    for step in env.steps:
        obs = step[0].observation
        day = int(obs.get("day", 0))
        hour = int(obs.get("hour", obs.get("turn", 0) % turns_per_day))
        if hour != 22:
            continue
        farm = obs["farms"][0]
        priv = obs.get("private", {}) or {}
        shed = priv.get("shed", {}) or {}
        packs = priv.get("farmer_inventories") or priv.get("inventories") or []

        straw = settle = covered = 0
        for row in farm.get("tiles", []):
            for tile in row:
                if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                    continue
                if tile.get("crop") not in FERTILIZE_CROPS:
                    continue
                straw += 1
                if is_production_day(tile, day):
                    settle += 1
                    if (int(tile.get("fertilized_until_day", -1)) >= day
                            and tile.get("watered_today")):
                        covered += 1
        total_settle += settle
        total_covered += covered
        pack_f = sum(int((p or {}).get("FERTILIZER", 0)) for p in packs)
        mkt = (obs.get("market", {}) or {}).get("inventory", {}) or {}
        print(f"{day:>4} {straw:>6} {settle:>7} {covered:>8} {settle - covered:>7} "
              f"{int(shed.get('FERTILIZER', 0)):>7} {pack_f:>7} "
              f"{int(mkt.get('FERTILIZER', 0)):>7}")

    missed = total_settle - total_covered
    print(f"\nsettle days: {total_settle}   paired: {total_covered}   "
          f"MISSED: {missed}")
    if total_settle:
        print(f"pair rate  : {total_covered / total_settle * 100:.1f}%")
    print(f"lost value : ~{missed * 120} (STRAWBERRY base 120 per missed unit)")
    print("\nDIAGNOSIS: "
          + ("ACREAGE-bound (pair rate high, few settle days)"
             if total_settle and total_covered / total_settle > 0.8
             else "SUPPLY/ROUTING-bound (settle days arriving unpaired)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
