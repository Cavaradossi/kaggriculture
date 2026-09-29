"""Probe: at which step does `unlocked_quadrants` grow, and what action was taken that step?

Why: the capital table reads 2.9 quadrants at the day-9 boundary in the top pool, while the money ledger
sees exactly one BUY_LAND per seat in days 1-8. Those two cannot both be right about when land is bought.
"""
import json
import pathlib
import sys

paths = [line.strip() for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
if len(sys.argv) > 3:
    paths = paths[:int(sys.argv[2])]
verbose = len(paths) <= 10
histogram = {}
for path in paths:
    episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    steps = episode["steps"]

    def quadrants(index, seat):
        farm = ((steps[index][seat].get("observation") or {}).get("farms") or [{}, {}])[seat]
        return len(farm.get("unlocked_quadrants") or [])

    previous = [quadrants(0, seat) for seat in (0, 1)]
    events = []
    for index in range(len(steps)):
        for seat in (0, 1):
            now = quadrants(index, seat)
            if now != previous[seat]:
                action = steps[index][seat].get("action")
                market = action.get("market") if isinstance(action, dict) else None
                day = (steps[index][seat].get("observation") or {}).get("day")
                events.append((index, day, seat, previous[seat], now, market))
                histogram.setdefault("%d->%d" % (previous[seat], now), []).append((day or 0) + 1)
                previous[seat] = now
    print(pathlib.Path(path).name, "opening quadrants", previous, "events", len(events))
    if verbose:
        for index, day, seat, before, after, market in events:
            print("   step %3d day %s seat %d %d->%d   action=%s"
                  % (index, day, seat, before, after, json.dumps(market, ensure_ascii=False)[:150]))

print("games read", len(paths))
for key in sorted(histogram):
    days = histogram[key]
    counts = {}
    for day in days:
        counts[day] = counts.get(day, 0) + 1
    print("  quadrant %s : %d seats, first-unlocked on 1-based season day %s"
          % (key, len(days), dict(sorted(counts.items()))))
