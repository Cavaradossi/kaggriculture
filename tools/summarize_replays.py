#!/usr/bin/env python3
"""Aggregate one-line-per-replay summary for Kaggriculture submission review.

For every replay it reports, for OUR seat:
  win?, our_reward, opp_reward, lead_cross_day (first day cash-lead < 0),
  crops ever grown, peak animal count, fertilizer-loop used?, sell count.
Read-only over the replay files.

Usage:
  .venv/bin/python tools/summarize_replays.py <replay_dir_or_file> [--ours NAME]
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import (  # noqa: E402
    ReplayError, discover_episode_files, load_episode, team_seat,
)

CROP_NAMES = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
              "PUMPKIN", "CORN", "SUGAR"]
FERT_OPS = ("COLLECT_FERTILIZER", "FERTILIZE", "DIG")


def collect_ops(action):
    ops = []
    if not isinstance(action, dict):
        return ops
    for grp in ("farmer", "hands", "market"):
        val = action.get(grp)
        if val is None:
            continue
        if isinstance(val, str):
            ops.append(val)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    ops.append(item)
                elif isinstance(item, list):
                    ops.extend(x for x in item if isinstance(x, str))
    return ops


def detect_our_seat(replay, force_name=None):
    if force_name:
        return team_seat(replay, force_name)
    steps = replay.get("steps", ())
    for seat in (0, 1):
        for step in steps[1:60]:
            if not isinstance(step, list) or len(step) <= seat:
                continue
            ss = step[seat]
            if not isinstance(ss, dict):
                continue
            for op in collect_ops(ss.get("action", {})):
                if op.startswith("BUY_ANIMAL") and "COW" in op:
                    return seat
    return None


def farm_money(obs, seat):
    return (obs.get("farms", [{}])[seat] or {}).get("money")


def seat_stats(replay, seat):
    steps = replay.get("steps", ())
    crops = set()
    animal_by_day = {}
    plant_by_day = {}
    fert = False
    sell = 0
    lead_by_day = {}
    for s in range(1, len(steps)):
        row = steps[s]
        if not isinstance(row, list) or len(row) <= seat:
            continue
        ss = row[seat]
        if not isinstance(ss, dict):
            continue
        obs = ss.get("observation")
        action = ss.get("action")
        if isinstance(obs, dict):
            day = obs.get("day", s // 24)
            farm = (obs.get("farms", [{}])[seat] or {})
            animals = 0
            plants = 0
            for row_t in farm.get("tiles", []):
                for t in row_t:
                    if isinstance(t, dict):
                        if t.get("kind") == "PLANT" and t.get("crop") in CROP_NAMES:
                            crops.add(t["crop"])
                            plants += 1
                        elif t.get("kind") in ("ANIMAL", "PASTURE"):
                            animals += 1
            animal_by_day[day] = max(animal_by_day.get(day, 0), animals)
            plant_by_day[day] = max(plant_by_day.get(day, 0), plants)
            lead_by_day[day] = farm.get("money")
        for op in collect_ops(action or {}):
            if op.split(" ")[0] in FERT_OPS:
                fert = True
            if op.split(" ")[0] == "SELL":
                sell += 1
    return {"crops": crops,
            "animal_peak": max(animal_by_day.values()) if animal_by_day else 0,
            "plant_peak_2h": max((plant_by_day.get(d, 0) for d in range(15, 30)),
                                 default=0),
            "fert": fert, "sell": sell, "lead_by_day": lead_by_day}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="replay file or directory")
    ap.add_argument("--ours", required=True, help="exact team name; no silent seat fallback")
    args = ap.parse_args()
    paths = discover_episode_files(args.path)

    print(f"{'ep':>9} {'seed':>10} {'our':>7} {'opp':>7} {'W/L':>3} "
          f"{'cross':>5} {'anml':>4} {'pl2h':>4} {'sell':>4}  crops")
    tot = won = 0
    for p in paths:
        replay = load_episode(p)
        names = replay.get("info", {}).get("TeamNames", ["?", "?"])
        rewards = replay.get("rewards", [0, 0])
        try:
            our = detect_our_seat(replay, args.ours)
        except ReplayError as exc:
            raise SystemExit(f"{p}: {exc}") from exc
        opp = 1 - our
        st = seat_stats(replay, our)
        opp_st = seat_stats(replay, opp)
        win = rewards[our] > rewards[opp]
        tot += 1
        won += 1 if win else 0
        # lead cross day
        cross = "never"
        for d in sorted(st["lead_by_day"]):
            opp_money = opp_st["lead_by_day"].get(d)
            if opp_money is not None and st["lead_by_day"][d] < opp_money:
                cross = d
                break
        print(f"{replay['info'].get('EpisodeId','?'):>9} "
              f"{replay['info'].get('seed','?'):>10} "
              f"{rewards[our]:>7.0f} {rewards[opp]:>7.0f} "
              f"{'W' if win else 'L':>3} {str(cross):>5} "
              f"{st['animal_peak']:>4} {st['plant_peak_2h']:>4} {st['sell']:>4}  "
              f"{','.join(sorted(st['crops']))}")
    print(f"\nwin rate: {won}/{tot} = {won/tot:.0%}" if tot else "no replays")


if __name__ == "__main__":
    main()
