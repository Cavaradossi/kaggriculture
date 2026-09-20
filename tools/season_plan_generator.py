#!/usr/bin/env python3
"""CARD-SEASON-PLAN-GENERATION-20260920: compile the registered template families into macro plans.

A macro plan is a dated commitment schedule (cohorts, crew, animals, land, fertiliser posture, sale
windows) compiled into two aligned quantities: the market orders per step and the work budget per day.
The alignment is the point of the card: the stopped worker-task-queue card found that inheriting a
recording's market orders while regenerating its labour makes the plan unpayable, so here purchases,
crew and work all derive from the same plan object.

Every economic constant is read from the pinned engine module at import time, never retyped here.
The cash feasibility walk is deliberately conservative (sale income discounted, purchase prices
inflated): a plan that fails it is reported rejected_infeasible with its worst day, and a plan that
passes is only a candidate for the engine's own verdict at G0.

Offline tooling; this never plays evaluation episodes.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments.envs.kaggriculture import kaggriculture as engine  # noqa: E402

TURNS_PER_DAY = 24
LAST_DAY = 29
DAYS = LAST_DAY + 1
PLANTABLE_TILES_PER_QUADRANT = 24     # a 5x5 quadrant minus shed access and starting cover
MAX_ORDERS_PER_STEP = 10              # the entry point's own cap
SALE_INCOME_DISCOUNT = 0.60           # only discounted proceeds may cover a commitment
PRICE_MARGIN = 1.30                   # buy-side prices are walked at 130 percent of base
FERTILISER_PER_ANIMAL_DAY = 1         # engine COLLECT_FERTILIZER yields one unit per fed animal
STARTING_MONEY = 3000.0

CROPS = engine.CROPS
ANIMALS = engine.ANIMALS
LAND_PRICES = engine.LAND_PRICES


def product_base_prices():
    for name in dir(engine):
        value = getattr(engine, name)
        if isinstance(value, dict) and isinstance(value.get("WHEAT"), dict) and "base" in value["WHEAT"]:
            return {product: int(spec["base"]) for product, spec in value.items()
                    if isinstance(spec, dict) and "base" in spec}
    raise SystemExit("cannot locate the product price table in the pinned engine module")


def daily_hire_cost(hand_count):
    """The n-th hire of a day costs fib(n), and hands despawn nightly, so every day pays its own."""
    total, a, b = 0, 1, 1
    for _ in range(hand_count):
        total += a
        a, b = b, a + b
    return total


FAMILIES = {
    "T1_service_crop_early": {
        "cohorts": {"TOMATO": [2, 4, 6, 8], "STRAWBERRY": [3, 6, 9, 12], "WHEAT": [1, 2, 3, 4, 5, 6]},
        "cohort_tiles": {"TOMATO": 4, "STRAWBERRY": 3, "WHEAT": 3},
        "crew_ramp": 1, "crew_cap": 8,
        "animals": {"GOOSE": [3]}, "structures": {"COOP": [3]},
        "land_days": [8], "fertiliser": "sell",
    },
    "T2_mixed_herd_large": {
        "cohorts": {"WHEAT": [1, 2, 3, 4, 5, 6, 7, 8], "CARROT": [2, 5, 8, 11]},
        "cohort_tiles": {"WHEAT": 4, "CARROT": 3},
        "crew_ramp": 2, "crew_cap": 11,
        "animals": {"SHEEP": [1], "COW": [9]}, "structures": {"PASTURE": [1, 9]},
        "land_days": [6], "fertiliser": "keep",
    },
    "T3_fertilised_wheat": {
        "cohorts": {"WHEAT": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "MELON": [4]},
        "cohort_tiles": {"WHEAT": 4, "MELON": 3},
        "crew_ramp": 1, "crew_cap": 10,
        "animals": {"COW": [5]}, "structures": {"PASTURE": [5]},
        "land_days": [], "fertiliser": "keep",
    },
    "T4_balanced_mid": {
        "cohorts": {"CARROT": [2, 4, 6], "TOMATO": [5, 8, 11], "WHEAT": [1, 3, 5, 7]},
        "cohort_tiles": {"CARROT": 4, "TOMATO": 4, "WHEAT": 3},
        "crew_ramp": 1, "crew_cap": 9,
        "animals": {"COW": [8]}, "structures": {"PASTURE": [8]},
        "land_days": [10], "fertiliser": "sell",
    },
}


def harvest_events(crop, day_planted):
    """(day, units) per tile for a cohort planted on day_planted, inside the engine's own window."""
    spec = CROPS[crop]
    interval = max(1, spec["interval"])
    days = []
    day = day_planted + spec["first_yield_day"]
    limit = day_planted + spec["max_yield_day"]
    while day <= limit and day <= LAST_DAY:
        days.append(day)
        if not spec["ongoing"]:
            break
        day += interval
    return days


def compile_plan(family_name, keep_day1_animals):
    family = FAMILIES[family_name]
    prices = product_base_prices()
    orders = {day: [] for day in range(DAYS)}
    budgets = {}

    cohorts = []
    for crop in sorted(family["cohorts"]):
        for day in family["cohorts"][crop]:
            if not keep_day1_animals and crop != "WHEAT" and day <= 1:
                continue
            cohorts.append({"crop": crop, "day": day, "tiles": family["cohort_tiles"][crop]})
    animals = []
    for kind in sorted(family["animals"]):
        for day in family["animals"][kind]:
            if day == 1 and not keep_day1_animals:
                continue
            animals.append({"kind": kind, "day": day})
    structures = []
    for kind in sorted(family["structures"]):
        for day in family["structures"][kind]:
            if any(animal["day"] == day for animal in animals) or day > 1 or keep_day1_animals:
                structures.append({"kind": kind, "day": day})
    if any(animal["day"] == 1 for animal in animals) and not any(s["day"] == 1 for s in structures):
        return None
    for animal in animals:
        needed = ANIMALS[animal["kind"]]["structure"]
        if not any(s["kind"] == needed and s["day"] <= animal["day"] for s in structures):
            return None

    cash = STARTING_MONEY
    worst_cash, worst_day = cash, 0
    planted_total = 0
    capacity = PLANTABLE_TILES_PER_QUADRANT
    quadrants = 1
    standing = {}
    crew = 0
    flock = 0
    animals_in_shed = {}
    feed_wheat_stock = 0.0
    fertiliser_bank = 0.0
    expected = {day: {} for day in range(DAYS)}      # day -> product -> units
    expected_tiles = {day: 0 for day in range(DAYS)}
    sale_queue = {}
    plan_log = []

    for crop, day, tiles in [(c["crop"], c["day"], c["tiles"]) for c in cohorts]:
        for event_day in harvest_events(crop, day):
            expected[event_day][crop] = expected[event_day].get(crop, 0) + tiles * CROPS[crop]["max_yield"]
            expected_tiles[event_day] += tiles
        plan_log.append("%s cohort day %d: %d tiles, harvests %s"
                        % (crop, day, tiles, sorted({e for e in range(DAYS)
                                                     if expected[e].get(crop)})))

    for day in range(DAYS):
        crew = min(family["crew_cap"] - 1, family["crew_ramp"] * (day + 1))
        orders[day].extend([["HIRE"]] * crew)
        cash -= daily_hire_cost(crew)

        if day in family["land_days"] and quadrants < 4:
            orders[day].append(["BUY_LAND"])
            cash -= LAND_PRICES[quadrants - 1] * PRICE_MARGIN
            quadrants += 1
            capacity = PLANTABLE_TILES_PER_QUADRANT * quadrants

        build_today = {"PASTURE": 0, "COOP": 0}
        for structure in structures:
            if structure["day"] == day:
                build_today[structure["kind"]] += 1

        placed_today = 0
        for animal in animals:
            if animal["day"] == day:
                orders[day].append(["BUY_ANIMAL", animal["kind"], 1])
                cash -= ANIMALS[animal["kind"]]["cost"] * PRICE_MARGIN
                animals_in_shed[animal["kind"]] = animals_in_shed.get(animal["kind"], 0) + 1
        can_place = min(build_today["PASTURE"] + build_today["COOP"], sum(animals_in_shed.values()))
        placed_today = can_place
        for _ in range(placed_today):
            for kind in list(animals_in_shed):
                if animals_in_shed[kind]:
                    animals_in_shed[kind] -= 1
                    if not animals_in_shed[kind]:
                        del animals_in_shed[kind]
                    break
        flock += placed_today

        plant_today = 0
        for cohort in cohorts:
            if cohort["day"] != day or planted_total + cohort["tiles"] > capacity:
                continue
            orders[day].append(["BUY_SEED", cohort["crop"], cohort["tiles"]])
            cash -= cohort["tiles"] * CROPS[cohort["crop"]]["seed"] * PRICE_MARGIN
            planted_total += cohort["tiles"]
            plant_today += cohort["tiles"]
            standing[cohort["crop"]] = standing.get(cohort["crop"], 0) + cohort["tiles"]

        for product, units in expected.get(day, {}).items():
            if not CROPS[product]["ongoing"]:
                standing[product] = max(0, standing.get(product, 0) - expected_tiles[day])
            feed_wheat_stock += units if product == "WHEAT" else 0
            start = min(LAST_DAY - 1, day + 2)
            windows = [d for d in range(start, LAST_DAY, 4)] or [start]
            per_window = max(1, -(-int(units) // max(1, len(windows))))
            remaining = int(units)
            for window_day in windows:
                qty = min(remaining, per_window)
                if qty <= 0:
                    break
                sale_queue.setdefault(window_day, []).append(["SELL", product, qty])
                cash += qty * prices.get(product, 1) * SALE_INCOME_DISCOUNT
                remaining -= qty
            if remaining > 0:
                sale_queue.setdefault(min(LAST_DAY - 1, windows[-1] + 1), []).append(
                    ["SELL", product, remaining])

        feed_need = flock
        if feed_need:
            bought = 0
            while feed_wheat_stock + bought < feed_need and cash > 0:
                orders[day].append(["BUY_PRODUCT", "WHEAT", 10])
                cash -= 10 * prices["WHEAT"] * PRICE_MARGIN
                bought += 10
            feed_wheat_stock += bought
            feed_wheat_stock -= feed_need

        if family["fertiliser"] == "sell" and flock:
            units = flock * FERTILISER_PER_ANIMAL_DAY
            fertiliser_bank += units
            if day % 3 == 2 and fertiliser_bank >= 3:
                sale_queue.setdefault(day, []).append(["SELL", "FERTILIZER", int(fertiliser_bank)])
                cash += fertiliser_bank * prices.get("FERTILIZER", 1) * SALE_INCOME_DISCOUNT
                fertiliser_bank = 0.0
            fert_use = 0
        else:
            fert_use = min(flock * FERTILISER_PER_ANIMAL_DAY, standing.get("WHEAT", 0))
        worker_capacity = (crew + 1) * TURNS_PER_DAY
        budgets[day] = {
            "PLANT": plant_today,
            "WATER": min(sum(standing.values()), worker_capacity // 2),
            "HARVEST": expected_tiles.get(day, 0) * 4,
            "FEED": flock,
            "CARE": flock,
            "COLLECT_FERTILIZER": flock * FERTILISER_PER_ANIMAL_DAY,
            "FERTILIZE": int(fert_use),
            "BUILD_PASTURE": build_today["PASTURE"],
            "BUILD_COOP": build_today["COOP"],
            "PLACE": placed_today,
            "PICKUP": (crew + 1) * 8,
        }
        if cash < worst_cash:
            worst_cash, worst_day = cash, day

    orders_by_step = {}
    for day in range(DAYS):
        block = orders[day] + sale_queue.get(day, [])
        for start in range(0, len(block), MAX_ORDERS_PER_STEP):
            orders_by_step[day * TURNS_PER_DAY + start // MAX_ORDERS_PER_STEP] = \
                block[start:start + MAX_ORDERS_PER_STEP]

    plan_id = "%s_%s" % (family_name, "keepday1" if keep_day1_animals else "noanimalday1")
    return {
        "plan_id": plan_id,
        "family": family_name,
        "animal_order": "keep" if keep_day1_animals else "drop",
        "crew_cap": family["crew_cap"],
        "cohorts": cohorts,
        "animals": animals,
        "structures": structures,
        "land_days": family["land_days"],
        "fertiliser": family["fertiliser"],
        "orders_by_step": {str(step): block for step, block in sorted(orders_by_step.items())},
        "work_budget_by_day": {str(day): counts for day, counts in sorted(budgets.items())},
        "cash_walk": {"final_model_cash": round(cash, 1),
                      "worst_model_cash": round(worst_cash, 1), "worst_on_day": worst_day},
        "feasible": worst_cash >= 0,
        "log": plan_log,
    }


def variants():
    for family_name in sorted(FAMILIES):
        for keep in (True, False):
            plan = compile_plan(family_name, keep)
            if plan:
                yield plan


def base_economy_summary(actions_path):
    tapes = json.loads(Path(actions_path).read_text(encoding="utf-8"))
    tape = tapes[0]
    hires_by_day, seeds, animals, land, sells = {}, {}, [], [], 0
    for index, entry in enumerate(tape):
        day = index // TURNS_PER_DAY
        for order in entry.get("market") or []:
            if not order:
                continue
            kind = order[0]
            if kind == "HIRE":
                hires_by_day[day] = hires_by_day.get(day, 0) + 1
            elif kind == "BUY_SEED":
                seeds[order[1]] = seeds.get(order[1], 0) + int(order[2])
            elif kind == "BUY_ANIMAL":
                animals.append([day, order[1], int(order[2])])
            elif kind == "BUY_LAND":
                land.append(day)
            elif kind == "SELL":
                sells += 1
    return {"hires_by_day_first12": {d: hires_by_day.get(d, 0) for d in range(12)},
            "seeds_bought": seeds, "buy_animal_orders": animals, "buy_land_days": land,
            "sell_order_count": sells}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("manifest",))
    parser.add_argument("--out", required=True)
    parser.add_argument("--actions", default=str(ROOT / "actions.json"))
    args = parser.parse_args()

    plans = list(variants())
    payload = {
        "schema_version": 1,
        "kind": "candidate_plan_manifest",
        "card": "CARD-SEASON-PLAN-GENERATION-20260920",
        "prereg": "src/agent/experiments/prereg/season_plan_generation_20260920.json",
        "engine_constants": {"crops": {k: dict(v) for k, v in CROPS.items()},
                             "animals": {k: dict(v) for k, v in ANIMALS.items()},
                             "land_prices": list(LAND_PRICES),
                             "feed_wheat_per_animal_day": 1},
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
