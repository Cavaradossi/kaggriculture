#!/usr/bin/env python3
"""CARD-SEASON-PLAN-FUNDING-BRIDGE-20260920: compile deferred-commitment whole-season plans.

Identical rules to the joint compiler (standing-crop capacity, hire fib costs, conservative cash
walk, order chunking) with two registered differences: each crop has a start day, and the herd and
land commitments arrive after the wheat income starts. B4 puts the same herd back on day zero as
the control arm that tests the timing story instead of assuming it. Constants are imported from
the pinned engine and the closed cards' modules; nothing here retunes the walk.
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
ANIMAL_BUILD_AHEAD_DAYS = 1

BRIDGE_FAMILIES = {
    "B1_wheat_first_late_herd": {
        "crops": {"WHEAT": {"tiles": 56, "pace": 4, "start": 0},
                  "CARROT": {"tiles": 14, "pace": 2, "start": 2}},
        "crew": {"day0": 3, "ramp": 1, "cap": 9},
        "herd": [("COW", 5, 2), ("SHEEP", 5, 2)],
        "land_days": [9], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "B2_scale_up": {
        "crops": {"WHEAT": {"tiles": 90, "pace": 6, "start": 0},
                  "CARROT": {"tiles": 14, "pace": 2, "start": 2}},
        "crew": {"day0": 3, "ramp": 1, "cap": 11},
        "herd": [("COW", 5, 2), ("SHEEP", 5, 2)],
        "land_days": [9, 14], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "B3_service_tail": {
        "crops": {"WHEAT": {"tiles": 56, "pace": 4, "start": 0},
                  "CARROT": {"tiles": 14, "pace": 2, "start": 2},
                  "TOMATO": {"tiles": 22, "pace": 2, "start": 6}},
        "crew": {"day0": 3, "ramp": 1, "cap": 9},
        "herd": [("COW", 5, 2), ("SHEEP", 5, 2)],
        "land_days": [9], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "B4_control_day_zero_herd": {
        "crops": {"WHEAT": {"tiles": 56, "pace": 4, "start": 0},
                  "CARROT": {"tiles": 14, "pace": 2, "start": 2}},
        "crew": {"day0": 3, "ramp": 1, "cap": 9},
        "herd": [("COW", 0, 2), ("SHEEP", 0, 2)],
        "land_days": [9], "fertiliser": "sell", "fertilise_wheat": False,
    },
    "B5_small_herd": {
        "crops": {"WHEAT": {"tiles": 56, "pace": 4, "start": 0},
                  "CARROT": {"tiles": 14, "pace": 2, "start": 2}},
        "crew": {"day0": 3, "ramp": 1, "cap": 9},
        "herd": [("COW", 5, 1), ("SHEEP", 5, 1)],
        "land_days": [9], "fertiliser": "sell", "fertilise_wheat": False,
    },
}


def compile_bridge(name):
    family = BRIDGE_FAMILIES[name]
    prices = product_base_prices()
    orders = {day: [] for day in range(DAYS)}
    budgets = {}
    standing = {}
    remaining = {crop: spec["tiles"] for crop, spec in family["crops"].items()}
    harvest_units = {day: {} for day in range(DAYS)}
    harvest_tiles = {day: {} for day in range(DAYS)}
    quadrants = 1
    capacity = PLANTABLE_TILES_PER_QUADRANT
    flock = 0
    animals_in_shed = {}
    builds_due, purchases = {}, {}
    for kind, day, count in family["herd"]:
        structure = ANIMALS[kind]["structure"]
        build_day = max(0, day - ANIMAL_BUILD_AHEAD_DAYS)
        builds_due.setdefault(build_day, {})
        builds_due[build_day][structure] = builds_due[build_day].get(structure, 0) + count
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
        placed = min(sum(build_today.values()), sum(animals_in_shed.values()))
        for _ in range(placed):
            for kind in list(animals_in_shed):
                animals_in_shed[kind] -= 1
                flock += 1
                if not animals_in_shed[kind]:
                    del animals_in_shed[kind]
                break

        plant_today = 0
        for crop in sorted(remaining):
            spec = family["crops"][crop]
            if day < spec["start"] or remaining[crop] <= 0:
                continue
            free_tiles = capacity - sum(standing.values()) - plant_today
            tiles = min(spec["pace"], remaining[crop], max(0, free_tiles))
            if tiles <= 0:
                continue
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

        feed_need = flock
        bought = 0
        while feed_stock + bought < feed_need and cash > 0:
            orders[day].append(["BUY_PRODUCT", "WHEAT", 10])
            cash -= 10 * prices["WHEAT"] * PRICE_MARGIN
            bought += 10
        feed_stock += bought - feed_need

        fert_collect = flock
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
        "crops": family["crops"],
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("manifest",))
    parser.add_argument("--out", required=True)
    parser.add_argument("--actions", default=str(ROOT / "actions.json"))
    args = parser.parse_args()

    plans = [compile_bridge(name) for name in sorted(BRIDGE_FAMILIES)]
    payload = {
        "schema_version": 1,
        "kind": "candidate_plan_manifest",
        "card": "CARD-SEASON-PLAN-FUNDING-BRIDGE-20260920",
        "prereg": "src/agent/experiments/prereg/season_plan_funding_bridge_20260920.json",
        "echo_arm": "the shipped plan 0 tape spliced as candidate ECHO_base_plan0; its paired "
                    "difference must be exactly zero or the harness is broken",
        "base_plan0_economy": base_economy_summary(args.actions),
        "plans": plans,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote %s (%d plans; feasible %s; infeasible %s)"
          % (out, len(plans),
             [p["plan_id"] for p in plans if p["feasible"]],
             [p["plan_id"] for p in plans if not p["feasible"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
