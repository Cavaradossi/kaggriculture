"""Hire-hole examiner: 0909 tape with the observed opening wheat squeeze.

Not production. Not a vasujain7 program claim. UNVERIFIED examiner only.

Replay episode 107615409 stores the applied opening wheat on row 1
(observation.step == 1). Live 0909 emits that packet at step 0 as tape[0].
This wrapper replaces that packet wherever 0909 would submit it.
"""
from __future__ import annotations

import copy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PROD = ROOT / "main.py"
_NS = {"__file__": str(PROD), "__name__": "prod_0909"}
exec(compile(PROD.read_text(encoding="utf-8"), str(PROD), "exec"), _NS)

_base_agent = _NS["agent"]

OWN_OPENING_WHEAT = [
    ["BUY_PRODUCT", "WHEAT", 13],
    ["SELL", "WHEAT", 13],
    ["BUY_PRODUCT", "WHEAT", 13],
]
SQUEEZE_OPENING_WHEAT = [
    ["BUY_PRODUCT", "WHEAT", 13],
    ["BUY_PRODUCT", "WHEAT", 30],
    ["SELL", "WHEAT", 30],
]


def _as_orders(market):
    if not isinstance(market, list):
        return None
    out = []
    for order in market:
        if not isinstance(order, list):
            return None
        out.append(list(order))
    return out


def reset_sessions():
    _NS["_POLICY"] = None


def agent(observation, configuration=None):
    try:
        base = _base_agent(observation, configuration)
        orders = _as_orders(base.get("market") if isinstance(base, dict) else None)
        if orders == OWN_OPENING_WHEAT:
            action = copy.deepcopy(base)
            action["market"] = [list(order) for order in SQUEEZE_OPENING_WHEAT]
            return action
        return base
    except Exception:
        return _NS["_online_pass_fallback"](observation)
