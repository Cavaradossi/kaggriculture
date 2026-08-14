"""Day-start resource-constrained rolling-horizon beam (default OFF).

This is not a named-macro scorer. Each node stores an explicit farm snapshot,
joint options mutate land/crew/herd/cohort/reserve/liquidate together, infeasible
children are pruned, dominated (day,land,crew,herd,cohort,shops) nodes are
dropped, and the surviving leaf's terminal value selects the action.
"""
import hashlib
import time

from src.agent.constants import (
    HANDS_PER_DAY, LAND_PRICES, TILES_PER_ACTOR, TILES_PER_QUADRANT,
    cumulative_hire_cost, hire_cost,
)
from src.agent.strategy import is_enabled, params as layer_params, L_CAPITAL_PLANNER_V2

SEASON_DAYS = 30
_MODEL_HASH = None
_LAST_STATS = {
    "expanded": 0, "feas_pruned": 0, "dom_pruned": 0,
    "horizon": 0, "beam_width": 0, "fallback": "layer_off",
    "elapsed_ms": 0.0, "model_hash": None,
}


def model_hash():
    global _MODEL_HASH
    if _MODEL_HASH is None:
        path = __file__
        with open(path, "rb") as fh:
            _MODEL_HASH = hashlib.sha256(fh.read()).hexdigest()
    return _MODEL_HASH


def reload_model():
    """Every model change must call this; tests prove the hash identity flips."""
    global _MODEL_HASH
    _MODEL_HASH = None
    return model_hash()


def last_stats():
    return dict(_LAST_STATS)


def _i(x, default=0):
    try:
        return int(x)
    except (TypeError, ValueError):
        return default


def _f(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def snapshot(state):
    farm = getattr(state, "farm", {}) or {}
    unlocked = list(farm.get("unlocked_quadrants", ["NW"]) or ["NW"])
    land = max(0, len(unlocked) - 1)
    crew = 1 + _i(state.hand_count() if hasattr(state, "hand_count") else 0)
    herd = 0
    dying = 0
    planted = 0
    wheat = melon = straw = other = 0
    if hasattr(state, "animal_structures"):
        for _x, _y, tile in state.animal_structures():
            if isinstance(tile, dict) and tile.get("animal"):
                herd += 1
                if not tile.get("fed_today", False) or not tile.get("cared_today", False):
                    dying += 1
    for row in farm.get("tiles", []) or []:
        for tile in row:
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            planted += 1
            crop = tile.get("crop")
            if crop == "WHEAT":
                wheat += 1
            elif crop == "MELON":
                melon += 1
            elif crop == "STRAWBERRY":
                straw += 1
            else:
                other += 1
            if _i(tile.get("consecutive_unwatered", 0)) >= 1:
                dying += 1
    shed = state.shed() if hasattr(state, "shed") else {}
    seeds = state.seeds() if hasattr(state, "seeds") else {}
    town = getattr(state, "town", {}) or {}
    shops = _i(town.get("unlocked_shops", 0) or len(town.get("shops", []) or []))
    prices = (getattr(state, "market", {}) or {}).get("prices", {}) or {}
    return {
        "day": _i(getattr(state, "day", 0)),
        "cash": _f(state.money() if hasattr(state, "money") else 0.0),
        "land": land,
        "crew": max(1, crew),
        "herd": herd,
        "wheat": wheat,
        "melon": melon,
        "straw": straw,
        "other": other,
        "planted": planted,
        "backlog": dying,
        "shops": shops,
        "shed_units": sum(_i(v) for v in (shed or {}).values()),
        "seed_units": sum(_i(v) for v in (seeds or {}).values()),
        "pw": _f(prices.get("WHEAT", 10.0), 10.0),
        "pm": _f(prices.get("MELON", 20.0), 20.0),
        "ps": _f(prices.get("STRAWBERRY", 40.0), 40.0),
    }


def _options(node, production_land_cap):
    """Joint discrete actions. Caps are not raised above the production plan."""
    out = []
    land_choices = (0,)
    if node["land"] < production_land_cap and node["land"] < len(LAND_PRICES):
        land_choices = (0, 1)
    crew_choices = (0, 1)
    if node["backlog"] >= node["crew"]:
        crew_choices = (0, 1, 2)
    herd_choices = (0, 2) if node["day"] < 24 else (0, -2, 2)
    cohorts = ("keep", "wheat", "berry", "liquidate")
    reserves = (0.0, 800.0, 2000.0)
    for dl in land_choices:
        for dc in crew_choices:
            for dh in herd_choices:
                for coh in cohorts:
                    for res in reserves:
                        out.append((dl, dc, dh, coh, res))
    return out


def _transition(node, option, production_land_cap):
    dl, dc, dh, coh, res = option
    nxt = dict(node)
    nxt["day"] = node["day"] + 1
    cash = node["cash"]
    land = node["land"]
    crew = node["crew"]
    herd = node["herd"]
    wheat, melon, straw, other = node["wheat"], node["melon"], node["straw"], node["other"]

    if dl:
        if land >= production_land_cap or land >= len(LAND_PRICES):
            return None
        price = LAND_PRICES[land]
        if cash - price < res:
            return None
        cash -= price
        land += 1
    if dc:
        already = max(0, crew - 1)
        extra_cost = 0
        for k in range(dc):
            extra_cost += hire_cost(already + k)
        if cash - extra_cost < res:
            return None
        cash -= extra_cost
        crew = min(1 + HANDS_PER_DAY, crew + dc)
    if dh > 0:
        room = max(0, (land + 1) * TILES_PER_QUADRANT - node["planted"] - herd)
        grow = min(dh, room)
        cost = grow * 100
        if cash - cost < res:
            grow = 0
        else:
            cash -= cost
        herd += grow
    elif dh < 0:
        herd = max(0, herd + dh)

    # Cohort reallocates existing counts; does not lift production caps.
    if coh == "wheat":
        shift = min(6, melon)
        melon -= shift
        wheat += shift
    elif coh == "berry":
        shift = min(6, melon)
        melon -= shift
        straw += shift
    elif coh == "liquidate":
        wheat = max(0, wheat - 4)
        melon = max(0, melon - 4)

    planted = wheat + melon + straw + other
    cap_alive = crew * TILES_PER_ACTOR
    backlog = max(0, planted + herd - cap_alive)
    if coh == "liquidate":
        backlog = max(0, backlog - 4)

    daily = (
        wheat * node["pw"] * 0.35
        + melon * node["pm"] * 0.12
        + straw * node["ps"] * 0.18
        + other * 8.0
        + herd * 70.0
        - crew * 6.0
        - backlog * 55.0
        - res * 0.02
    )
    if node["shops"] <= 1:
        daily *= 0.92
    cash += daily
    if cash < 0:
        return None

    nxt.update({
        "cash": cash, "land": land, "crew": crew, "herd": herd,
        "wheat": wheat, "melon": melon, "straw": straw, "other": other,
        "planted": planted, "backlog": backlog,
        "cohort": coh, "reserve": res, "option": option,
    })
    return nxt


def _terminal(node):
    days_left = max(0, SEASON_DAYS - node["day"])
    return (
        node["cash"]
        + node["land"] * 1400.0
        + node["herd"] * 180.0
        + node["planted"] * 25.0
        + node["shed_units"] * 8.0
        + node["seed_units"] * 4.0
        - node["backlog"] * 600.0
        + days_left * 40.0
    )


def _dom_key(node):
    return (
        node["day"], node["land"], node["crew"], node["herd"],
        node.get("cohort", "keep"), node["shops"],
    )


def beam_search(root, production_land_cap=2, horizon=4, beam_width=16,
                max_expanded=256, timeout_ms=400):
    t0 = time.perf_counter()
    stats = {
        "expanded": 0, "feas_pruned": 0, "dom_pruned": 0,
        "horizon": horizon, "beam_width": beam_width, "fallback": "ok",
        "elapsed_ms": 0.0, "model_hash": model_hash(),
    }
    root = dict(root)
    root.setdefault("cohort", "keep")
    root.setdefault("reserve", 0.0)
    root["option"] = (0, 0, 0, "keep", 0.0)
    beam = [root]
    best_leaf = root
    best_val = _terminal(root)
    deadline = t0 + max(0.001, timeout_ms / 1000.0)

    for _depth in range(horizon):
        if time.perf_counter() > deadline:
            stats["fallback"] = "timeout"
            break
        children = []
        best_at = {}
        for node in beam:
            if stats["expanded"] >= max_expanded or time.perf_counter() > deadline:
                stats["fallback"] = "timeout" if time.perf_counter() > deadline else "cap"
                break
            stats["expanded"] += 1
            for option in _options(node, production_land_cap):
                nxt = _transition(node, option, production_land_cap)
                if nxt is None:
                    stats["feas_pruned"] += 1
                    continue
                nxt["_parent_option"] = node.get("_first_option", option)
                if "_first_option" not in node:
                    nxt["_first_option"] = option
                else:
                    nxt["_first_option"] = node["_first_option"]
                key = _dom_key(nxt)
                val = _terminal(nxt)
                prev = best_at.get(key)
                if prev is not None and prev[0] >= val and prev[1]["backlog"] <= nxt["backlog"]:
                    stats["dom_pruned"] += 1
                    continue
                if prev is not None:
                    stats["dom_pruned"] += 1
                best_at[key] = (val, nxt)
                if val > best_val:
                    best_val = val
                    best_leaf = nxt
        children = [pair[1] for pair in best_at.values()]
        children.sort(key=_terminal, reverse=True)
        beam = children[:beam_width]
        if not beam:
            break
    stats["elapsed_ms"] = (time.perf_counter() - t0) * 1000.0
    first = best_leaf.get("_first_option", root["option"])
    return first, best_leaf, stats


def _apply_option(plan, option, snap):
    dl, dc, dh, coh, res = option
    out = dict(plan)
    land = _i(plan.get("buy_land_target"), snap["land"])
    # May delay land, never exceed the production plan's existing target.
    if dl == 0 and land > snap["land"] and snap["cash"] < 2500:
        out["buy_land_target"] = snap["land"]
    crew = _i(plan.get("hire_count"), snap["crew"] - 1)
    out["hire_count"] = min(HANDS_PER_DAY, max(0, crew + dc))
    herd = _i(plan.get("animal_target"), snap["herd"])
    out["animal_target"] = max(0, herd + dh)
    caps = dict(plan.get("plant_caps") or {})
    if coh == "wheat":
        shift = min(6, _i(caps.get("MELON"), 0))
        caps["MELON"] = _i(caps.get("MELON"), 0) - shift
        caps["WHEAT"] = _i(caps.get("WHEAT"), 0) + shift
    elif coh == "berry":
        shift = min(6, _i(caps.get("MELON"), 0))
        caps["MELON"] = _i(caps.get("MELON"), 0) - shift
        caps["STRAWBERRY"] = _i(caps.get("STRAWBERRY"), 0) + shift
    elif coh == "liquidate":
        for crop in ("MELON", "STRAWBERRY"):
            caps[crop] = max(_i(caps.get(crop), 0) - 4, 0)
        sells = list(plan.get("sell_products") or [])
        out["sell_products"] = sells
    out["plant_caps"] = caps
    out["capital_cash_reserve"] = float(res)
    out["capital_planner_option"] = {
        "land_delta": dl, "crew_delta": dc, "herd_delta": dh,
        "cohort": coh, "reserve": res,
    }
    out["max_planted"] = max(_i(plan.get("max_planted"), 0),
                             TILES_PER_ACTOR * (1 + _i(out["hire_count"], 0)))
    return out


def plan_from_state(state, plan, production_land_cap=None):
    cfg = layer_params(L_CAPITAL_PLANNER_V2)
    cap = production_land_cap
    if cap is None:
        cap = _i(plan.get("buy_land_target"), 2)
        cap = max(0, min(cap, 2))
    option, _leaf, stats = beam_search(
        snapshot(state),
        production_land_cap=cap,
        horizon=_i(cfg.get("horizon_days"), 4),
        beam_width=_i(cfg.get("beam_width"), 16),
        max_expanded=_i(cfg.get("max_expanded"), 256),
        timeout_ms=_f(cfg.get("timeout_ms"), 400.0),
    )
    return _apply_option(plan, option, snapshot(state)), stats


def apply(state, plan):
    global _LAST_STATS
    if plan is None:
        return plan
    try:
        if not is_enabled(L_CAPITAL_PLANNER_V2):
            _LAST_STATS = dict(_LAST_STATS)
            _LAST_STATS["fallback"] = "layer_off"
            _LAST_STATS["model_hash"] = model_hash()
            return plan
        hour = _i(getattr(state, "hour", 0))
        if hour not in (0, 1):
            return plan
        out, stats = plan_from_state(state, plan)
        _LAST_STATS = stats
        return out
    except Exception:
        _LAST_STATS = {
            "expanded": 0, "feas_pruned": 0, "dom_pruned": 0,
            "horizon": 0, "beam_width": 0, "fallback": "exception",
            "elapsed_ms": 0.0, "model_hash": model_hash(),
        }
        return plan
