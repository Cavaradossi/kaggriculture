"""Independent (non-production) opponents for the championship evaluator.

These agents must not import ``src.agent.policy`` or ``planner_day``. They exist
so trace-hash distinctness cannot be satisfied by wrapping production.
"""
from __future__ import annotations


def pass_agent(observation, configuration):
    return {"farmer": ["PASS"], "hands": [], "market": []}


def wheat_glut_agent(observation, configuration):
    """Dump wheat whenever shed has it; otherwise plant/water wheat.

    Deliberately a different family from fertilizer-bootstrap + staged_cap2.
    """
    obs = observation if isinstance(observation, dict) else {}
    player = int(obs.get("player", 0) or 0)
    farms = obs.get("farms") or []
    farm = farms[player] if player < len(farms) else {}
    private = obs.get("private") or {}
    shed = private.get("shed") or {}
    seeds = private.get("seeds") or {}
    wheat_shed = int(shed.get("WHEAT", 0) or 0)
    if wheat_shed > 0:
        return {
            "farmer": ["PASS"],
            "hands": [],
            "market": [["SELL", "WHEAT", wheat_shed]],
        }

    farmer = farm.get("farmer") or [0, 0]
    fx, fy = int(farmer[0]), int(farmer[1])
    tiles = farm.get("tiles") or []
    tile = None
    if fy < len(tiles) and fx < len(tiles[fy]):
        tile = tiles[fy][fx]

    wheat_seed = int(seeds.get("WHEAT", 0) or 0)
    money = float(farm.get("money", 0) or 0)
    if wheat_seed <= 0 and money >= 10:
        return {
            "farmer": ["PASS"],
            "hands": [],
            "market": [["BUY_SEED", "WHEAT", 1]],
        }
    if tile is None and wheat_seed > 0:
        return {"farmer": ["PLANT", "WHEAT"], "hands": [], "market": []}
    if isinstance(tile, dict) and tile.get("kind") == "PLANT" and tile.get("crop") == "WHEAT":
        if not tile.get("watered_today", False):
            return {"farmer": ["WATER"], "hands": [], "market": []}
        day = int(obs.get("day", 0) or 0)
        planted = int(tile.get("planted_day", 0) or 0)
        if planted + 4 <= day and int(tile.get("yield_units", 0) or 0) > 0:
            return {"farmer": ["HARVEST"], "hands": [], "market": []}
    return {"farmer": ["PASS"], "hands": [], "market": []}
