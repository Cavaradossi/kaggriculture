"""Engine-aligned micro teacher. Offline only; not imported by policy.py.

Uses the pinned kaggriculture helpers so transitions match 1.32.6, not a
season-total surrogate (Q48) and not the 1f74e63 MCF/beam sketch.
"""
from __future__ import annotations

from copy import deepcopy

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

BOARD = 10
TPD = 24
SHED_CAP = 100


def hire_cost(hires_already, mult=None):
    if mult is None:
        mult = kg.FARM_HAND_COST_MULT
    return kg._hire_cost(int(hires_already), int(mult))


def new_scene(cash=3000):
    farm = kg._new_farm(BOARD, cash)
    private = kg._new_private()
    return farm, private


def apply_unit(farm, private, action, day, unit_idx=0):
    kg._apply_unit_action(
        farm, private, unit_idx, action, BOARD, day, TPD, shed_capacity=SHED_CAP,
    )


def apply_hires(farm, private, n):
    for _ in range(int(n)):
        kg._do_hire(farm, private, BOARD, kg.FARM_HAND_COST_MULT)


def sell_from_shed(farm, private, item, n, price):
    """Market commit after units. Returns units actually sold."""
    sold = 0
    market = {"inventory": {item: 0}}
    for _ in range(int(n)):
        ok = kg._commit_unit(
            "SELL", item, float(price), farm, private, market, shed_capacity=SHED_CAP,
        )
        if not ok:
            break
        sold += 1
    return sold


def end_plant_day(farm, day):
    kg._daily_refresh_plants(farm, day, TPD)


def end_animal_day(farm, day):
    kg._daily_refresh_animals(farm, day)


def teacher_water_plant_day(farm, private, day):
    """Water the farmer tile if it is a plant. Required on plant day."""
    fx, fy = farm["farmer"]
    tile = farm["tiles"][fy][fx]
    if isinstance(tile, dict) and tile.get("kind") == "PLANT":
        apply_unit(farm, private, ["WATER"], day)


def naive_skip_water(_farm, _private, _day):
    return


def teacher_sell_shed_only(farm, private, item, n, price):
    return sell_from_shed(farm, private, item, n, price)


def naive_sell_from_hand(farm, private, item, n, price):
    """Illegal path: pretend inventory is sellable. Engine will sell 0."""
    inv = private["inventories"][0]
    moved = int(inv.get(item, 0) or 0)
    if moved <= 0:
        return 0
    # Leave goods in hand; do not drop to shed.
    return 0


def teacher_feed(farm, private, day):
    fx, fy = farm["farmer"]
    tile = farm["tiles"][fy][fx]
    if isinstance(tile, dict) and "animal" in tile:
        apply_unit(farm, private, ["FEED"], day)


def naive_skip_feed(_farm, _private, _day):
    return


def scene_cash(farm):
    return float(farm["money"])


def option_scores(snapshot, opp_cash_hat):
    """Pick a day option by predicted game-margin, not own cash.

    snapshot keys: cash, paid_land, shed_used, crew, day
    """
    cash = float(snapshot.get("cash", 0) or 0)
    paid = int(snapshot.get("paid_land", 0) or 0)
    shed = int(snapshot.get("shed_used", 0) or 0)
    day = int(snapshot.get("day", 0) or 0)
    opp = float(opp_cash_hat)
    options = []
    options.append(("maintain", cash - opp))
    land_cost = kg.LAND_PRICES[paid] if paid < len(kg.LAND_PRICES) else None
    if land_cost is not None and cash >= land_cost + 80 and 5 <= day <= 18:
        options.append(("expand_land", cash - land_cost - opp))
    if shed > 0:
        # Liquidating own shed does not add opponent cash in this stub.
        options.append(("liquidate", cash + 10.0 * shed - opp))
    winner = max(options, key=lambda kv: (kv[1], kv[0]))
    return {"winner": winner[0], "scores": {k: v for k, v in options}}


def dominate_report(teacher_cash, naive_cash, extra=None):
    out = {
        "teacher_cash": float(teacher_cash),
        "naive_cash": float(naive_cash),
        "dominates": float(teacher_cash) > float(naive_cash),
    }
    if extra:
        out.update(extra)
    return out


def clone_scene(farm, private):
    return deepcopy(farm), deepcopy(private)
