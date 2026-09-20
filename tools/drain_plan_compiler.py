#!/usr/bin/env python3
"""CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920: compile animal-centre whole-season plans.

The drain bound (docs/MODELING.md, 2026-09-20) says the renewable sinks of a season are mostly
animal products, and the engine's own production rules with daily feed+care give goose 2 eggs/day,
cow 3 milk/2 days, sheep 3 wool/3 days. This compiler plans around that centre instead of bolting
animals onto a crop schedule, and books income at the measured drain (no sale is ever assumed
beyond what the town drinks, price taken from the engine's own dump-curve for a 24-unit block).

Rules kept frozen from the closed cards: hire cost fib, BUY/SELL order chunking with the
conservative margin constants, standing-crop watering obligations every day until harvest, harvest
at the modelled events, non-ongoing tiles released at harvest. NEW accounting, preregistered:
- per-day per-item sellable pool = shed carry-over + production arriving that day;
- booked sale = min(pool, season drain median for the item / DAYS), priced at the engine's mean
  unit price for that block size (imported, not re-derived);
- feed wheat comes off the pool before its sale is booked; a shortfall is bought at market+margin;
- fertilizer income is zero (no shop and no town centre consumes it), so fertilizer value enters
  only through FERTILIZE actions, which these families budget at zero.

Offline tooling. Never imported by online code.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

sys.path.insert(0, os.path.join(ROOT, ".venv", "Lib", "site-packages"))
from kaggle_environments.envs.kaggriculture.kaggriculture import (  # noqa: E402
    ANIMALS, CROPS, market_price)

DAYS = 30
TURNS_PER_DAY = 24
STARTING_MONEY = 3000
PRICE_MARGIN = 1.30
LAND_PRICES = [1000, 2000, 4000]
PLANTABLE_TILES_PER_QUADRANT = 25
MAX_ORDERS_PER_STEP = 10
# season drain medians measured on eight idle-engine seeds (MODELING bound, animal centre first)
TOWN_DRAIN_MEDIAN = {"WOOL": 264, "MILK": 282, "EGG": 237, "STRAWBERRY": 444, "WHEAT": 567,
                     "CARROT": 147, "TOMATO": 237, "MELON": 30, "FERTILIZER": 0}

FAMILIES = {
    "D1_animal_centre": {
        "crew": {"day0": 3, "ramp": 1, "cap": 11},
        "herd": {"SHEEP": 4, "COW": 4, "GOOSE": 2}, "herd_days": [2, 5, 8],
        "strawb": {"tiles": 16, "start": 3}, "wheat": {"tiles": 24, "start": 0, "pace": 4},
        "carrot": {"tiles": 0, "start": 0, "pace": 0},
        "land_days": [6, 11], "fertilise": False},
    "D2_egg_forward": {
        "crew": {"day0": 3, "ramp": 1, "cap": 11},
        "herd": {"GOOSE": 6, "SHEEP": 4, "COW": 2}, "herd_days": [2, 4, 6],
        "strawb": {"tiles": 0, "start": 0}, "wheat": {"tiles": 30, "start": 0, "pace": 5},
        "carrot": {"tiles": 0, "start": 0, "pace": 0},
        "land_days": [6, 11], "fertilise": False},
    "D3_timing_control": {
        "crew": {"day0": 3, "ramp": 1, "cap": 11},
        "herd": {"SHEEP": 4, "COW": 4, "GOOSE": 2}, "herd_days": [8, 11, 14],
        "strawb": {"tiles": 16, "start": 3}, "wheat": {"tiles": 24, "start": 0, "pace": 4},
        "carrot": {"tiles": 0, "start": 0, "pace": 0},
        "land_days": [6, 11], "fertilise": False},
}


def fib_cost(n_already_today):
    a, b = 1, 1
    for _ in range(n_already_today):
        a, b = b, a + b
    return a


def daily_hire_cost(crew):
    return sum(fib_cost(k) for k in range(crew))


def block_price(item, quantity):
    """Mean engine unit price for a single block of quantity sold from the resting inventory."""
    inventory = TOWN_DRAIN_MEDIAN and 10000
    total, filled = 0, 0
    for k in range(quantity):
        price = market_price(item, 10000 + k)
        if price <= 1:
            break
        total += price
        filled += 1
    return (total / filled if filled else 1.0), filled


def animal_products_by_day(herd, herd_days):
    """Production events per engine rule: base 1 plus one care bonus per standing day, at interval."""
    per_day = {}
    queue = []
    remaining = dict(herd)
    for day in herd_days:
        for kind in list(remaining):
            take = min(remaining[kind], 1)
            if take:
                queue.append({"kind": kind, "placed": day})
                remaining[kind] -= take
    for day in range(DAYS):
        live = [a for a in queue if a["placed"] <= day]
        produced = {}
        for animal in live:
            spec = ANIMALS[animal["kind"]]
            since_first = day - animal["placed"] - spec["first_yield_day"]
            if since_first < 0 or since_first % max(1, spec["interval"]):
                continue
            produced[spec["product"]] = produced.get(spec["product"], 0) + 2  # base 1 + care 1
        per_day[day] = (produced, len(live))
    return per_day


def compile_plan(name, family):
    cash = float(STARTING_MONEY)
    standing = {}
    harvest_units = {}
    orders = {day: [] for day in range(DAYS)}
    budgets = {}
    pool = {item: 0 for item in TOWN_DRAIN_MEDIAN}
    sell_left = dict(TOWN_DRAIN_MEDIAN)
    quadrants, capacity = 1, PLANTABLE_TILES_PER_QUADRANT
    wheat_need_days = DAYS
    animals_by_day = animal_products_by_day(family["herd"], family["herd_days"])
    remaining = {"WHEAT": family["wheat"]["tiles"], "CARROT": family["carrot"]["tiles"]}
    worst_cash, worst_day = cash, 0
    fertiliser_bank = 0.0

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

        plant_today = 0
        for crop in ("CARROT", "WHEAT"):
            spec = family["carrot"] if crop == "CARROT" else family["wheat"]
            if day < spec["start"] or remaining.get(crop, 0) <= 0:
                continue
            free = capacity - sum(standing.values()) - plant_today
            tiles = min(spec["pace"], remaining[crop], max(0, free))
            if tiles <= 0:
                continue
            orders[day].append(["BUY_SEED", crop, tiles])
            cash -= tiles * CROPS[crop]["seed"] * PRICE_MARGIN
            remaining[crop] -= tiles
            plant_today += tiles
            standing[crop] = standing.get(crop, 0) + tiles
            cd = CROPS[crop]
            events = [day + cd["first_yield_day"]] if not cd["ongoing"] else \
                [day + cd["first_yield_day"] + k * max(1, cd["interval"])
                 for k in range(cd["max_yield"])]
            for event in events:
                if event < DAYS:
                    harvest_units.setdefault(event, {})[crop] = \
                        harvest_units.get(event, {}).get(crop, 0) + tiles * (1 if cd["ongoing"] else min(cd["max_yield"], cd["first_yield_day"] + 1))

        strawb = family["strawb"]
        if strawb["tiles"] and day == strawb["start"]:
            free = capacity - sum(standing.values()) - plant_today
            tiles = min(strawb["tiles"], max(0, free))
            if tiles:
                orders[day].append(["BUY_SEED", "STRAWBERRY", tiles])
                cash -= tiles * CROPS["STRAWBERRY"]["seed"] * PRICE_MARGIN
                plant_today += tiles
                standing["STRAWBERRY"] = standing.get("STRAWBERRY", 0) + tiles
                cd = CROPS["STRAWBERRY"]
                for k in range(cd["max_yield"]):
                    event = day + cd["first_yield_day"] + k * cd["interval"]
                    if event < DAYS:
                        harvest_units.setdefault(event, {})["STRAWBERRY"] = \
                            harvest_units.get(event, {}).get("STRAWBERRY", 0) + tiles

        produced, flock = animals_by_day.get(day, ({}, 0))
        for item, units in produced.items():
            pool[item] += units
        for crop, units in harvest_units.get(day, {}).items():
            pool[crop] += units
            if crop != "WHEAT" and CROPS[crop]["ongoing"]:
                pass
            if crop == "WHEAT":
                pass
        # release non-ongoing tiles at their single event
        for crop, units in harvest_units.get(day, {}).items():
            if not CROPS[crop]["ongoing"]:
                per_tile = min(CROPS[crop]["max_yield"], CROPS[crop]["first_yield_day"] + 1)
                released = min(standing.get(crop, 0), units // max(1, per_tile))
                standing[crop] = max(0, standing.get(crop, 0) - released)

        feed_need = flock
        if pool["WHEAT"] < feed_need:
            short = feed_need - pool["WHEAT"]
            unit_price, _ = block_price("WHEAT", 10)
            orders[day].append(["BUY_PRODUCT", "WHEAT", short])
            cash -= short * unit_price * PRICE_MARGIN * 1.6
            pool["WHEAT"] += short
        pool["WHEAT"] -= feed_need

        for item in ("WOOL", "MILK", "EGG", "STRAWBERRY", "CARROT", "TOMATO", "MELON", "WHEAT"):
            allowance = TOWN_DRAIN_MEDIAN[item] // DAYS
            take = min(pool[item], allowance, sell_left[item])
            if take > 0:
                price, _ = block_price(item, max(1, take))
                orders[day].append(["SELL", item, int(take)])
                cash += take * price
                pool[item] -= take
                sell_left[item] -= take

        budgets[day] = {
            "PLANT": plant_today,
            "WATER": sum(standing.values()) + plant_today,
            "HARVEST": sum(1 for _ in harvest_units.get(day, {})),
            "FEED": flock, "CARE": flock, "COLLECT_FERTILIZER": 0,
            "FERTILIZE": 0,
            "BUILD_PASTURE": (4 if day in family["herd_days"] else 0),
            "BUILD_COOP": (1 if day == family["herd_days"][0] else 0),
            "PLACE": min(sum(family["herd"].values()), 3) if day in family["herd_days"] else 0,
            "PICKUP": flock,
        }
        for item in ("MILK", "EGG", "WOOL"):
            if pool[item] > 80:
                pool[item] = 80  # shed cap pressure: surplus decays rather than accumulates
        if cash < worst_cash:
            worst_cash, worst_day = cash, day

    orders_by_step = {}
    for day in range(DAYS):
        block = orders[day]
        for start in range(0, len(block), MAX_ORDERS_PER_STEP):
            orders_by_step[day * TURNS_PER_DAY + start // MAX_ORDERS_PER_STEP] = \
                block[start:start + MAX_ORDERS_PER_STEP]
    return {
        "plan_id": name, "family": name,
        "crops": {k: v for k, v in family.items() if k in ("wheat", "carrot", "strawb")},
        "crew": family["crew"], "herd": family["herd"], "land_days": family["land_days"],
        "fertiliser": "none",
        "orders_by_step": {str(s): b for s, b in sorted(orders_by_step.items())},
        "work_budget_by_day": {str(d): c for d, c in sorted(budgets.items())},
        "cash_walk": {"final_model_cash": round(cash, 1),
                      "worst_model_cash": round(worst_cash, 1), "worst_on_day": worst_day},
        "feasible": worst_cash >= 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    plans = [compile_plan(name, family) for name, family in FAMILIES.items()]
    record = {"schema_version": 1, "card": "CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920",
              "drain_medians": TOWN_DRAIN_MEDIAN, "plans": plans}
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(record, open(args.out, "w", encoding="utf-8"), indent=1)
    for plan in plans:
        print(plan["plan_id"], "feasible", plan["feasible"],
              "worst %.0f @d%d" % (plan["cash_walk"]["worst_model_cash"],
                                   plan["cash_walk"]["worst_on_day"]),
              "model final %.0f" % plan["cash_walk"]["final_model_cash"])


if __name__ == "__main__":
    main()
