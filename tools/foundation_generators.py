"""Named legal generators. Production policy is not imported.

Each generator is a closed-loop scripted agent. Distinctness is proven by
action hash plus cash path, not by the name string.
"""
from __future__ import annotations

import random

_PASS = {"farmer": ["PASS"], "hands": [], "market": []}
GENERATORS = (
    "random_legal",
    "crop_heavy",
    "animal_heavy",
    "early_land",
    "cash_conservative",
    "early_sell",
    "withhold",
)


def _obs(observation):
    return observation if isinstance(observation, dict) else {}


def _farm(obs):
    player = int(obs.get("player", 0) or 0)
    farms = obs.get("farms") or []
    return farms[player] if player < len(farms) and isinstance(farms[player], dict) else {}


def _private(obs):
    p = obs.get("private")
    return p if isinstance(p, dict) else {}


def _tile_at(farm):
    farmer = farm.get("farmer") or [0, 0]
    fx, fy = int(farmer[0]), int(farmer[1])
    tiles = farm.get("tiles") or []
    if 0 <= fy < len(tiles) and 0 <= fx < len(tiles[fy]):
        return tiles[fy][fx], fx, fy
    return None, fx, fy


def pass_agent(_observation, _configuration):
    return dict(_PASS)


def random_legal(observation, configuration):
    obs = _obs(observation)
    farm = _farm(obs)
    seed = int(obs.get("step", 0) or 0) ^ (int(obs.get("player", 0) or 0) * 1009)
    rng = random.Random(seed)
    money = float(farm.get("money", 0) or 0)
    tile, fx, fy = _tile_at(farm)
    market = []
    if money >= 10 and rng.random() < 0.4:
        market.append(["BUY_SEED", "WHEAT", 1])
    farmer = ["PASS"]
    if tile is None:
        seeds = _private(obs).get("seeds") or {}
        if int(seeds.get("WHEAT", 0) or 0) > 0:
            farmer = ["PLANT", "WHEAT"]
        else:
            farmer = ["MOVE", rng.choice(["NORTH", "SOUTH", "EAST", "WEST"])]
    elif isinstance(tile, dict) and tile.get("kind") == "PLANT":
        farmer = ["WATER"] if rng.random() < 0.7 else ["PASS"]
    else:
        farmer = ["MOVE", rng.choice(["NORTH", "SOUTH", "EAST", "WEST"])]
    return {"farmer": farmer, "hands": [], "market": market}


def crop_heavy(observation, configuration):
    obs = _obs(observation)
    farm = _farm(obs)
    private = _private(obs)
    shed = private.get("shed") or {}
    seeds = private.get("seeds") or {}
    money = float(farm.get("money", 0) or 0)
    market = []
    wheat = int(shed.get("WHEAT", 0) or 0)
    if wheat > 0:
        market.append(["SELL", "WHEAT", wheat])
    if int(seeds.get("WHEAT", 0) or 0) < 8 and money >= 10:
        market.append(["BUY_SEED", "WHEAT", min(8, max(1, int(money // 10)))])
    tile, _, _ = _tile_at(farm)
    if tile is None and int(seeds.get("WHEAT", 0) or 0) > 0:
        return {"farmer": ["PLANT", "WHEAT"], "hands": [], "market": market}
    if isinstance(tile, dict) and tile.get("kind") == "PLANT":
        if not tile.get("watered_today"):
            return {"farmer": ["WATER"], "hands": [], "market": market}
        if int(tile.get("yield_units", 0) or 0) > 0:
            return {"farmer": ["HARVEST"], "hands": [], "market": market}
    return {"farmer": ["PASS"], "hands": [], "market": market}


def animal_heavy(observation, configuration):
    obs = _obs(observation)
    farm = _farm(obs)
    private = _private(obs)
    money = float(farm.get("money", 0) or 0)
    market = []
    if money >= 300:
        market.append(["BUY_ANIMAL", "GOOSE", 1])
    if money >= 80:
        market.append(["BUY_PRODUCT", "WHEAT", 3])
    tile, _, _ = _tile_at(farm)
    if isinstance(tile, dict) and tile.get("animal"):
        if not tile.get("fed_today"):
            inv = (private.get("inventories") or [{}])
            hand0 = inv[0] if inv else {}
            if int((hand0 or {}).get("WHEAT", 0) or 0) > 0:
                return {"farmer": ["FEED"], "hands": [], "market": market}
            return {"farmer": ["PASS"], "hands": [], "market": market}
    return {"farmer": ["PASS"], "hands": [], "market": market}


def early_land(observation, configuration):
    obs = _obs(observation)
    farm = _farm(obs)
    money = float(farm.get("money", 0) or 0)
    paid = max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1)
    market = []
    if paid < 1 and money >= 1000:
        market.append(["BUY_LAND"])
    elif paid < 2 and money >= 2000:
        market.append(["BUY_LAND"])
    if money >= 50:
        market.append(["BUY_SEED", "WHEAT", 2])
    tile, _, _ = _tile_at(farm)
    if tile is None:
        seeds = _private(obs).get("seeds") or {}
        if int(seeds.get("WHEAT", 0) or 0) > 0:
            return {"farmer": ["PLANT", "WHEAT"], "hands": [], "market": market}
    if isinstance(tile, dict) and tile.get("kind") == "PLANT" and not tile.get("watered_today"):
        return {"farmer": ["WATER"], "hands": [], "market": market}
    return {"farmer": ["PASS"], "hands": [], "market": market}


def cash_conservative(observation, configuration):
    obs = _obs(observation)
    farm = _farm(obs)
    money = float(farm.get("money", 0) or 0)
    market = []
    if money >= 2000:
        market.append(["BUY_SEED", "WHEAT", 1])
    return {"farmer": ["PASS"], "hands": [], "market": market}


def early_sell(observation, configuration):
    obs = _obs(observation)
    private = _private(obs)
    shed = private.get("shed") or {}
    farm = _farm(obs)
    money = float(farm.get("money", 0) or 0)
    market = []
    for item in ("WHEAT", "MELON", "STRAWBERRY", "MILK", "WOOL", "EGG", "CARROT"):
        n = int(shed.get(item, 0) or 0)
        if n > 0:
            market.append(["SELL", item, n])
    if money >= 20:
        market.append(["BUY_SEED", "CARROT", 1])
    act = crop_heavy(observation, configuration)
    extra = [o for o in (act.get("market") or []) if o and o[0] != "SELL"]
    act["market"] = (market + extra)[:10]
    return act


def withhold(observation, configuration):
    act = crop_heavy(observation, configuration)
    act["market"] = [o for o in (act.get("market") or []) if o and o[0] != "SELL"]
    # Keep planting; never liquidate. Distinct from crop_heavy once shed wheat > 0.
    return act


AGENTS = {
    "random_legal": random_legal,
    "crop_heavy": crop_heavy,
    "animal_heavy": animal_heavy,
    "early_land": early_land,
    "cash_conservative": cash_conservative,
    "early_sell": early_sell,
    "withhold": withhold,
    "pass": pass_agent,
}


def get_agent(name):
    if name not in AGENTS:
        raise KeyError(name)
    return AGENTS[name]
