"""Frozen P3 overlay lookup. Online-safe. Does not import tools/.

Layer overlay_lookup defaults OFF. When OFF, this module is not on the
production hot path. When ON, apply the frozen 15-bucket table after
production+safety, days 8-14 hour 0, matching tools/overlay_distill_agent.py.
"""
from __future__ import annotations

import json
import os

from src.agent.constants import MAX_MARKET_ORDERS

TABLE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "params",
    "overlay_distill_table.json",
)

# P3 six macros only. Must not follow CHAMP_WIDE.
MACROS = (
    {"id": "prod", "sell": "inherit", "land": "inherit"},
    {"id": "force_sell", "sell": "dump_shed", "land": "inherit"},
    {"id": "hold_cash", "sell": "strip", "land": "inherit"},
    {"id": "buy_land", "sell": "inherit", "land": "force"},
    {"id": "dump_and_land", "sell": "dump_shed", "land": "force"},
    {"id": "strip_and_land", "sell": "strip", "land": "force"},
)
_SELLABLES = ("MELON", "STRAWBERRY", "MILK", "WOOL")
_TABLE = None
_STATE = {}


def reset_overlay_state():
    _STATE.clear()


def load_table(path=TABLE_PATH):
    global _TABLE
    if _TABLE is not None and path == TABLE_PATH:
        return _TABLE
    if not os.path.isfile(path):
        payload = {"table": {}, "default": "prod"}
    else:
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
    if path == TABLE_PATH:
        _TABLE = payload
    return payload


def table_hash(path=TABLE_PATH):
    import hashlib
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def features_from_obs(obs):
    if not isinstance(obs, dict):
        obs = {}
    try:
        seat = int(obs.get("player", 0) or 0)
    except (TypeError, ValueError):
        seat = 0
    farms = obs.get("farms") or []
    farm = farms[seat] if seat < len(farms) and isinstance(farms[seat], dict) else {}
    paid = max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1)
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
    sellable = 0
    for item in _SELLABLES:
        try:
            sellable += int(shed.get(item, 0) or 0)
        except (TypeError, ValueError):
            pass
    try:
        cash = float(farm.get("money", 0) or 0)
    except (TypeError, ValueError):
        cash = 0.0
    day = int(obs.get("day", 0) or 0)
    return {
        "day": day,
        "paid_land": int(paid),
        "cash_bucket": int(cash) // 5000,
        "sellable_bucket": int(sellable) // 10,
    }


def bucket_key(feat):
    return "%s|%s|%s|%s" % (
        int(feat.get("day", 0) or 0),
        int(feat.get("paid_land", 0) or 0),
        int(feat.get("cash_bucket", 0) or 0),
        int(feat.get("sellable_bucket", 0) or 0),
    )


def lookup_option(table, feat):
    rec = (table or {}).get(bucket_key(feat)) or {}
    oid = rec.get("option_id") if isinstance(rec, dict) else rec
    for option in MACROS:
        if option["id"] == oid:
            return dict(option)
    return dict(MACROS[0])


def overlay_market(action, option, observation):
    raw = action if isinstance(action, dict) else {}
    market = []
    for order in raw.get("market") or []:
        if isinstance(order, list):
            market.append(list(order))
    sell = (option or {}).get("sell") or "inherit"
    if sell == "strip":
        market = [o for o in market if not o or o[0] != "SELL"]
    elif sell == "dump_shed":
        private = {}
        if isinstance(observation, dict):
            private = observation.get("private") or {}
        shed = dict(private.get("shed") or {})
        have = {o[1] for o in market if len(o) >= 2 and o[0] == "SELL"}
        for item in _SELLABLES:
            n = int(shed.get(item, 0) or 0)
            if n > 0 and item not in have and len(market) < MAX_MARKET_ORDERS:
                market.append(["SELL", item, n])
    if (option or {}).get("land") == "force":
        if not any(o and o[0] == "BUY_LAND" for o in market):
            if len(market) < MAX_MARKET_ORDERS:
                market.append(["BUY_LAND"])
    out = dict(raw)
    out["market"] = market[:MAX_MARKET_ORDERS]
    if "farmer" not in out:
        out["farmer"] = ["PASS"]
    if "hands" not in out:
        out["hands"] = []
    return out


def option_from_obs(obs, path=TABLE_PATH):
    payload = load_table(path)
    table = payload.get("table") if isinstance(payload, dict) else {}
    return lookup_option(table, features_from_obs(obs))


def apply_overlay(action, observation, player=0):
    """Rewrite production market using the frozen table. Days 8-14 at hour 0."""
    obs = observation if isinstance(observation, dict) else {}
    try:
        day = int(obs.get("day", 0) or 0)
        hour = int(obs.get("hour", 0) or 0)
        seat = int(obs.get("player", player) or player)
    except (TypeError, ValueError):
        return action
    st = _STATE.setdefault(seat, {"option": dict(MACROS[0]), "day": -1})
    if hour == 0 and 8 <= day <= 14 and st["day"] != day:
        st["option"] = option_from_obs(obs)
        st["day"] = day
    return overlay_market(action, st["option"] or MACROS[0], obs)
