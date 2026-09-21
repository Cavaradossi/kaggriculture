"""Pre-check for a possible card: does the shipped plan keep the animals it paid for?

The pinned engine ends an animal's life in a plain way (`kaggriculture.py:805-836`): at the day roll,
a tile whose animal was not fed that day increments `consecutive_unfed`, and at two in a row the animal
escapes - the structure stays, the animal is gone, and its purchase price of 300 to 500 is spent for
nothing. Output accrues only on fed days, and the care bonus is only consumed on a fed production day.

So there is a lever here that the last two cards did not touch: those closed price effects on goods
that were already produced, while a herd that escapes produces less in the first place. This reads the
shipped parent's own seasons and reports, per day, how many animals of each species are alive, how
many empty structures are left behind, and how many FEED and CARE verbs the plan actually issued - so a
candidate can be sized against a counted gap instead of a story.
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
SPECIES = ("GOOSE", "COW", "SHEEP")


def herd_at(step_state):
    tiles = step_state["observation"]["farms"][0]["tiles"]
    alive = Counter()
    empty_structures = Counter()
    for row in tiles:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            if "animal" in tile:
                alive[tile["animal"]] += 1
            elif tile.get("kind") in ("COOP", "PASTURE"):
                empty_structures[tile.get("kind")] += 1
    return alive, empty_structures


def verbs_at(action):
    fed = cared = 0
    units = [(action or {}).get("farmer"), *(action or {}).get("hands", [])]
    for verb in units:
        if not verb:
            continue
        head = verb[0] if isinstance(verb, list) else verb
        if head == "FEED":
            fed += 1
        elif head == "CARE":
            cared += 1
    return fed, cared


def alive_map(step_state):
    """Which tiles hold a living animal right now, and what it is."""
    tiles = step_state["observation"]["farms"][0]["tiles"]
    return {"%d,%d" % (x, y): tile["animal"]
            for y, row in enumerate(tiles) for x, tile in enumerate(row)
            if isinstance(tile, dict) and "animal" in tile}


def census(entry, opponent, seed):
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720:
        raise RuntimeError("seed %d stopped after %d steps" % (seed, len(steps)))
    days = {}
    previous = {}
    escapes = Counter()
    placements = 0
    cover = Counter()
    needed = Counter()
    for step in range(1, len(steps)):
        day = step // TURNS_PER_DAY
        now = alive_map(steps[step][0])
        for place, species in previous.items():
            if place not in now:
                escapes[species] += 1
        for place, species in now.items():
            if place not in previous:
                placements += 1
            needed[species] += 1
        fed_here, _cared = verbs_at(steps[step][0].get("action"))
        alive, empty = herd_at(steps[step][0])
        if fed_here:
            for species in previous.values():
                cover[species] += 1
        bucket = days.setdefault(day, {"alive": dict(now), "feed_verbs": 0, "care_verbs": 0,
                                       "empty_structures": {}, "animals": dict(now)})
        fed, cared = verbs_at(steps[step][0].get("action"))
        bucket["feed_verbs"] += fed
        bucket["care_verbs"] += cared
        bucket["empty_structures"] = dict(empty)
        previous = now
    first = days.get(0, {"animals": {}})["animals"]
    last_day = max(days)
    peaks = {species: max((len([1 for place, value in day["animals"].items() if value == species])
                           for day in days.values()), default=0) for species in SPECIES}
    return {"seed": seed,
            "animals_first_seen": dict(Counter(first.values())),
            "peak_alive_per_species": peaks,
            "animals_alive_on_the_last_day": dict(Counter(days[last_day]["animals"].values())),
            "empty_structures_on_the_last_day": days[last_day]["empty_structures"],
            "escape_events_by_species": dict(escapes),
            "total_escapes": sum(escapes.values()),
            "placement_events": placements,
            "animal_steps_by_species": dict(needed),
            "fed_steps_by_species": dict(cover),
            "feeding_share": {species: round(cover[species] / max(1, needed[species]), 3)
                              for species in SPECIES},
            "feed_verbs_whole_season": sum(day["feed_verbs"] for day in days.values()),
            "care_verbs_whole_season": sum(day["care_verbs"] for day in days.values()),
            "days": {str(day): {key: value for key, value in bucket.items() if key != "animals"}
                     for day, bucket in sorted(days.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    episodes = [census(args.entry, args.opponent, seed) for seed in args.seeds]
    for row in episodes:
        print("seed %s: first %s | peak %s | last day %s | escapes %d %s | placements %d"
              % (row["seed"], row["animals_first_seen"], row["peak_alive_per_species"],
                 row["animals_alive_on_the_last_day"], row["total_escapes"],
                 row["escape_events_by_species"], row["placement_events"]))
        print("       feeding share of animal-steps by species %s | FEED %d, CARE %d"
              % (row["feeding_share"], row["feed_verbs_whole_season"],
                 row["care_verbs_whole_season"]))
    report = {"kind": "herd_feeding_census", "card_id": "CARD-HERD-FEEDING-TOUR-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/herd_feeding_census.py --opponent %s --seeds %s"
                        % (args.opponent, " ".join(str(s) for s in args.seeds)),
              "engine_rule": "an animal unfed at two consecutive day rolls escapes and the structure "
                             "stays empty (kaggriculture.py:805-836); output accrues only on fed days",
              "episodes": episodes,
              "note": "reads the shipped parent's own seasons; no candidate involved. Consumed seeds, "
                      "so exploratory."}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
