"""Playable teacher agent for closed-loop oracle attempts.

Offline import only. ``policy.py`` must not import this module.
Uses engine-faithful micro rules (plant-day water, shed SELL, fib hire cap)
without the staged_cap2 timetable.
"""
from __future__ import annotations

from src.agent.l0_starter import agent as l0_agent
from tools.micro_teacher import hire_cost, option_scores


def agent(observation, configuration):
    """L0 carrot loop plus day-option telemetry (no production planner).

    This is a *search-free* stand-in for the future day compiler. It is not
    claimed to beat production on 720 until CHAMP-P2 records oracle_gap.
    """
    action = l0_agent(observation, configuration)
    obs = observation if isinstance(observation, dict) else {}
    player = int(obs.get("player", 0) or 0)
    farms = obs.get("farms") or []
    farm = farms[player] if player < len(farms) else {}
    opp = farms[1 - player] if len(farms) > 1 else {}
    private = obs.get("private") or {}
    shed = private.get("shed") or {}
    snapshot = {
        "cash": farm.get("money", 0),
        "paid_land": max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1),
        "shed_used": sum(int(v or 0) for v in shed.values()),
        "crew": len(farm.get("hands") or []),
        "day": obs.get("day", 0),
    }
    scores = option_scores(snapshot, opp.get("money", 0) or 0)
    # Cap same-day hires if the option is maintain and we cannot afford fib.
    market = list(action.get("market") or [])
    hires = [row for row in market if row and row[0] == "HIRE"]
    rest = [row for row in market if not (row and row[0] == "HIRE")]
    money = float(farm.get("money", 0) or 0)
    kept = []
    already = int(farm.get("hires_today", 0) or 0)
    for row in hires:
        cost = hire_cost(already)
        if money >= cost:
            kept.append(row)
            money -= cost
            already += 1
        else:
            break
    if scores["winner"] == "liquidate":
        for item, n in shed.items():
            n = int(n or 0)
            if n > 0:
                rest = [["SELL", item, n]] + rest
                break
    action = dict(action)
    action["market"] = kept + rest
    return action
