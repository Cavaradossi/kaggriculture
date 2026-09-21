"""Horizon-parameterised replacement for the shipped one-turn sell pull-forward.

Compiled into a patched copy of root main.py above `class Policy:` and rebound over the
shipped functions, so the only difference between arms is how far ahead into our own tape
the layer looks. For L=1 the code reproduces the shipped behaviour exactly, including the
per-item aggregation in PRODUCTS order, the abstain guard, the debt reset and the single
due step; that identity is what makes the longer arms interpretable.

Debt bookkeeping generalises the shipped scalar `sale_due_step` into a map keyed by the
turn the tape had planned the sale, because a multi-turn window can hold several sales
that come due on different turns.
"""
from __future__ import annotations

HORIZON_SKIP_ITEMS = ("WHEAT", "FERTILIZER")


def record_pull(step, item, quantity, dues, price_now):
    """Census hook: only active in a compiled package that defines _HORIZON_CENSUS."""
    census = globals().get("_HORIZON_CENSUS")
    if census is not None:
        census.append({"kind": "pull", "step": step, "item": item, "quantity": quantity,
                       "dues": list(dues), "price_now": price_now})


def horizon_subtract_advanced_sales(action, state, step):
    """Remove what we already requested early, at the turn the tape planned to sell it."""
    debts = getattr(state, "sale_debts", None) or {}
    remaining = dict(debts.pop(step, {}))
    for order in action["market"]:
        if order and order[0] == "SELL" and len(order) >= 3:
            item = order[1]
            removed = min(max(0, int(order[2])), remaining.get(item, 0))
            if removed > 0:
                order[2] = int(order[2]) - removed
                remaining[item] -= removed


def horizon_advance_sales(action, view, state, tape, step):
    """Append sales the tape plans within the next _SALE_HORIZON turns, booked against their turns."""
    if not hasattr(state, "sale_debts"):
        state.sale_debts = {}
    window = []
    for offset in range(1, _SALE_HORIZON + 1):        # noqa: F821 - bound at compile time
        due = step + offset
        if due > LAST_STEP or due % 72 == 0:          # noqa: F821
            continue
        window.append((due, tape[due].get("market") or []))
    planned, planned_at = {}, {}
    for due, market in window:
        for order in market:
            if order and order[0] == "SELL" and len(order) >= 3 and order[1] in PRODUCTS:  # noqa: F821
                item = order[1]
                quantity = max(0, int(order[2]))
                planned[item] = planned.get(item, 0) + quantity
                planned_at.setdefault(item, []).append((due, quantity))
    if step % 4 == 0 or not planned:                   # noqa: F821 - shipped abstain guard
        return
    already_selling = {order[1] for order in action["market"]
                       if order and order[0] == "SELL" and len(order) > 1}
    stock = projected_shed(action, view)               # noqa: F821
    for item in PRODUCTS:                              # noqa: F821
        if item in HORIZON_SKIP_ITEMS or item in already_selling:
            continue
        quantity = min(stock.get(item, 0), planned.get(item, 0))
        if quantity <= 0 or int(view.prices.get(item, 0)) < 2:
            continue
        if len(action["market"]) >= MAX_ORDERS:        # noqa: F821
            break
        action["market"].append(["SELL", item, quantity])
        remaining = quantity
        dues = []
        for due, planned_quantity in planned_at[item]:
            taken = min(remaining, planned_quantity)
            if taken > 0:
                debt = state.sale_debts.setdefault(due, {})
                debt[item] = debt.get(item, 0) + taken
                dues.append((due, taken))
                remaining -= taken
            if remaining <= 0:
                break
        record_pull(step, item, quantity, dues, int(view.prices.get(item, 0)))
