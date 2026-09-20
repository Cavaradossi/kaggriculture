#!/usr/bin/env python3
"""CARD-SEASON-PLAN-JOINT-SCALE-20260920: compile base-scale joint schedules for the frozen pipeline.

The previous card's families planted small front-loaded batches and let the rest of the season idle.
The base tape does not: it plants 239 times on a fleet that fits inside the quadrants because
harvested ground is replanted. That is the modelling gap this compiler closes - standing crops,
not cumulative plantings, are what a quadrant holds - plus an explicit crew curve (day-zero crew,
daily ramp, cap) so a family can commit labour the way the base tape does.

The executor, self-recorder and evaluator are imported from main unchanged; only families and
bands are new on this card, as registered. The cash walk is inherited and stays conservative.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.season_plan_generator import (DAYS, LAST_DAY, MAX_ORDERS_PER_STEP, PLANTABLE_TILES_PER_QUADRANT,
                                         PRICE_MARGIN, SALE_INCOME_DISCOUNT, TURNS_PER_DAY,
                                         CROPS, ANIMALS, LAND_PRICES, daily_hire_cost,
                                         harvest_events, product_base_prices, base_economy_summary)

STARTING_MONEY = 3000.0
FEED_WHEAT_PER_ANIMAL_DAY = 1     # engine FEED takes one wheat from the worker's bag
FERTILISER_PER_ANIMAL_DAY = 1
ANIMAL_BUILD_AHEAD_DAYS = 1       # pasture or coop is budgeted the day before its animals are bought

JOINT_FAMILIES = {
    "J1_base_mirror_light": {
        "crop_tiles": {"WHEAT": 60, "CARROT": 14, "STRAWBERRY": 10, "MELON": 6},
        "plant_daily_tiles": {"WHEAT": 4, "CARROT": 2, "STRAWBERRY": 2, "MELON": 2},
        "crew": {"day0": 5, "ramp": 1, "cap": 12},
        "herd": [("COW", 0, 2), ("SHEEP", 0, 2), ("COW", 6, 3), ("SHEEP", 8, 3), ("GOOSE", 10, 3)],
        "land_days": [6, 11], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "J2_fertilised_grain": {
        "crop_tiles": {"WHEAT": 80, "CARROT": 12, "STRAWBERRY": 8},
        "plant_daily_tiles": {"WHEAT": 5, "CARROT": 2, "STRAWBERRY": 2},
        "crew": {"day0": 5, "ramp": 1, "cap": 12},
        "herd": [("COW", 0, 2), ("SHEEP", 0, 2), ("SHEEP", 7, 3)],
        "land_days": [6, 11], "fertiliser": "keep", "fertilise_wheat": True,
    },
    "J3_service_heavy": {
        "crop_tiles": {"TOMATO": 24, "STRAWBERRY": 16, "WHEAT": 60, "CARROT": 10},
        "plant_daily_tiles": {"TOMATO": 2, "STRAWBERRY": 2, "WHEAT": 4, "CARROT": 2},
        "crew": {"day0": 5, "ramp": 1, "cap": 12},
        "herd": [("GOOSE", 2, 3), ("GOOSE", 9, 3)],
        "land_days": [6, 11], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "J4_melon_late": {
        "crop_tiles": {"MELON": 12, "WHEAT": 80, "CARROT": 20},
        "plant_daily_tiles": {"MELON": 2, "WHEAT": 5, "CARROT": 2},
        "crew": {"day0": 4, "ramp": 1, "cap": 11},
        "herd": [("SHEEP", 2, 2)],
        "land_days": [5, 10], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "J5_herd_heavy": {
        "crop_tiles": {"WHEAT": 120, "CARROT": 10},
        "plant_daily_tiles": {"WHEAT": 6, "CARROT": 2},
        "crew": {"day0": 6, "ramp": 1, "cap": 12},
        "herd": [("COW", 0, 3), ("SHEEP", 0, 3), ("COW", 4, 3), ("SHEEP", 6, 3),
                 ("COW", 9, 2), ("GOOSE", 11, 4)],
        "land_days": [6, 11], "fertiliser": "keep", "fertilise_wheat": True,
    },
    "J6_half_crew": {
        "crop_tiles": {"WHEAT": 60, "CARROT": 14, "STRAWBERRY": 10, "MELON": 6},
        "plant_daily_tiles": {"WHEAT": 4, "CARROT": 2, "STRAWBERRY": 2, "MELON": 2},
        "crew": {"day0": 3, "ramp": 1, "cap": 6},
        "herd": [("COW", 0, 2), ("SHEEP", 0, 2)],
        "land_days": [6, 11], "fertiliser": "sell", "fertilise_wheat": False,
    },
}


def compile_joint(name):
    family = JOINT_FAMILIES[name]
    prices = product_base_prices()
    orders = {day: [] for day in range(DAYS)}
    budgets = {}
    standing = {}
    harvest_units = {day: {} for day in range(DAYS)}
    harvest_tiles = {day: {} for day in range(DAYS)}
    remaining = dict(family["crop_tiles"])
    quadrants = 1
    capacity = PLANTABLE_TILES_PER_QUADRANT
    flock = 0
    animals_in_shed = {}
    builds_due = {}          # day -> {PASTURE: n, COOP: n}
    purchases = {}           # day -> {kind: count}
    for kind, day, count in family["herd"]:
        structure = ANIMALS[kind]["structure"]
        build_day = max(0, day - ANIMAL_BUILD_AHEAD_DAYS)
        builds_due.setdefault(build_day, {}).setdefault(structure, 0)
        builds_due[build_day][structure] += count
        purchases.setdefault(day, {})[kind] = purchases.get(day, {}).get(kind, 0) + count

    cash = STARTING_MONEY
    worst_cash, worst_day = cash, 0
    feed_stock = 0.0
    fertiliser_bank = 0.0
    sale_plan = {}

    for day in range(DAYS):
        crew = min(family["crew"]["cap"] - 1,
                   family["crew"]["day0"] + family["crew"]["ramp"] * day)
        orders[day].extend([["HIRE"]] * crew)
        cash -= daily_hire_cost(crew)

        if day in family["land_days"] and quadrants < 4:
            orders[day].append(["BUY_LAND"])
            cash -= LAND_PRICES[quadrants - 1] * PRICE_MARGIN
            quadrants += 1
            capacity = PLANTABLE_TILES_PER_QUADRANT * quadrants

        build_today = builds_due.get(day, {})
        for kind, count in purchases.get(day, {}).items():
            orders[day].append(["BUY_ANIMAL", kind, count])
            cash -= count * ANIMALS[kind]["cost"] * PRICE_MARGIN
            animals_in_shed[kind] = animals_in_shed.get(kind, 0) + count
        placed = min(sum(build_today.values()) + len_pending_slots(flock),
                     sum(animals_in_shed.values()))
        for _ in range(placed):
            for kind in list(animals_in_shed):
                animals_in_shed[kind] -= 1
                flock += 1
                if not animals_in_shed[kind]:
                    del animals_in_shed[kind]
                break

        plant_today = 0
        for crop in sorted(remaining):
            pace = family["plant_daily_tiles"][crop]
            while remaining[crop] > 0:
                free_tiles = capacity - sum(standing.values()) - plant_today
                tiles = min(pace, remaining[crop], free_tiles)
                if tiles <= 0:
                    break
                orders[day].append(["BUY_SEED", crop, tiles])
                cash -= tiles * CROPS[crop]["seed"] * PRICE_MARGIN
                remaining[crop] -= tiles
                plant_today += tiles
                standing[crop] = standing.get(crop, 0) + tiles
                for event_day in harvest_events(crop, day):
                    if event_day < DAYS:
                        harvest_units[event_day][crop] = harvest_units[event_day].get(crop, 0) + \
                            tiles * CROPS[crop]["max_yield"]
                        harvest_tiles[event_day][crop] = harvest_tiles[event_day].get(crop, 0) + tiles

        for crop, units in harvest_units.get(day, {}).items():
            if not CROPS[crop]["ongoing"]:
                standing[crop] = max(0, standing.get(crop, 0) - harvest_tiles[day].get(crop, 0))
            if crop == "WHEAT":
                feed_stock += units
            sale_plan.setdefault(min(LAST_DAY - 1, day + 2), []).append((crop, units))
            cash += units * prices.get(crop, 1) * SALE_INCOME_DISCOUNT

        feed_need = flock * FEED_WHEAT_PER_ANIMAL_DAY
        bought = 0
        while feed_stock + bought < feed_need and cash > 0:
            orders[day].append(["BUY_PRODUCT", "WHEAT", 10])
            cash -= 10 * prices["WHEAT"] * PRICE_MARGIN
            bought += 10
        feed_stock += bought - feed_need

        fert_collect = flock * FERTILISER_PER_ANIMAL_DAY
        fert_use = 0
        if family["fertiliser"] == "keep":
            fert_use = min(fert_collect, standing.get("WHEAT", 0)) if family["fertilise_wheat"] else 0
            fertiliser_bank += fert_collect - fert_use
            if day % 4 == 3 and fertiliser_bank >= 2:
                sale_plan.setdefault(day, []).append(("FERTILIZER", int(fertiliser_bank)))
                cash += fertiliser_bank * prices.get("FERTILIZER", 1) * SALE_INCOME_DISCOUNT
                fertiliser_bank = 0.0
        elif flock and day % 2 == 1:
            sale_plan.setdefault(day, []).append(("FERTILIZER", fert_collect))
            cash += fert_collect * prices.get("FERTILIZER", 1) * SALE_INCOME_DISCOUNT

        worker_capacity = (crew + 1) * TURNS_PER_DAY
        budgets[day] = {
            "PLANT": plant_today,
            "WATER": min(sum(standing.values()), worker_capacity // 2),
            "HARVEST": sum(harvest_tiles.get(day, {}).values()) * 2,
            "FEED": flock,
            "CARE": flock,
            "COLLECT_FERTILIZER": fert_collect,
            "FERTILIZE": int(fert_use),
            "BUILD_PASTURE": build_today.get("PASTURE", 0),
            "BUILD_COOP": build_today.get("COOP", 0),
            "PLACE": placed,
            "PICKUP": (crew + 1) * 8,
        }
        if cash < worst_cash:
            worst_cash, worst_day = cash, day

    orders_by_step = {}
    for day in range(DAYS):
        block = list(orders[day])
        totals = {}
        for crop, units in sale_plan.get(day, []):
            totals[crop] = totals.get(crop, 0) + int(units)
        block.extend(["SELL", crop, qty] for crop, qty in sorted(totals.items()) if qty > 0)
        for start in range(0, len(block), MAX_ORDERS_PER_STEP):
            orders_by_step[day * TURNS_PER_DAY + start // MAX_ORDERS_PER_STEP] = \
                block[start:start + MAX_ORDERS_PER_STEP]

    return {
        "plan_id": name,
        "family": name,
        "crop_tiles": family["crop_tiles"],
        "crew": family["crew"],
        "herd": family["herd"],
        "land_days": family["land_days"],
        "fertiliser": family["fertiliser"],
        "orders_by_step": {str(step): block for step, block in sorted(orders_by_step.items())},
        "work_budget_by_day": {str(day): counts for day, counts in sorted(budgets.items())},
        "cash_walk": {"final_model_cash": round(cash, 1),
                      "worst_model_cash": round(worst_cash, 1), "worst_on_day": worst_day},
        "feasible": worst_cash >= 0,
    }


def len_pending_slots(flock_total):
    """Pastures and coops already built and unstocked are slots for today's placement."""
    return 0 if flock_total == 0 else 4     # a quadrant hosts several structures; four spare slots is conservative


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("manifest",))
    parser.add_argument("--out", required=True)
    parser.add_argument("--actions", default=str(ROOT / "actions.json"))
    args = parser.parse_args()

    plans = [compile_joint(name) for name in sorted(JOINT_FAMILIES)]
    payload = {
        "schema_version": 1,
        "kind": "candidate_plan_manifest",
        "card": "CARD-SEASON-PLAN-JOINT-SCALE-20260920",
        "prereg": "src/agent/experiments/prereg/season_plan_joint_scale_20260920.json",
        "echo_arm": "copy of the shipped plan 0 tape, evaluated as a candidate; its paired "
                    "difference must be exactly zero or the splice path is broken",
        "base_plan0_economy": base_economy_summary(args.actions),
        "plans": plans,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote %s (%d plans; feasible %d; infeasible %s)"
          % (out, len(plans), sum(1 for p in plans if p["feasible"]),
             [p["plan_id"] for p in plans if not p["feasible"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
