"""Offline scripted opponent archetypes for closed-loop matrix tests.

These bots are deterministic, non-learning pressure fixtures. They are not
submission code and are intentionally simple: the goal is to expose candidate
policies to replay-derived market/capital shapes before strategy work starts.
"""
from __future__ import annotations

from src.agent.contracts import empty_action
from src.agent.policy import agent as production_agent


ARCHETYPES = {
    "melon_front_run": {
        "description": "Plant MELON early and sell visible MELON aggressively around day9-12.",
        "crop": "MELON",
        "seed_target": 16,
        "hire_target": 5,
        "sell": ("MELON", 10, 9, 14),
        "land_target": 1,
    },
    "melon_pressure_probe": {
        "description": "Production-derived MELON pressure fixture with extra early MELON seed pressure and day9-12 sell pressure.",
        "crop": "MELON",
        "seed_target": 32,
        "hire_target": 6,
        "sell": ("MELON", 16, 9, 14),
        "land_target": 2,
        "seed_pressure": ("MELON", 32, 0, 7),
    },
    "fertilizer_wheat_dump": {
        "description": "Create shallow commodity pressure with WHEAT production plus FERTILIZER/WHEAT churn.",
        "crop": "WHEAT",
        "seed_target": 24,
        "hire_target": 4,
        "sell": ("WHEAT", 10, 2, 29),
        "dump_products": ("FERTILIZER", "WHEAT"),
        "land_target": 1,
    },
    "early_land2_capital": {
        "description": "Spend initial capital on two paid land unlocks, then fill space with WHEAT.",
        "crop": "WHEAT",
        "seed_target": 32,
        "hire_target": 3,
        "sell": ("WHEAT", 10, 4, 29),
        "land_target": 3,
    },
    "top_tier_cow_sheep_profile": {
        "description": "Bias toward a top-tier-like 10 COW / 4 SHEEP pasture profile.",
        "crop": "WHEAT",
        "seed_target": 20,
        "hire_target": 5,
        "sell": ("MILK", 10, 8, 29),
        "animal_targets": {"COW": 10, "SHEEP": 4},
        "land_target": 2,
    },
}


def available_archetypes():
    return tuple(sorted(ARCHETYPES))


def make_scripted_opponent(name):
    if name not in ARCHETYPES:
        raise ValueError("unknown scripted opponent %s" % name)
    spec = ARCHETYPES[name]

    def agent(observation, configuration):
        return scripted_action(observation, configuration, spec)

    agent.__name__ = "scripted_%s" % name
    return agent


def scripted_action(observation, configuration, spec):
    try:
        base = production_agent(observation, configuration)
        return _apply_archetype_pressure(base, observation, spec)
    except Exception:
        return empty_action()


def _apply_archetype_pressure(base, observation, spec):
    action = {
        "farmer": list((base or {}).get("farmer") or ["PASS"]),
        "hands": [list(item) for item in ((base or {}).get("hands") or [])],
        "market": [list(item) for item in ((base or {}).get("market") or [])],
    }
    player = int(observation.get("player", 0) or 0)
    farms = observation.get("farms") or []
    farm = farms[player] if player < len(farms) and isinstance(farms[player], dict) else {}
    private = observation.get("private") if isinstance(observation.get("private"), dict) else {}
    shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
    day = int(observation.get("day", 0) or 0)
    market = action["market"]
    # Archetype pressure commands are collected separately and PREPENDED so the
    # 10-slot market cap does not clobber them. The previous bug appended them
    # after production's full 10-slot list and truncated them away, which made
    # every archetype collapse to identical production play (no opponent spread).
    pressure = []
    _force_land_pressure(pressure, farm, spec)
    _force_seed_pressure(pressure, observation, spec)
    _force_animal_profile(pressure, farm, shed, spec)
    _force_dump_pressure(pressure, spec)
    _force_sell_pressure(pressure, shed, spec, day)
    action["market"] = (pressure + market)[:10]
    return action


def _force_land_pressure(market, farm, spec):
    target = int(spec.get("land_target", 0) or 0)
    unlocked = len(farm.get("unlocked_quadrants") or ["NW"])
    price = 1000 if unlocked == 1 else 2000 if unlocked == 2 else 4000
    money = float(farm.get("money", 0) or 0)
    if target and unlocked < target and money >= price + 300:
        market.append(["BUY_LAND"])


def _force_seed_pressure(market, observation, spec):
    product, target, start_day, end_day = spec.get("seed_pressure", (None, 0, 0, -1))
    if not product or target <= 0:
        return
    day = int(observation.get("day", 0) or 0)
    if day < start_day or day > end_day:
        return
    private = observation.get("private") if isinstance(observation.get("private"), dict) else {}
    seeds = private.get("seeds") if isinstance(private.get("seeds"), dict) else {}
    owned = int(seeds.get(product, 0) or 0)
    if owned < int(target):
        market.append(["BUY_SEED", product, min(8, int(target) - owned)])


def _force_animal_profile(market, farm, shed, spec):
    targets = spec.get("animal_targets") or {}
    if not targets:
        return
    money = float(farm.get("money", 0) or 0)
    for animal in ("COW", "SHEEP"):
        target = int(targets.get(animal, 0) or 0)
        current = _animal_count(farm, animal) + int(shed.get(animal, 0) or 0)
        cost = 400 if animal == "COW" else 500
        if current < target and money >= cost + 500:
            qty = min(2, target - current, int((money - 500) // cost))
            if qty > 0:
                market.append(["BUY_ANIMAL", animal, qty])
                money -= qty * cost


def _force_dump_pressure(market, spec):
    for product in reversed(spec.get("dump_products") or ()):
        qty = 4 if product == "FERTILIZER" else 8
        market.append(["SELL", product, qty])


def _force_sell_pressure(market, shed, spec, day):
    product, qty, start_day, end_day = spec.get("sell", ("WHEAT", 0, 0, 29))
    sellable = int(shed.get(product, 0) or 0)
    if start_day <= day <= end_day and sellable > 0:
        market.insert(0, ["SELL", product, min(qty, sellable)])


def _animal_count(farm, animal):
    return sum(
        1
        for row in farm.get("tiles") or []
        for tile in row
        if isinstance(tile, dict) and tile.get("animal") == animal
    )
