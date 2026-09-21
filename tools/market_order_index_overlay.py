"""Placement-only overlay for the shipped entry: same orders, different indices.

The engine walks both players' market lists index by index, quotes each unit at the
shared pre-commit inventory and refreshes displayed prices once per index, so the slot
an order occupies decides the price path it faces. This module compiles into a patched
copy of root main.py at the truncation line and re-orders only the list that is about to
be executed; quantities, timing and worker verbs stay as shipped.

Arms:
  identity        no change - must reproduce the shipped action stream exactly
  delay_sell_1/2  move each cash SELL k slots later, keeping every other order in order
  advance_sell_1  move cash SELLs to the front (the direction the microtest killed)
"""
from __future__ import annotations

CASH_SKIP = ("WHEAT", "FERTILIZER")


def is_cash_sell(order):
    return (isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"
            and order[1] not in CASH_SKIP)


def _advance(orders):
    cash = [order for order in orders if is_cash_sell(order)]
    rest = [order for order in orders if not is_cash_sell(order)]
    return cash + rest


def _delay(orders, slots):
    result = list(orders)
    for index in reversed([i for i, order in enumerate(result) if is_cash_sell(order)]):
        target = min(index + slots, len(result) - 1)
        if target > index:
            result.insert(target, result.pop(index))
    return result


def place_orders(market, arm, census=None):
    """Return the same orders, possibly re-placed. Never adds, drops or edits an order."""
    if not isinstance(market, list) or len(market) < 2:
        return market
    placed = ({"advance_sell_1": _advance, "delay_sell_1": lambda orders: _delay(orders, 1),
               "delay_sell_2": lambda orders: _delay(orders, 2)}.get(arm) or (lambda orders: orders))(market)
    if census is not None:
        items = [order[1] for order in market if is_cash_sell(order)]
        census["turns"] = census.get("turns", 0) + 1
        census["reordered"] = census.get("reordered", 0) + (1 if placed != market else 0)
        census["multi_order_turns"] = census.get("multi_order_turns", 0) + (1 if len(market) > 1 else 0)
        census["duplicate_item_turns"] = census.get("duplicate_item_turns", 0) + (
            1 if len(items) != len(set(items)) else 0)
        census["list_lengths"] = census.get("list_lengths", {})
        census["list_lengths"][str(len(market))] = census["list_lengths"].get(str(len(market)), 0) + 1
    return placed
