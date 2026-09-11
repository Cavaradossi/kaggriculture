"""Last-day leftover strata for 0909 own-schedule Stage 0. Offline only."""
from __future__ import annotations

LAST_DAY = 29
TURNS_PER_DAY = 24
LAST_DAY_START_STEP = LAST_DAY * TURNS_PER_DAY
SHED_CAPACITY = 100
ROUTE_STEP = 144


def as_int(value):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def inventory_unit_count(inventories):
    total = 0
    for inv in inventories or []:
        if isinstance(inv, dict):
            total += sum(max(0, as_int(qty)) for qty in inv.values())
    return total


def harvestable_yield_units(tiles):
    total = 0
    for row in tiles or []:
        for tile in row or []:
            if isinstance(tile, dict):
                total += max(0, as_int(tile.get("yield_units")))
    return total


def shed_nonseed_count(shed):
    return sum(max(0, as_int(qty)) for qty in (shed or {}).values())


def count_unfilled_sells(market_orders, shed_before, shed_after):
    n = 0
    for order in market_orders or []:
        if not isinstance(order, (list, tuple)) or len(order) < 3:
            continue
        if str(order[0]) != "SELL":
            continue
        item = order[1]
        want = as_int(order[2])
        if want <= 0:
            continue
        sold = max(
            0,
            as_int((shed_before or {}).get(item))
            - as_int((shed_after or {}).get(item)),
        )
        if sold < want:
            n += 1
    return n


def empty_last_day_stats():
    return {
        "harvestable_yield_final": 0,
        "backpack_units_max_last_day": 0,
        "shed_nonseed_max_last_day": 0,
        "shed_at_capacity_last_day": False,
        "unfilled_sell_orders": 0,
        "last_day_execution_noops": 0,
        "hires_last_day": 0,
        "last_day_steps": 0,
    }


def last_day_symptom(stats):
    """True only for leftovers that could still change a last-day schedule.

    Goods remaining in shed after a win are not a symptom. That is the Guru
    cash-without-flips trap.
    """
    if as_int(stats.get("harvestable_yield_final")) > 0:
        return True
    if as_int(stats.get("last_day_execution_noops")) > 0:
        return True
    if as_int(stats.get("unfilled_sell_orders")) > 0:
        return True
    backpack = as_int(stats.get("backpack_units_max_last_day"))
    if backpack > 0 and bool(stats.get("shed_at_capacity_last_day")):
        return True
    return False


def _player_farm(observation):
    farms = observation.get("farms") or []
    player = as_int(observation.get("player"))
    if 0 <= player < len(farms) and isinstance(farms[player], dict):
        return farms[player]
    return {}


def update_last_day_stats(stats, obs_before, obs_after, action, farm_noops):
    if as_int(obs_before.get("day")) != LAST_DAY:
        return stats
    private_before = obs_before.get("private") or {}
    private_after = obs_after.get("private") or {}
    farm_after = _player_farm(obs_after)
    shed_before = private_before.get("shed") or {}
    shed_after = private_after.get("shed") or {}
    backpack = max(
        inventory_unit_count(private_before.get("inventories")),
        inventory_unit_count(private_after.get("inventories")),
    )
    shed_count = max(shed_nonseed_count(shed_before), shed_nonseed_count(shed_after))
    stats["last_day_steps"] = as_int(stats.get("last_day_steps")) + 1
    stats["backpack_units_max_last_day"] = max(
        as_int(stats.get("backpack_units_max_last_day")), backpack)
    stats["shed_nonseed_max_last_day"] = max(
        as_int(stats.get("shed_nonseed_max_last_day")), shed_count)
    if shed_count >= SHED_CAPACITY:
        stats["shed_at_capacity_last_day"] = True
    stats["harvestable_yield_final"] = harvestable_yield_units(farm_after.get("tiles"))
    stats["hires_last_day"] = max(
        as_int(stats.get("hires_last_day")),
        as_int(farm_after.get("hires_today")),
        as_int(_player_farm(obs_before).get("hires_today")),
    )
    stats["last_day_execution_noops"] = (
        as_int(stats.get("last_day_execution_noops")) + as_int(farm_noops))
    market = action.get("market") if isinstance(action, dict) else None
    stats["unfilled_sell_orders"] = as_int(stats.get("unfilled_sell_orders")) + (
        count_unfilled_sells(market, shed_before, shed_after))
    return stats
