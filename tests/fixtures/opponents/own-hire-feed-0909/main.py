"""Farmer-only emergency FEED on production 0909. Offline fixture, not production.

Trigger uses the current observation only. After those cows are fed_today,
resume the 0909 farmer. Keeps 0909 market and hands.
"""
from __future__ import annotations

import copy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PROD = ROOT / "main.py"
_NS = {"__file__": str(PROD), "__name__": "prod_0909"}
exec(compile(PROD.read_text(encoding="utf-8"), str(PROD), "exec"), _NS)

_base_agent = _NS["agent"]
FarmView = _NS["FarmView"]


def step_toward(pos, target):
    dx = int(target[0]) - int(pos[0])
    dy = int(target[1]) - int(pos[1])
    if dx == 0 and dy == 0:
        return ["PASS"]
    if abs(dx) >= abs(dy):
        return ["EAST"] if dx > 0 else ["WEST"]
    return ["SOUTH"] if dy > 0 else ["NORTH"]


def wheat_qty(inv):
    if not isinstance(inv, dict):
        return 0
    try:
        return max(0, int(inv.get("WHEAT") or 0))
    except (TypeError, ValueError):
        return 0


def unfed_cows(view):
    cows = []
    for y, row in enumerate(view.tiles or []):
        for x, tile in enumerate(row or []):
            if not isinstance(tile, dict) or tile.get("animal") != "COW":
                continue
            try:
                consecutive = int(tile.get("consecutive_unfed") or 0)
            except (TypeError, ValueError):
                consecutive = 0
            if consecutive >= 1 and not tile.get("fed_today"):
                cows.append((int(x), int(y)))
    return cows


def shed_access(view):
    n = len(view.tiles or [])
    center = n // 2
    return [(x, y) for x in (center - 1, center) for y in (center - 1, center)]


def farmer_op(action):
    cmd = action.get("farmer") if isinstance(action, dict) else None
    if isinstance(cmd, list) and cmd:
        return str(cmd[0])
    return "PASS"


def trigger_hire_feed(observation, base_action):
    if not isinstance(observation, dict):
        return False
    try:
        player = int(observation.get("player") or 0)
        farms = observation.get("farms") or []
        farm = farms[player]
    except (TypeError, ValueError, IndexError):
        return False
    if not isinstance(farm, dict):
        return False
    hands = farm.get("hands") or []
    if not isinstance(hands, list) or len(hands) != 0:
        return False
    try:
        view = FarmView(observation)
    except Exception:
        return False
    cows = unfed_cows(view)
    if not cows:
        return False
    pos = view.positions[0] if view.positions else None
    if not pos:
        return False
    pos = (int(pos[0]), int(pos[1]))
    backpack = wheat_qty(view.inventory(0))
    shed = wheat_qty(view.shed)
    if backpack <= 0 and shed <= 0:
        return False
    on_cow = pos in cows
    if farmer_op(base_action) != "PASS" and not on_cow:
        return False
    if backpack > 0:
        return True
    if view.beside_shed(pos):
        return True
    return bool(shed_access(view))


def emergency_farmer(view):
    cows = unfed_cows(view)
    if not cows:
        return ["PASS"]
    pos = view.positions[0] if view.positions else (0, 0)
    pos = (int(pos[0]), int(pos[1]))
    backpack = wheat_qty(view.inventory(0))
    shed = wheat_qty(view.shed)
    if pos in cows and backpack > 0:
        return ["FEED"]
    if backpack <= 0 and shed > 0 and view.beside_shed(pos):
        return ["PICKUP", "WHEAT"]
    if backpack > 0:
        target = min(cows, key=lambda cow: abs(cow[0] - pos[0]) + abs(cow[1] - pos[1]))
        return step_toward(pos, target)
    if shed > 0:
        access = shed_access(view)
        target = min(access, key=lambda tile: abs(tile[0] - pos[0]) + abs(tile[1] - pos[1]))
        if target == pos:
            return ["PICKUP", "WHEAT"]
        return step_toward(pos, target)
    return ["PASS"]


def reset_sessions():
    _NS["_POLICY"] = None


def agent(observation, configuration=None):
    try:
        base = _base_agent(observation, configuration)
        if not trigger_hire_feed(observation, base):
            return base
        view = FarmView(observation)
        action = copy.deepcopy(base) if isinstance(base, dict) else {
            "farmer": ["PASS"], "hands": [], "market": [],
        }
        action["farmer"] = emergency_farmer(view)
        return action
    except Exception:
        return _NS["_online_pass_fallback"](observation)
