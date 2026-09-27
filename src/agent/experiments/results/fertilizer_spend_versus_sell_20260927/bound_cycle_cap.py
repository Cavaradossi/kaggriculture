"""Gate G0 of CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927, capped per plant cycle.

The first version of this reader counted every watered production day whose tile still had two slots of
room and called each of them a bonus unit. That is wrong for a crop which would have filled its cycle
anyway: kaggle_environments 1.32.7 caps each production at max_yield, so a melon watered through its whole
window reaches 6 with or without fertiliser and gains nothing but an earlier harvest. Over ten thousand
creditable days of wheat and several thousand of melon were worthlessness under that arithmetic, and the
bound came out at 10,908 coins a season for that reason alone.

What a unit really buys, per plant cycle, comes straight from the two production paths:
  L431-444  one-shot crop: each watering inside ages [(max_yield_day+1)//2, max_yield_day] adds two units
            when fertilised instead of one, and the tile starts the cycle at one unit (L223).
  L769-802  ongoing crop: at each interval day the tile adds two units when it was watered and fertilised,
            one when only watered, and the cycle starts at zero.
  L475-482  one unit spent on a tile covers that day and the next two.
So with D production events observed on a cycle, base b equal to 1 for a one-shot crop and 0 for an ongoing
one, and cap M, the unfertilised cycle ends at min(M, b+D) and the fertilised one at min(M, b+2D), which
buys min(D, M-b-D) extra units and nothing at all once the cycle was going to fill.

Two things this still cannot see, both reported as counts rather than coins. A shortened ongoing cycle can
let one more harvest fit before the season ends, which is time value the arithmetic above does not price.
And whether a hand could stand on the tile that day is not modelled at all, so every figure here is an
upper bound on the rule's value.

Run: python bound_cycle_cap.py [--limit 3] [--pool own|top_live|both] [--out fertilizer_cycle_cap_bound.jsonl]
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("D:/project/kaggriculture")
OUR_NAMES = {"onlyfarms", "hoo woo"}
LAST_DAY = 29
BONUS_DAYS_PER_UNIT = 3
PATTERNS = {"own": ("replay/submissions/*/episodes/*.json*",),
            "top_live": ("replay/reference/top-live/episodes/*.json*",),
            "both": ("replay/submissions/*/episodes/*.json*",
                     "replay/reference/top-live/episodes/*.json*")}


def load_payload(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        return json.loads(handle.read())


def dusk_index(day):
    return min((day + 1) * 24 - 1, 719)


def produces_that_day(crop_data, day, planted_day):
    """Whether the tile receives a production increment for the day just ended."""
    if crop_data["ongoing"]:
        since_first = (day + 1) - planted_day - crop_data["first_yield_day"]
        if since_first < 0 or since_first % crop_data["interval"]:
            return False
        return since_first // crop_data["interval"] + 1 <= crop_data["max_yield"]
    age = day - planted_day
    return (crop_data["max_yield_day"] + 1) // 2 <= age <= crop_data["max_yield_day"]


def read_season(path, seat, crops):
    """Every plant tile's production events, split into cycles at each observed harvest."""
    steps = (load_payload(path).get("steps")) or []
    events = defaultdict(list)
    fertilizer_prices = []
    verbs = defaultdict(int)
    for day in range(LAST_DAY + 1):
        for index in range(day * 24, min((day + 1) * 24, len(steps))):
            action = (steps[index][seat] or {}).get("action") or {}
            for verb in [action.get("farmer") or []] + list(action.get("hands") or []):
                if isinstance(verb, list) and verb:
                    verbs[str(verb[0])] += 1
        state = steps[dusk_index(day)][seat]
        observation = state.get("observation") or {}
        farms = observation.get("farms") or []
        prices = (observation.get("market") or {}).get("prices") or {}
        fertilizer_price = float(prices.get("FERTILIZER") or 0.0)
        if fertilizer_price > 0:
            fertilizer_prices.append(fertilizer_price)
        if len(farms) <= seat:
            continue
        for y, row in enumerate(farms[seat].get("tiles") or []):
            for x, tile in enumerate(row):
                if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                    continue
                crop_data = crops.get(tile.get("crop"))
                if not crop_data:
                    continue
                key = (y, x, tile.get("crop"), tile.get("planted_day"))
                in_window = produces_that_day(crop_data, day, tile.get("planted_day", 0))
                events[key].append({
                    "day": day,
                    "yield_at_dusk": int(tile.get("yield_units") or 0),
                    "watered": bool(tile.get("watered_today")),
                    "in_window": in_window,
                    "fertilized_active": int(tile.get("fertilized_until_day") or -1) >= day,
                    "price": float(prices.get(tile["crop"]) or 0.0),
                })
    return events, fertilizer_prices, verbs


def split_cycles(records):
    """Cut one plant's daily records at every observed drop in yield_units, which is a harvest."""
    cycles, current = [], []
    for record in sorted(records, key=lambda row: row["day"]):
        if current and record["yield_at_dusk"] < current[-1]["yield_at_dusk"]:
            cycles.append(current)
            current = []
        current.append(record)
    if current:
        cycles.append(current)
    return cycles


def cycles_for_plant(crop_data, cycle):
    """Extra units one cycle could have won, and whether the cycle simply ran out of season."""
    creditable = [row for row in cycle if row["watered"] and row["in_window"] and not row["fertilized_active"]]
    events = len(creditable)
    base = 0 if crop_data["ongoing"] else 1
    cap = crop_data["max_yield"]
    without = min(cap, base + events)
    with_bonus = min(cap, base + 2 * events)
    extra = with_bonus - without
    unfinished_ongoing_cycle = bool(crop_data["ongoing"] and cycle
                                    and cycle[-1]["day"] >= 27 and without < cap)
    return extra, events, unfinished_ongoing_cycle


def select(plans, spare, unit_cost, price_key="price"):
    """Take cycles by value, skipping any that lose money at this cost and any the supply cannot cover.

    The primary pass values a cycle at the median price it was posted at while watered and in window, which
    is roughly when that harvest would have been sold. The ceiling pass uses the highest price of the cycle.
    """
    taken, spent, gross = [], 0, 0.0
    for plan in sorted(plans, key=lambda row: -row["bonus_units"] * row[price_key]):
        value = plan["bonus_units"] * plan[price_key]
        if value <= plan["units_spent"] * unit_cost:
            continue
        if spent + plan["units_spent"] > spare:
            continue
        taken.append(plan)
        spent += plan["units_spent"]
        gross += value
    return taken, spent, gross


def bound_for_season(events, crops, fertilizer_prices, verbs, final_cash):
    """Per-cycle cap arithmetic, then the best plan the units we could have had allow."""
    unit_cost = sorted(fertilizer_prices)[len(fertilizer_prices) // 2] if fertilizer_prices else 0.0
    cheapest = min(fertilizer_prices) if fertilizer_prices else 0.0
    plans = []
    unfinished_cycles = 0
    for (y, x, crop, planted_day), records in events.items():
        crop_data = crops.get(crop)
        if not crop_data:
            continue
        for cycle in split_cycles(records):
            extra, events_count, unfinished = cycles_for_plant(crop_data, cycle)
            unfinished_cycles += int(unfinished)
            if extra <= 0 or events_count <= 0:
                continue
            prices = [row["price"] for row in cycle if row["watered"] and row["in_window"]]
            plans.append({"crop": crop, "plant": (y, x), "bonus_units": extra,
                          "units_spent": -(-extra // BONUS_DAYS_PER_UNIT),
                          "price": sorted(prices)[len(prices) // 2],
                          "ceiling_price": max(prices)})
    collected = int(verbs.get("COLLECT_FERTILIZER", 0))
    applied = int(verbs.get("FERTILIZE", 0))
    spare = max(0, collected - applied)
    taken, spent, gross = select(plans, spare, unit_cost)
    ceiling_taken, ceiling_spent, ceiling_gross = select(plans, spare, cheapest, "ceiling_price")
    per_crop = defaultdict(lambda: {"cycles": 0, "bonus_units": 0, "units_spent": 0, "gross": 0.0,
                                    "price": 0.0})
    for plan in taken:
        entry = per_crop[plan["crop"]]
        entry["cycles"] += 1
        entry["bonus_units"] += plan["bonus_units"]
        entry["units_spent"] += plan["units_spent"]
        entry["gross"] += plan["bonus_units"] * plan["price"]
        entry["median_price"] = round(max(entry["price"], plan["price"]), 1)
    return {
        "final_cash": final_cash,
        "fertilizer_collected": collected,
        "fertilizer_applied": applied,
        "spare_units": spare,
        "cycles_with_spare_room": len(plans),
        "cycles_with_spare_room_by_crop": dict(Counter(plan["crop"] for plan in plans)),
        "unfinished_ongoing_cycles": unfinished_cycles,
        "median_fertilizer_price": round(unit_cost, 1),
        "cheapest_fertilizer_price": round(cheapest, 1),
        "cycles_taken": len(taken),
        "bonus_units_taken": sum(plan["bonus_units"] for plan in taken),
        "units_spent": spent,
        "gross_at_cycle_cap": round(gross, 1),
        "net_at_median_cost": round(gross - spent * unit_cost, 1),
        "cycles_taken_at_ceiling_cost": len(ceiling_taken),
        "net_at_ceiling_cost": round(ceiling_gross - ceiling_spent * cheapest, 1),
        "plan_by_crop": {crop: {**values, "gross": round(values["gross"], 1),
                                "net": round(values["gross"] - values["units_spent"] * unit_cost, 1)}
                         for crop, values in sorted(per_crop.items())},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).with_name("fertilizer_cycle_cap_bound.jsonl"))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--pool", default="own", choices=tuple(PATTERNS))
    args = parser.parse_args()

    files = []
    for pattern in PATTERNS[args.pool]:
        files += sorted(ROOT.glob(pattern))
    if args.limit:
        files = files[:args.limit]
    from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS
    done = set()
    if args.out.exists():
        for line in args.out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["path"])
            except ValueError:
                continue
    handle = args.out.open("a", encoding="utf-8")
    written = skipped = failed = 0
    started = datetime.now(timezone.utc)
    for index, path in enumerate(files):
        name = os.path.basename(str(path))
        if name in done:
            skipped += 1
            continue
        try:
            payload = load_payload(path)
            names = [str(n).lower() for n in (payload.get("info") or {}).get("TeamNames") or []]
            ours = [i for i, lower in enumerate(names) if lower in OUR_NAMES]
            seat = ours[0] if ours else 0
            final_cash = float(((((payload.get("steps") or [[]])[-1][seat].get("observation") or {})
                                 .get("farms") or [{}])[seat]).get("money") or 0.0)
            events, fertilizer_prices, verbs = read_season(path, seat, CROPS)
            record = {"path": name, "pool": "own" if ours else "top_live", "seat": seat,
                      "episode": (payload.get("info") or {}).get("EpisodeId")}
            record.update(bound_for_season(events, CROPS, fertilizer_prices, verbs, final_cash))
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            written += 1
        except Exception as error:
            failed += 1
            handle.write(json.dumps({"path": name, "unreadable": str(error)[:140]}) + "\n")
        if index % 25 == 0:
            handle.flush()
            print("files %d/%d written %d failed %d  %.0fs"
                  % (index + 1, len(files), written, failed,
                     (datetime.now(timezone.utc) - started).total_seconds()), flush=True)
    handle.close()
    print("done: files %d written %d skipped %d failed %d" % (len(files), written, skipped, failed))


if __name__ == "__main__":
    main()
