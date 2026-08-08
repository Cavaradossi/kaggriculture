"""Daily town absorption (BLUEPRINT §3.4 / E4 gate).

Single ledger source: reads ONLY the live `town.unlocked_shops` (online) and
the pinned SHOPS/center-schedule constants. The §3.4 table endpoints stay in
MODELING.md as reference and MUST NOT enter param_grid (consumption layer
guards this via usage=score_only).

The town consumes on a cadence, not once per day (kaggriculture.py _town_consume):
shops consume every TOWN_SHOP_SELL_INTERVAL turns, the center every
TOWN_CENTER_SELL_INTERVAL turns. Per-day absorption is therefore the per-event
demand multiplied by the number of consumption events that fall in a 24-turn day.
"""
from src.agent.constants import (
    SHOPS, TOWN_CENTER_PRODUCTS, TOWN_CENTER_DEMAND_SCHEDULE,
    TOWN_SHOP_SELL_INTERVAL, TOWN_CENTER_SELL_INTERVAL, TURNS_PER_DAY,
)

def center_demand_mult(day):
    return next(m for thr, m in TOWN_CENTER_DEMAND_SCHEDULE if day >= thr)

def daily_absorption(product, day, unlocked_shops,
                     shop_interval=TOWN_SHOP_SELL_INTERVAL,
                     center_interval=TOWN_CENTER_SELL_INTERVAL,
                     turns_per_day=TURNS_PER_DAY):
    """Units the town absorbs of `product` on a given `day`, given the currently
    unlocked shops. Never uses the §3.4 table.

    Returns per-day demand = center_demand(day) * center_events/day
    + sum(shop_multiplier * shop_events/day) over unlocked shops.
    """
    if product not in TOWN_CENTER_PRODUCTS:   # FERTILIZER -> 0 town demand
        return 0
    shop_events = max(1, turns_per_day // shop_interval)
    center_events = max(1, turns_per_day // center_interval)
    total = center_demand_mult(day) * center_events       # town center
    for shop in unlocked_shops:
        prods = SHOPS.get(shop)
        if not prods or product not in prods:
            continue
        mult = 2 if len(prods) == 1 else 1     # single-product shop consumes 2/event
        total += mult * shop_events
    return total

