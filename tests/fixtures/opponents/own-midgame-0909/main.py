"""Own midgame shed-pressure SELL on production 0909. Offline, not production.

Keeps 0909 units. After route step 144, if the shed is at least 90 units,
sell the projected shed. Not Guru overlay, not a tape factory.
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
ROUTE_STEP = _NS["ROUTE_STEP"]
SHED_PRESSURE = 90


def shed_units(view):
    return sum(max(0, int(qty or 0)) for qty in (view.shed or {}).values())


def pressure_sell(action, view):
    action = copy.deepcopy(action)
    stock = projected_shed(action, view)
    sells = [["SELL", item, stock[item]] for item in PRODUCTS if stock[item] > 0]
    sells.sort(key=lambda order: -int(view.prices.get(order[1], 0)) * order[2])
    action["market"] = sells[:MAX_ORDERS]
    return action


def reset_sessions():
    _NS["_POLICY"] = None


def agent(observation, configuration=None):
    try:
        base = _base_agent(observation, configuration)
        step = int(observation["step"])
        if step <= ROUTE_STEP or step >= LAST_STEP:
            return base
        view = FarmView(observation)
        if shed_units(view) >= SHED_PRESSURE:
            return pressure_sell(base, view)
        return base
    except Exception:
        return _NS["_online_pass_fallback"](observation)
