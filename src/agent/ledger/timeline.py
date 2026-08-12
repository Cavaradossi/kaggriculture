"""Versioned day/turn economic timeline used by E4/E5 screening.

This module deliberately models only facts that can be replayed from the pinned
interpreter: market order prefixes, shared inventory, town ticks, end-of-day
inbound, cash, and shed capacity.  It is an offline oracle helper; the online
agent never imports it on the hot path.  A candidate that cannot be represented
without an assumption is marked ``uncertain`` instead of being silently scored
as executable.
"""
from copy import deepcopy
from math import ceil

from src.agent.constants import (
    CROPS, PRODUCTS, SHED_CAPACITY, STARTING_MONEY, TURNS_PER_DAY,
    MAX_MARKET_ORDERS, LAND_PRICES, LAND_ORDER,
    SHOPS, TOWN_SHOP_SELL_INTERVAL, TOWN_CENTER_SELL_INTERVAL, ANIMAL_COST,
    hire_cost, cumulative_hire_cost,
)
from src.agent.lib.prices import price_for


SCHEMA_VERSION = 1
# HIRE-FIB-001: the fib ladder lives in constants.hire_cost. The 13-entry tuple
# this module used to carry did not raise on a 14-hand crew -- it silently
# CLAMPED (`_FIB[-1]`), quoting hire #14 at 233 instead of 377, which made the
# offline ledger cheaper than the live env it is supposed to bound.


def _fib_cost(n):
    return cumulative_hire_cost(n)


def _market_state(inventory=None):
    return {p: int((inventory or {}).get(p, 10000)) for p in PRODUCTS}


def _shed_total(shed):
    return sum(max(0, int(v)) for v in (shed or {}).values())


def _town_tick(inventory, shops, step):
    """Apply the exact post-market town consumption order for one step."""
    if step % TOWN_SHOP_SELL_INTERVAL == 0:
        for shop in shops or ():
            products = SHOPS.get(shop, ())
            multiplier = 2 if len(products) == 1 else 1
            for item in products:
                inventory[item] -= multiplier
    if step % TOWN_CENTER_SELL_INTERVAL == 0:
        for item in PRODUCTS:
            if item != "FERTILIZER":
                inventory[item] -= 1


def _quote_and_commit(player, order, market, shed_capacity, quoted_price=None):
    """Commit one order unit exactly like `_process_market` for one player."""
    if not isinstance(order, (list, tuple)) or not order:
        return None
    op = order[0]
    item = order[1] if len(order) > 1 else None
    try:
        requested = int(order[2]) if len(order) > 2 else 1
    except (TypeError, ValueError):
        return None
    if requested <= 0:
        return None
    cash = player["cash"]
    shed = player["shed"]
    if op == "HIRE":
        cost = hire_cost(player["hires"])
        if cash < cost:
            return False
        player["cash"] -= cost
        player["hires"] += 1
        return {"op": op, "item": None, "price": cost}
    if op == "BUY_LAND":
        idx = player["land"]
        if idx >= len(LAND_PRICES):
            return False
        cost = LAND_PRICES[idx]
        if cash < cost:
            return False
        player["cash"] -= cost
        player["land"] += 1
        return {"op": op, "item": LAND_ORDER[idx], "price": cost}
    if op == "BUY_SEED" and item in CROPS:
        cost = CROPS[item]["seed"]
        if cash < cost:
            return False
        player["cash"] -= cost
        player["seeds"][item] = player["seeds"].get(item, 0) + 1
        return {"op": op, "item": item, "price": cost}
    if op == "BUY_PRODUCT" and item in ("WHEAT", "FERTILIZER"):
        if _shed_total(shed) >= shed_capacity:
            return False
        price = quoted_price if quoted_price is not None else price_for(item, market[item] - 1)
        if cash < price:
            return False
        player["cash"] -= price
        shed[item] = shed.get(item, 0) + 1
        market[item] -= 1
        return {"op": op, "item": item, "price": price}
    if op == "BUY_ANIMAL" and item in ANIMAL_COST:
        if _shed_total(shed) >= shed_capacity:
            return False
        price = ANIMAL_COST[item]
        if cash < price:
            return False
        player["cash"] -= price
        shed[item] = shed.get(item, 0) + 1
        return {"op": op, "item": item, "price": price}
    if op == "SELL" and item in PRODUCTS:
        if shed.get(item, 0) <= 0:
            return False
        price = quoted_price if quoted_price is not None else price_for(item, market[item])
        shed[item] -= 1
        player["cash"] += price
        if price > 1:
            market[item] += 1
        return {"op": op, "item": item, "price": price}
    return False


def simulate_market_turn(players, market_inventory, orders, step=0,
                         shops=(), shed_capacity=SHED_CAPACITY,
                         cash_reserve=0):
    """Replay one official market/town turn and return an auditable trace.

    ``orders`` is one queue per player.  Queues are processed by index, with
    atomic HIRE/BUY_LAND first and then per-unit lockstep for other orders.  A
    failed order is stopped, matching the interpreter's ``remaining=0`` kill.
    """
    market = _market_state(market_inventory)
    state = []
    for raw in players:
        p = deepcopy(raw)
        p.setdefault("cash", STARTING_MONEY)
        p.setdefault("shed", {})
        p.setdefault("seeds", {})
        p.setdefault("hires", 0)
        p.setdefault("land", 0)
        state.append(p)
    raw_queues = [list(q or ()) for q in (orders or ())]
    queues = [q[:MAX_MARKET_ORDERS] for q in raw_queues]
    trace = []
    failures = [
        {"index": index, "player": pid, "op": order[0] if order else None,
         "reason": "market_order_truncated"}
        for pid, q in enumerate(raw_queues)
        for index, order in enumerate(q[MAX_MARKET_ORDERS:], start=MAX_MARKET_ORDERS)
    ]
    for index in range(max((len(q) for q in queues), default=0)):
        parsed = []
        for q in queues:
            parsed.append(q[index] if index < len(q) else None)
        # Atomic orders are one unit and consume the queue slot.
        for pid, (p, order) in enumerate(zip(state, parsed)):
            if order and order[0] in ("HIRE", "BUY_LAND"):
                result = _quote_and_commit(p, order, market, shed_capacity)
                if result is False:
                    failures.append({"index": index, "player": pid, "op": order[0]})
                if result is not False and result is not None:
                    trace.append({"index": index, "player": pid, **result,
                                  "cash": p["cash"], "shed": _shed_total(p["shed"])})
                parsed[pid] = None
        active = [None if order is None else [order[0], order[1] if len(order) > 1 else None,
                                               int(order[2]) if len(order) > 2 else 1]
                  for order in parsed]
        while any(x is not None and x[2] > 0 for x in active):
            quotes = []
            for order in active:
                if order is None or order[2] <= 0:
                    quotes.append(None)
                elif order[0] == "SELL" and order[1] in PRODUCTS:
                    quotes.append(price_for(order[1], market[order[1]]))
                elif order[0] == "BUY_PRODUCT" and order[1] in ("WHEAT", "FERTILIZER"):
                    quotes.append(price_for(order[1], market[order[1]] - 1))
                elif order[0] == "BUY_ANIMAL" and order[1] in ANIMAL_COST:
                    quotes.append(ANIMAL_COST[order[1]])
                else:
                    quotes.append(None)
            committed = False
            for pid, order in enumerate(active):
                if order is None or order[2] <= 0:
                    continue
                # Quote both players from the same pre-commit market state. The
                # interpreter then commits in player order, which is observable
                # when both orders touch the same inventory.
                result = _quote_and_commit(state[pid], order, market, shed_capacity,
                                           quoted_price=quotes[pid])
                if result is False or result is None:
                    if result is False:
                        failures.append({"index": index, "player": pid,
                                         "op": order[0], "item": order[1]})
                    active[pid] = None
                    continue
                order[2] -= 1
                committed = True
                trace.append({"index": index, "player": pid, **result,
                              "cash": state[pid]["cash"],
                              "shed": _shed_total(state[pid]["shed"])})
            if not committed:
                break
    _town_tick(market, shops, int(step))
    cash_values = [p["cash"] for p in state] + [t["cash"] for t in trace]
    return {
        "schema_version": SCHEMA_VERSION,
        "players": state,
        "market_inventory": market,
        "cash_paths": [[t["cash"] for t in trace if t["player"] == pid]
                       for pid in range(len(state))],
        "trace": trace,
        "failed_orders": failures,
        "town_step": int(step),
        "min_cash": min(cash_values, default=0),
        "cash_prefix_ok": all(value >= cash_reserve for value in cash_values),
        "shed_peak": max(
            [_shed_total(p["shed"]) for p in state] + [t["shed"] for t in trace],
            default=0,
        ),
    }


def route_bounds(task_actions, active_units, route_efficiency=0.806):
    """Return optimistic and nominal action requirements for offline screening.

    The lower bound counts only task actions.  The nominal bound applies the
    calibrated route efficiency and is intentionally labelled an estimate; it
    does not claim a shortest-path proof for a live, changing task graph.
    """
    tasks = max(0, int(task_actions))
    units = max(1, int(active_units))
    efficiency = min(1.0, max(0.01, float(route_efficiency)))
    return {
        "lower": tasks,
        "nominal": int(ceil(tasks / efficiency)),
        "parallel_lower": int(ceil(tasks / units)),
        "parallel_nominal": int(ceil(tasks / (units * efficiency))),
        "route_efficiency": efficiency,
        "exact": False,
        "status": "nominal-bound",
    }


def day_indexed_ledger(initial_cash=STARTING_MONEY, market_inventory=None,
                       day_orders=None, day_inbound=None, day_shops=None,
                       season_days=30, shed_capacity=SHED_CAPACITY,
                       cash_reserve=0, num_players=1, day_consumption=None,
                       turn_inbound=None):
    """Build a day-indexed ledger from explicit order/inbound schedules.

    Each day has 24 market turns.  `day_orders[d]` is a two-player list of
    per-turn queues (or a single-player queue); `day_inbound[d][pid]` is the
    harvest/animal output deposited at that day's end.  This shape is compact
    enough for tests and replay-derived fixtures and keeps all assumptions
    visible to callers.
    """
    players = [{"cash": initial_cash, "shed": {}, "seeds": {}, "hires": 0, "land": 0}
               for _ in range(max(1, int(num_players)))]
    market = _market_state(market_inventory)
    rows = []
    peak = 0
    min_cash = initial_cash
    overflow = 0
    failures = []
    sales_revenue = 0
    purchase_cost = 0
    for day in range(max(0, int(season_days))):
        shops = (day_shops or {}).get(day, ()) if isinstance(day_shops, dict) else ()
        turns = (day_orders or {}).get(day, ()) if isinstance(day_orders, dict) else ()
        for hour in range(TURNS_PER_DAY):
            hourly = ((turn_inbound or {}).get(day, ())
                      if isinstance(turn_inbound, dict) else ())
            hourly_goods = hourly[hour] if hour < len(hourly) else ()
            if hourly_goods and isinstance(hourly_goods, dict):
                hourly_goods = [hourly_goods]
            for pid, goods in enumerate(hourly_goods or ()):
                if pid >= len(players):
                    break
                for item, quantity in (goods or {}).items():
                    quantity = max(0, int(quantity))
                    room = max(0, shed_capacity - _shed_total(players[pid]["shed"]))
                    take = min(room, quantity)
                    players[pid]["shed"][item] = players[pid]["shed"].get(item, 0) + take
                    overflow += quantity - take
                    peak = max(peak, _shed_total(players[pid]["shed"]))
            queues = []
            if turns and isinstance(turns, (list, tuple)):
                # Accept either per-turn [player_queues...] or one queue for pid 0.
                item = turns[hour] if hour < len(turns) else ()
                if item and isinstance(item[0], (list, tuple)) and item[0] and isinstance(item[0][0], (list, tuple)):
                    queues = item
                else:
                    queues = [item]
            # Empty turns only matter at town cadence boundaries. Skipping the
            # other PASS-equivalent turns makes the offline grid cheap while
            # preserving every market/town state transition.
            if not any(queues) and not hourly_goods and hour % 4 != 0:
                continue
            if not any(queues) and hour % 4 == 0:
                _town_tick(market, shops, day * TURNS_PER_DAY + hour)
                continue
            result = simulate_market_turn(players, market, queues, step=day * 24 + hour,
                                          shops=shops, shed_capacity=shed_capacity,
                                          cash_reserve=cash_reserve)
            players, market = result["players"], result["market_inventory"]
            failures.extend({"day": day, "hour": hour, **failure}
                            for failure in result["failed_orders"])
            for event in result["trace"]:
                if event["op"] == "SELL":
                    sales_revenue += event["price"]
                else:
                    purchase_cost += event["price"]
            min_cash = min(min_cash, result["min_cash"])
            peak = max(peak, result["shed_peak"])
        inbound = (day_inbound or {}).get(day, ()) if isinstance(day_inbound, dict) else ()
        if inbound and isinstance(inbound, dict):
            inbound = [inbound]
        for pid, goods in enumerate(inbound or ()):
            if pid >= len(players):
                break
            for item, quantity in (goods or {}).items():
                quantity = max(0, int(quantity))
                room = max(0, shed_capacity - _shed_total(players[pid]["shed"]))
                take = min(room, quantity)
                players[pid]["shed"][item] = players[pid]["shed"].get(item, 0) + take
                overflow += quantity - take
        consumed = ((day_consumption or {}).get(day, ())
                    if isinstance(day_consumption, dict) else ())
        if consumed and isinstance(consumed, dict):
            consumed = [consumed]
        for pid, goods in enumerate(consumed or ()):
            if pid >= len(players):
                break
            for item, quantity in (goods or {}).items():
                held = max(0, int(players[pid]["shed"].get(item, 0)))
                players[pid]["shed"][item] = held - min(held, max(0, int(quantity)))
        for p in players:
            peak = max(peak, _shed_total(p["shed"]))
        rows.append({"day": day, "cash": [p["cash"] for p in players],
                     "shed": [_shed_total(p["shed"]) for p in players],
                     "market_inventory": dict(market), "overflow": overflow,
                     "shops": list(shops)})
        for p in players:
            p["hires"] = 0
    return {"schema_version": SCHEMA_VERSION, "days": rows,
            "terminal_cash": [p["cash"] for p in players],
            "min_cash": min_cash, "shed_peak": peak, "overflow": overflow,
            "cash_prefix_ok": min_cash >= cash_reserve,
            "failed_orders": failures,
            "sales_revenue": sales_revenue,
            "purchase_cost": purchase_cost,
            "route": route_bounds(0, 1)}
