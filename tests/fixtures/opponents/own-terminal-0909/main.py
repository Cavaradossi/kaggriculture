"""Own last-day harvest/haul/sell suffix on production 0909. Offline, not production.

Keeps the 0909 prefix through step 695. From step 696, greedy HARVEST then
haul to shed then SELL. Not Market-Smart 256-sim, not seven-turn search.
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
projected_shed = _NS["projected_shed"]
PRODUCTS = _NS["PRODUCTS"]
MAX_ORDERS = _NS["MAX_ORDERS"]
LAST_STEP = _NS["LAST_STEP"]
LAST_DAY_START = 696
SELL_START = 712


def last_day_sell(action, view):
    action = copy.deepcopy(action)
    stock = projected_shed(action, view)
    sells = [["SELL", item, stock[item]] for item in PRODUCTS if stock[item] > 0]
    sells.sort(key=lambda order: -int(view.prices.get(order[1], 0)) * order[2])
    action["market"] = sells[:MAX_ORDERS]
    return action


def yield_units(tile):
    if not isinstance(tile, dict):
        return 0
    try:
        return max(0, int(tile.get("yield_units") or 0))
    except (TypeError, ValueError):
        return 0


def inventory_count(inv):
    if not isinstance(inv, dict):
        return 0
    total = 0
    for qty in inv.values():
        try:
            total += max(0, int(qty or 0))
        except (TypeError, ValueError):
            continue
    return total


def step_toward(pos, target):
    dx = int(target[0]) - int(pos[0])
    dy = int(target[1]) - int(pos[1])
    if dx == 0 and dy == 0:
        return ["PASS"]
    if abs(dx) >= abs(dy):
        return ["EAST"] if dx > 0 else ["WEST"]
    return ["SOUTH"] if dy > 0 else ["NORTH"]


def tile_at(view, pos):
    tiles = view.tiles
    x, y = int(pos[0]), int(pos[1])
    if y < 0 or y >= len(tiles) or x < 0 or x >= len(tiles[y]):
        return None
    return tiles[y][x]


def shed_access(view):
    n = len(view.tiles or [])
    center = n // 2
    return [(x, y) for x in (center - 1, center) for y in (center - 1, center)]


def harvest_haul(action, view, step):
    """Greedy last-day HARVEST / haul. Keep 0909 when no finishable chain."""
    action = copy.deepcopy(action)
    turns_left = LAST_STEP - int(step)
    workers = [list(action.get("farmer") or ["PASS"])]
    workers.extend(list(cmd) for cmd in (action.get("hands") or []))
    access = shed_access(view)
    harvestable = []
    for y, row in enumerate(view.tiles or []):
        for x, tile in enumerate(row or []):
            if yield_units(tile) > 0:
                harvestable.append((x, y))
    claimed = set()
    out = []
    n_units = max(len(workers), len(view.positions))
    for worker in range(n_units):
        pos = tuple(view.positions[worker]) if worker < len(view.positions) else (0, 0)
        base_cmd = workers[worker] if worker < len(workers) else ["PASS"]
        carried = inventory_count(view.inventory(worker))
        if carried > 0:
            if view.beside_shed(pos):
                out.append(["DROP"])
            elif turns_left >= 1 and access:
                target = min(access, key=lambda tile: abs(pos[0] - tile[0]) + abs(pos[1] - tile[1]))
                out.append(step_toward(pos, target))
            else:
                out.append(base_cmd)
            continue
        if yield_units(tile_at(view, pos)) > 0:
            out.append(["HARVEST"])
            claimed.add(pos)
            continue
        best = None
        best_cost = None
        for hx, hy in harvestable:
            if (hx, hy) in claimed or not access:
                continue
            shed = min(access, key=lambda tile: abs(hx - tile[0]) + abs(hy - tile[1]))
            cost = (abs(pos[0] - hx) + abs(pos[1] - hy) + 1
                    + abs(hx - shed[0]) + abs(hy - shed[1]) + 2)
            if cost <= turns_left and (best_cost is None or cost < best_cost):
                best = (hx, hy)
                best_cost = cost
        if best is not None:
            claimed.add(best)
            out.append(step_toward(pos, best))
            continue
        out.append(base_cmd)
    if out:
        action["farmer"] = out[0]
        action["hands"] = out[1:]
    return action


def reset_sessions():
    _NS["_POLICY"] = None


def agent(observation, configuration=None):
    try:
        base = _base_agent(observation, configuration)
        step = int(observation["step"])
        if LAST_DAY_START <= step < LAST_STEP:
            view = FarmView(observation)
            base = harvest_haul(base, view, step)
            if SELL_START <= step:
                base = last_day_sell(base, view)
        return base
    except Exception:
        return _NS["_online_pass_fallback"](observation)
