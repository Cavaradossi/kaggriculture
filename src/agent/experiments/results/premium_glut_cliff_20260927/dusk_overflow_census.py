"""How many units does each seat destroy at the end of every day?

At a day boundary the engine drops every worker's carried goods into the shed and deletes what
will not fit, because the shed is one hundred slots shared by produce, animals and wheat. A season
that keeps its shed full of a slow-moving item therefore deletes its own production, and the deleted
units never appear in the coin ledger at all - they are not sold cheaply, they are gone. This reads
the recorded board at each day's last phase and reports, per seat, how many units were carried with
too little room left.

Usage: python dusk_overflow_census.py EPISODE.json [...]
"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from tools.replay_io import load_episode  # noqa: E402

TURNS_PER_DAY = 24
SHED_CAPACITY = 100


def season_overflow(replay_dict):
    steps = replay_dict["steps"]
    names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    out = []
    for seat in (0, 1):
        lost_total = 0
        per_item = {}
        days_full = 0
        peak_shed = 0
        for row in range(1, len(steps)):
            if row % TURNS_PER_DAY != 0:
                continue
            private = (steps[row][seat].get("observation") or {}).get("private") or {}
            shed = private.get("shed") or {}
            used = int(sum(shed.values()))
            peak_shed = max(peak_shed, used)
            room = max(0, SHED_CAPACITY - used)
            carried = {}
            for bag in [b for b in (private.get("inventories") or []) if isinstance(b, dict)]:
                for item, count in bag.items():
                    carried[item] = carried.get(item, 0) + int(count or 0)
            if sum(carried.values()) > room:
                days_full += 1
            # Deposits fill in dictionary order; attributing the shortfall per item is only exact
            # for a single carried item, so report the total shortfall and the carried mix.
            lost_total += max(0, sum(carried.values()) - room)
            for item, count in carried.items():
                per_item.setdefault(item, []).append(count)
        out.append({"seat": seat, "team": names[seat], "episode": None,
                    "units_carried_beyond_room": lost_total, "days_of_28_with_a_full_shed": days_full,
                    "peak_shed_used": peak_shed, "carried_median_per_boundary": {
                        item: statistics.median(counts) for item, counts in sorted(per_item.items())},
                    "reward": float(replay_dict["rewards"][seat])})
    return out


def main(paths):
    rows = []
    for argument in paths:
        path = pathlib.Path(argument)
        replay_dict = load_episode(path)
        for record in season_overflow(replay_dict):
            record["episode"] = path.name
            record["seed"] = (replay_dict.get("info") or {}).get("seed")
            rows.append(record)
    print(json.dumps(rows))


if __name__ == "__main__":
    main(sys.argv[1:])
