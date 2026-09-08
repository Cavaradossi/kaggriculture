"""L0 baseline agent: faithful re-implementation of the official kaggriculture starter_agent (carrot loop).

This is the frozen reference baseline for E2 (BLUEPRINT: "implement and freeze L0/L1"). It
deliberately bypasses the L1 pipeline (planner/scheduler/market_planner) so E3+
competition regressions compare against a stable, dependency-free baseline. Select
it by importing ``src.agent.starter_policy.agent`` in local tests. The
submission entry ``main.py`` always binds L1 and does not read env.
"""
from src.agent.state_parser import GameState
from src.agent.safety_layer import sanitize
from src.agent.constants import CROPS


def agent(observation, configuration):
    state = GameState(observation)
    farm = state.farm
    farmer_pos = farm.get("farmer")

    # Defensive: if farmer position is missing/unusable, fall back to a safe PASS.
    if not isinstance(farmer_pos, (list, tuple)) or len(farmer_pos) < 2:
        return sanitize({"farmer": ["PASS"], "hands": [], "market": []}, state)

    fx, fy = int(farmer_pos[0]), int(farmer_pos[1])
    tile = state.tile(fx, fy)
    day = state.day

    seeds = state.seeds()
    shed = state.shed()
    market = []

    # Day 0 (step < 24): buy 12 carrot seeds + hire 3 workers (official starter).
    if state.step < 24:
        if int(seeds.get("CARROT", 0)) == 0:
            market = [["BUY_SEED", "CARROT", 4], ["BUY_SEED", "CARROT", 4],
                      ["BUY_SEED", "CARROT", 4], ["HIRE"], ["HIRE"], ["HIRE"]]
        else:
            market = [["HIRE"], ["HIRE"], ["HIRE"]]
        return sanitize({"farmer": ["PASS"], "hands": [], "market": market}, state)

    # If we have no carrot seeds, buy one.
    if int(seeds.get("CARROT", 0)) == 0:
        if state.money() >= CROPS["CARROT"]["seed"]:
            return sanitize({"farmer": ["PASS"], "hands": [], "market": [["BUY_SEED", "CARROT", 1]]}, state)

    # Plant on an empty tile while carrying a carrot seed.
    if tile is None and int(seeds.get("CARROT", 0)) > 0:
        return sanitize({"farmer": ["PLANT", "CARROT"], "hands": [], "market": []}, state)

    # Water / harvest the plant under the farmer.
    if isinstance(tile, dict) and tile.get("kind") == "PLANT" and tile.get("crop") == "CARROT":
        if not tile.get("watered_today", False):
            return sanitize({"farmer": ["WATER"], "hands": [], "market": []}, state)
        if tile.get("planted_day", 0) + CROPS["CARROT"]["max_yield_day"] <= day:
            return sanitize({"farmer": ["HARVEST"], "hands": [], "market": []}, state)

    # Sell carrots sitting in the shed.
    carrot_in_shed = int(shed.get("CARROT", 0))
    if carrot_in_shed > 0:
        return sanitize({"farmer": ["PASS"], "hands": [], "market": [["SELL", "CARROT", carrot_in_shed]]}, state)

    # Otherwise idle this turn.
    return sanitize({"farmer": ["PASS"], "hands": [], "market": []}, state)
