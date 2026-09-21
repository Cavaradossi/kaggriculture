"""Correct the S0 utilisation figure of CARD-LOCKED-QUADRANT-ASK-20260921, which was wrong.

S0 counted a tile as worked when it held anything but None and "LOCKED". The engine writes weeds onto
empty unlocked tiles at the end of every day as {"kind": "WEED"}, which is also a dict, so that count
was "no tile is empty", not "every tile produces". This counts tiles by what is actually on them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

TURNS_PER_DAY = 24


def kinds(entry, opponent, seed, at_steps):
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720:
        raise RuntimeError("seed %d stopped after %d steps" % (seed, len(steps)))
    out = {}
    for step in at_steps:
        tiles = steps[step][0]["observation"]["farms"][0]["tiles"]
        tally = Counter()
        for row in tiles:
            for tile in row:
                if tile is None:
                    tally["empty"] += 1
                elif tile == "LOCKED":
                    tally["locked"] += 1
                elif tile.get("kind") == "PLANT":
                    tally["plant:" + str(tile.get("crop"))] += 1
                else:
                    tally[str(tile.get("kind")).lower()] += 1
        out["day_%d" % (step // TURNS_PER_DAY)] = dict(tally)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    at = [day * TURNS_PER_DAY for day in (5, 12, 20, 29)]
    episodes = {str(seed): kinds(args.entry, args.opponent, seed, at) for seed in args.seeds}
    for seed, days in episodes.items():
        for day, tally in days.items():
            crops = sum(count for key, count in tally.items() if key.startswith("plant:"))
            print("seed %s %s: %3d crops %3d weeds %3d empty %3d locked buildings %d"
                  % (seed, day, crops, tally.get("weed", 0), tally.get("empty", 0),
                     tally.get("locked", 0), tally.get("coop", 0) + tally.get("pasture", 0)))
    report = {"kind": "locked_quadrant_tile_kinds",
              "card_id": "CARD-LOCKED-QUADRANT-ASK-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/tile_kind_census.py --opponent %s --seeds %s"
                        % (args.opponent, " ".join(str(s) for s in args.seeds)),
              "correction": "S0's tiles_worked_per_quadrant counted WEED tiles as worked, so its "
                            "'25 of 25 worked' sentence is withdrawn; this counts kinds explicitly",
              "episodes": episodes}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
