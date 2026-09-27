"""Size the herd from our own recorded seasons: how many animals we keep, how many we
actually feed, and how many action slots are left idle.

Read-only over replay/admitted/*.json. Prints, per seat, the daily ledger the stocking
plan has to live inside:

  units      farmer + hands available that day (one action each per turn)
  slots      unit-turns offered that day
  idle       of those, how many the season spent on PASS
  structures COOP + PASTURE tiles standing at the end of the day
  animals    animals standing at the end of the day
  feed/care  how many FEED / CARE orders that day addressed an animal tile
  harvest    HARVEST orders that took an animal product
  shed       units in the shared shed at the end of the day (capacity 100)

Run: python .research/herd_budget/profile_herd_budget.py [--episodes N] [--out out.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics

TURNS_PER_DAY = 24
ANIMAL_STRUCTURES = {"COOP", "PASTURE"}
PRODUCT_FROM_ANIMAL = {"GOOSE": "EGG", "COW": "MILK", "SHEEP": "WOOL"}


def observation_of(steps, index, seat):
    """The observation the action at steps[index] was answering."""
    for back in (index - 1, index):
        state = steps[back][seat]
        if isinstance(state, dict) and isinstance(state.get("observation"), dict):
            obs = state["observation"]
            if "farms" in obs:
                return obs
    return None


def animal_tiles(tiles):
    herd = []
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row):
            if isinstance(tile, dict) and "animal" in tile:
                herd.append((x, y, tile["animal"], tile.get("yield_units", 0)))
    return herd


def structure_count(tiles):
    kinds = collections.Counter()
    for row in tiles:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") in ANIMAL_STRUCTURES:
                kinds[tile["kind"]] += 1
    return kinds


def seat_days(steps, seat):
    """One ledger row per day for one seat, built from the action stream plus its observation."""
    rows = {}
    for index in range(1, len(steps)):
        state = steps[index][seat]
        if not isinstance(state, dict):
            continue
        action = state.get("action")
        if not isinstance(action, dict):
            continue
        obs = observation_of(steps, index, seat)
        if obs is None:
            continue
        farm = obs["farms"][seat]
        tiles = farm["tiles"]
        day = int(obs["day"])
        row = rows.setdefault(day, {
            "day": day, "slots": 0, "idle": 0, "feed": 0, "care": 0, "harvest": 0,
            "build": 0, "place": 0, "pickup_wheat": 0, "verbs": collections.Counter(),
            "units": 1 + len(farm.get("hands") or []),
            "animals_start": len(animal_tiles(tiles)),
            "structures_start": structure_count(tiles),
        })
        row["slots"] += row["units"]
        workers = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
        positions = [farm["farmer"], *(farm.get("hands") or [])]
        herd_at = {(x, y): animal for (x, y, animal, _) in animal_tiles(tiles)}
        for worker, work in enumerate(workers):
            verb = work[0] if work else "PASS"
            row["verbs"][verb] += 1
            if verb == "PASS":
                row["idle"] += 1
            elif verb in ("FEED", "CARE"):
                if worker < len(positions):
                    x, y = positions[worker]
                    if (x, y) in herd_at:
                        row["feed" if verb == "FEED" else "care"] += 1
            elif verb == "HARVEST":
                if worker < len(positions):
                    x, y = positions[worker]
                    if (x, y) in herd_at:
                        row["harvest"] += 1
            elif verb in ("BUILD_COOP", "BUILD_PASTURE"):
                row["build"] += 1
            elif verb == "PLACE":
                row["place"] += 1
            elif verb == "PICKUP" and len(work) > 1 and work[1] == "WHEAT":
                row["pickup_wheat"] += 1
    for row in rows.values():
        row["verbs"] = dict(row["verbs"])
    return [rows[key] for key in sorted(rows)]


def episode_summary(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    steps = document["steps"]
    per_seat = {}
    for seat in range(len(document.get("statuses") or [0, 0])):
        days = seat_days(steps, seat)
        if not days:
            continue
        final_obs = observation_of(steps, len(steps) - 1, seat)
        tiles = final_obs["farms"][seat]["tiles"]
        shed = ((final_obs.get("private") or {}).get("shed") or {})
        feed_gap = [row["animals_start"] - row["feed"] for row in days if row["animals_start"] > 0]
        per_seat[seat] = {
            "cash": float(final_obs["farms"][seat]["money"]),
            "days": len(days),
            "idle_slots_total": sum(row["idle"] for row in days),
            "slots_total": sum(row["slots"] for row in days),
            "feed_orders_total": sum(row["feed"] for row in days),
            "care_orders_total": sum(row["care"] for row in days),
            "animal_harvests_total": sum(row["harvest"] for row in days),
            "build_orders_total": sum(row["build"] for row in days),
            "place_orders_total": sum(row["place"] for row in days),
            "mean_animals_last_days": round(statistics.mean(
                [row["animals_start"] for row in days if row["day"] >= max(d["day"] for d in days) - 8]), 1),
            "structures_at_end": dict(structure_count(tiles)),
            "animals_at_end": len(animal_tiles(tiles)),
            "shed_at_end": int(sum(shed.values())),
            "mean_daily_unfed_animals": round(statistics.mean(feed_gap), 1) if feed_gap else 0.0,
            "days_with_unfed_animals": sum(1 for gap in feed_gap if gap > 0),
            "daily": days,
        }
    return {"episode": path.name, "seats": per_seat}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path("replay/admitted"))
    parser.add_argument("--episodes", type=int, default=12)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    episodes = sorted(args.root.glob("*.json"))[:args.episodes]
    documents = [episode_summary(path) for path in episodes]

    grouped = collections.defaultdict(list)
    for document in documents:
        for seat, row in document["seats"].items():
            grouped[seat].append(row)
    for seat, rows in sorted(grouped.items()):
        print(f"\nseat {seat}  n={len(rows)} episodes")
        for key in ("cash", "idle_slots_total", "slots_total", "feed_orders_total",
                    "care_orders_total", "animal_harvests_total", "build_orders_total",
                    "place_orders_total", "mean_animals_last_days", "animals_at_end",
                    "shed_at_end", "mean_daily_unfed_animals", "days_with_unfed_animals"):
            values = [row[key] for row in rows]
            print(f"  {key:<26} median {statistics.median(values):>9,.0f}   "
                  f"min {min(values):>9,.0f}   max {max(values):>9,.0f}")
        kinds = collections.Counter()
        for row in rows:
            for kind, count in row["structures_at_end"].items():
                kinds[kind] += count
        print(f"  structures_at_end sums   {dict(kinds)}")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(documents, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
