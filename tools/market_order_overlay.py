"""Market-order compositor overlay for the shipped shop-router entry.

CARD-MARKET-ORDER-POLICY-LAYER-20260921. Offline tooling plus the runtime overlay that a
compiled candidate embeds. The entry plays a 719-step tape; every step it may emit up to ten
market orders, and the pinned engine settles them in list order, interleaving both players one
unit at a time (kaggle_environments 1.32.7 _process_market). Two consequences drive this layer:

  * a SELL whose item is not in the shed fails _commit_unit and the engine then drops that
    player's whole remaining order for the turn, so the sequence of sell orders and their
    sizes change what actually clears, not just what is requested;
  * the shared market inventory and current prices are public online observations, so a
    sell-quantity and ordering policy can condition on real supply pressure.

The layer only rewrites the SELL orders already planned by the tape: it may cap or drop a
quantity and reorder the sell subsequence within the sell slots. BUY orders and every worker
action are never touched, so an empty policy table makes the composite byte-identical to the
shipped emission. Determinism is total: pure dict lookups over the current observation, no
randomness, no state beyond what the caller already computes.
"""

from __future__ import annotations

TURNS_PER_DAY = 24
QUANTITY_ARMS = ("planned", "shed_capped", "half", "hold")
SEQUENCE_RULES = ("shipped", "value_desc", "quantity_asc", "in_stock_first")

# Base prices are pinned engine constants (MARKET_PARAMS[*]['base']); they only bucket the
# live price into low/mid/high for the context key, never a payment.
BASE_PRICE = {
    "WHEAT": 25, "CARROT": 35, "TOMATO": 60, "STRAWBERRY": 120, "MELON": 250,
    "EGG": 50, "MILK": 160, "WOOL": 200, "FERTILIZER": 100,
}
EMPTY_TABLE = {"sequence_rule": "shipped", "quantity_arms": {}}
# Tests set this true to surface bugs the online no-raise contract would swallow.
RERAISE = False


def day_quartile(step):
    day = step // TURNS_PER_DAY
    if day < 8:
        return "d0"
    if day < 16:
        return "d1"
    if day < 24:
        return "d2"
    return "d3"


def price_bucket(item, prices):
    base = BASE_PRICE.get(item)
    live = prices.get(item) if isinstance(prices, dict) else None
    if not base or live is None:
        return "unknown"
    ratio = float(live) / float(base)
    if ratio < 0.8:
        return "low"
    if ratio > 1.2:
        return "high"
    return "mid"


def inventory_bucket(item, inventory):
    stock = inventory.get(item) if isinstance(inventory, dict) else None
    if stock is None:
        return "unknown"
    stock = int(stock)
    if stock < 5000:
        return "thirsty"
    if stock > 9500:
        return "saturated"
    return "normal"


def context_key(item, step, prices, inventory):
    return "|".join((item, day_quartile(step), price_bucket(item, prices),
                     inventory_bucket(item, inventory)))


def block_of(item, step):
    """The learner's coordinate block: one product crossed with one day quartile."""
    return "%s|%s" % (item, day_quartile(step))


def is_sell(order):
    return bool(order) and order[0] == "SELL" and len(order) >= 3


def _quantity_variants(order, arm, projected, census):
    item, quantity = order[1], int(order[2])
    if arm in (None, "planned"):
        if census is not None and int(projected.get(item, 0)) <= 0:
            census["zero_stock_sell_emitted"] = census.get("zero_stock_sell_emitted", 0) + 1
        return [list(order)]
    if arm == "shed_capped":
        capped = min(quantity, int(projected.get(item, 0)))
        if census is not None and capped < quantity:
            census["quantity_reduced"] = census.get("quantity_reduced", 0) + 1
        return [_rebuild(order, capped)] if capped > 0 else []
    if arm == "half":
        half = quantity // 2
        if census is not None and half < quantity:
            census["quantity_reduced"] = census.get("quantity_reduced", 0) + 1
        return [_rebuild(order, half)] if half > 0 else []
    if arm == "hold":
        if census is not None:
            census["orders_held"] = census.get("orders_held", 0) + 1
        return []
    return [list(order)]


def _rebuild(order, new_quantity):
    """A SELL order keeps its verb and item; only the quantity changes."""
    return ["SELL", order[1], int(new_quantity)] + [element for element in order[3:]]


def compose_market_orders(orders, step, prices, inventory, projected, table, census=None):
    """Return a new market list; only SELL orders are ever changed.

    table = {"sequence_rule": <SEQUENCE_RULES>, "quantity_arms": {context_key: <QUANTITY_ARMS>>}.
    An empty or shipped-default table reproduces the input content exactly. On any unexpected
    input the shipped emission is returned untouched; this function never raises.
    """
    try:
        if not orders:
            return list(orders or [])
        sequence_rule = (table or {}).get("sequence_rule", "shipped")
        arms = (table or {}).get("quantity_arms", {})

        rebuilt = []
        sell_slots = []
        sell_records = []
        for order in orders:
            if not is_sell(order):
                rebuilt.append(list(order))
                continue
            arm = arms.get(context_key(order[1], step, prices, inventory))
            for placed in _quantity_variants(order, arm, projected, census):
                rebuilt.append(None)
                sell_slots.append(len(rebuilt) - 1)
                sell_records.append(placed)

        if sequence_rule == "value_desc":
            sell_records.sort(key=lambda o: -(int(prices.get(o[1], 0)) * int(o[2])))
        elif sequence_rule == "quantity_asc":
            sell_records.sort(key=lambda o: int(o[2]))
        elif sequence_rule == "in_stock_first":
            sell_records.sort(key=lambda o: 0 if int(projected.get(o[1], 0)) > 0 else 1)

        for slot, record in zip(sell_slots, sell_records):
            rebuilt[slot] = record
        if census is not None:
            census["sequence_rule_seen"] = sequence_rule
        return rebuilt
    except Exception:
        if RERAISE:
            raise
        return [list(order) for order in orders]
