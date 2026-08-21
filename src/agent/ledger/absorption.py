"""Daily town absorption (BLUEPRINT §3.4 / E4 gate).

Single ledger source: reads ONLY the live `town.unlocked_shops` (online) and
the pinned SHOPS / cadence constants. The §3.4 table endpoints stay in
MODELING.md as reference and MUST NOT enter param_grid (consumption layer
guards this via usage=score_only).

The town consumes on a cadence, not once per day (kaggriculture.py
_town_consume, pinned env 1.32.6):

    if step % townShopSellInterval  == 0:   # 4  -> 6 events per 24-turn day
        for shop_name in town["unlocked_shops"]:        # MULTISET, see below
            multiplier = 2 if len(SHOPS[shop_name]) == 1 else 1
            for item in SHOPS[shop_name]:
                market["inventory"][item] -= multiplier
    if step % townCenterSellInterval == 0:  # 24 -> 1 event per 24-turn day
        for item in TOWN_CENTER_PRODUCTS:
            market["inventory"][item] -= 1              # FLAT, no day ramp

Two 1.32.6 changes are baked in here and are the whole reason this module was
rebuilt:

  * The center term is FLAT (1 unit/product/event) and fires once a day. In
    1.32.4 it was `center_demand_mult(day)` (1 -> 2 at day 10 -> 4 at day 20)
    times TWO events per day, so late-season center demand dropped 8/day -> 1/day.
  * `unlocked_shops` is a MULTISET drawn with replacement. Iterating the list
    (never `set(...)`) is load-bearing: a second BAKERY instance really does
    consume a second EGG+WHEAT per event.
"""
from src.agent.constants import (
    SHOPS, TOWN_CENTER_PRODUCTS, TOWN_CENTER_DEMAND_PER_EVENT,
    TOWN_SHOP_SELL_INTERVAL, TOWN_CENTER_SELL_INTERVAL, TURNS_PER_DAY,
    TOWN_SHOP_UNLOCK_INTERVAL, MAX_SHOP_INSTANCES,
)


def shop_multiplier(shop):
    """Units a single instance of `shop` removes per product per shop event."""
    prods = SHOPS.get(shop)
    if not prods:
        return 0
    return 2 if len(prods) == 1 else 1     # single-product shop consumes 2/event


def unlocked_instance_count(day, unlock_interval=TOWN_SHOP_UNLOCK_INTERVAL,
                            max_instances=MAX_SHOP_INSTANCES):
    """How many shop INSTANCES are live at the start of `day`.

    _end_of_day appends one instance when `(day + 1) % unlock_interval == 0`, so
    day n has seen floor(n / unlock_interval) unlocks, capped at max_instances.
    Offline planning aid only -- the online path reads town.unlocked_shops.
    """
    return min(max_instances, max(0, int(day)) // max(1, unlock_interval))


def daily_absorption(product, day, unlocked_shops,
                     shop_interval=TOWN_SHOP_SELL_INTERVAL,
                     center_interval=TOWN_CENTER_SELL_INTERVAL,
                     turns_per_day=TURNS_PER_DAY):
    """Units the town absorbs of `product` on a given `day`, given the currently
    unlocked shop instances. Never uses the §3.4 table.

    Returns per-day demand
        = TOWN_CENTER_DEMAND_PER_EVENT * center_events/day
        + sum(shop_multiplier(s) * shop_events/day) over unlocked INSTANCES.

    `unlocked_shops` is taken as a multiset: pass the raw list from
    town.unlocked_shops, duplicates included. `day` no longer affects the center
    term (flat since 1.32.6) but is kept in the signature because it is part of
    the CAP_TOWN_BOUNDARY contract and callers key scenarios off it.
    """
    if product not in TOWN_CENTER_PRODUCTS:   # FERTILIZER -> 0 town demand
        return 0
    shop_events = max(1, turns_per_day // shop_interval)
    center_events = max(1, turns_per_day // center_interval)
    total = TOWN_CENTER_DEMAND_PER_EVENT * center_events        # town center
    for shop in unlocked_shops:
        prods = SHOPS.get(shop)
        if not prods or product not in prods:
            continue
        total += shop_multiplier(shop) * shop_events
    return total
