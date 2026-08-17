"""Playable joint teacher with a living-farm + throughput executor.

Does not wrap production or L0. Market fills the day's option at hour 0
including SELL (a living field still liquidates). Hands are rehired each
morning because the engine wipes them at day-end. Harvest walks to shed
before expansion planting. Hire follows water/feed load.
"""
from __future__ import annotations

from src.agent.constants import (
    ANIMAL_COST, BOARD_SIZE, CROPS, FERTILIZE_CROPS, LAND_PRICES, MAX_MARKET_ORDERS,
    WORKING_CAPITAL, is_fertilizer_day,
)
from src.agent.safety_layer import sanitize
from src.agent.state_parser import GameState
from tools.joint_day_teacher import choose, clamp_for_live_farm, crew_for_load
from tools.micro_teacher import hire_cost as engine_hire_cost

_SESSIONS = {}
_SHED_CORNER = (4, 4)
_SELLABLES = ("MELON", "STRAWBERRY", "MILK", "WOOL")
_PRODUCT_DROP = tuple(CROPS) + ("MILK", "WOOL")


def _session(player):
    slot = _SESSIONS.get(player)
    if slot is None:
        slot = {"day": -1, "option": None, "market_done": False, "midday_sold": False}
        _SESSIONS[player] = slot
    return slot


def reset_sessions():
    _SESSIONS.clear()


def snapshot_from_state(state):
    cows = sheep = wheat = berry = melon = 0
    opp_near = 0
    tiles = state.farm.get("tiles") or []
    for y, row in enumerate(tiles):
        if not isinstance(row, list):
            continue
        for x, tile in enumerate(row):
            if not isinstance(tile, dict):
                continue
            if tile.get("animal") == "COW":
                cows += 1
            elif tile.get("animal") == "SHEEP":
                sheep += 1
            if tile.get("kind") == "PLANT":
                crop = tile.get("crop")
                if crop == "WHEAT":
                    wheat += 1
                elif crop == "STRAWBERRY":
                    berry += 1
                elif crop == "MELON":
                    melon += 1
    for farm in state.opponent_farms():
        ot = farm.get("tiles") or []
        for row in ot:
            if not isinstance(row, list):
                continue
            for tile in row:
                if isinstance(tile, dict) and tile.get("crop") == "MELON":
                    if int(tile.get("yield_units", 0) or 0) > 0:
                        opp_near += 1
    opp_cash = 0.0
    opps = state.opponent_farms()
    if opps:
        try:
            opp_cash = float(opps[0].get("money", 0) or 0)
        except (TypeError, ValueError):
            opp_cash = 0.0
    paid = max(0, len(state.farm.get("unlocked_quadrants") or ["NW"]) - 1)
    prices = state.market.get("prices") if isinstance(state.market, dict) else {}
    return {
        "day": state.day,
        "cash": state.money(),
        "paid_land": paid,
        "crew": state.hand_count(),
        "hires_today": state.hires_today(),
        "cows": cows,
        "sheep": sheep,
        "wheat": wheat,
        "strawberry": berry,
        "melon": melon,
        "shed": dict(state.shed()),
        "opp_cash": opp_cash,
        "opp_near_sell": opp_near,
        "prices": dict(prices or {}),
    }


def _step_toward(fx, fy, tx, ty):
    dx = int(tx) - int(fx)
    dy = int(ty) - int(fy)
    if dx == 0 and dy == 0:
        return ["PASS"]
    if abs(dx) >= abs(dy) and dx != 0:
        return ["EAST"] if dx > 0 else ["WEST"]
    return ["SOUTH"] if dy > 0 else ["NORTH"]


def _is_shed_adj(x, y):
    half = BOARD_SIZE // 2
    return (x, y) in (
        (half - 1, half - 1), (half, half - 1),
        (half - 1, half), (half, half),
    )


def _nearest(pos, pts, claimed):
    fx, fy = int(pos[0]), int(pos[1])
    best = None
    best_d = 10 ** 9
    for x, y in pts:
        if (x, y) in claimed:
            continue
        d = abs(x - fx) + abs(y - fy)
        if d < best_d:
            best_d = d
            best = (x, y)
    return best


def _scan_tasks(state):
    water, feed, harvest, empty, pasture, fert, weeds, settle = (
        [], [], [], [], [], [], [], [],
    )
    tiles = state.farm.get("tiles") or []
    for y, row in enumerate(tiles):
        if not isinstance(row, list):
            continue
        for x, tile in enumerate(row):
            if tile is None and state.is_unlocked(x, y):
                empty.append((x, y))
                continue
            if isinstance(tile, dict) and tile.get("kind") == "WEED":
                weeds.append((x, y))
                continue
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "PLANT":
                if not tile.get("watered_today", False):
                    water.append((x, y))
                if (tile.get("crop") in FERTILIZE_CROPS
                        and is_fertilizer_day(tile, state.day)
                        and int(tile.get("fertilized_until_day", -1) or -1) < state.day):
                    settle.append((x, y))
                planted = int(tile.get("planted_day", 0) or 0)
                spec = CROPS.get(tile.get("crop") or "", {})
                ripe = planted + int(spec.get("first_yield_day", 99)) <= state.day
                if ripe and int(tile.get("yield_units", 0) or 0) > 0:
                    harvest.append((x, y))
            if "animal" in tile:
                if not tile.get("fed_today", False):
                    feed.append((x, y))
                if tile.get("fertilizer_available"):
                    fert.append((x, y))
                if int(tile.get("yield_units", 0) or 0) > 0:
                    harvest.append((x, y))
            if tile.get("kind") == "PASTURE" and "animal" not in tile:
                pasture.append((x, y))
    return {
        "water": water, "feed": feed, "harvest": harvest, "empty": empty,
        "pasture": pasture, "fert": fert, "weeds": weeds, "settle": settle,
    }


def _inv_qty(inv, item):
    return int((inv or {}).get(item, 0) or 0)


def _carry_units(inv):
    return sum(_inv_qty(inv, p) for p in _PRODUCT_DROP)


def _next_plant_crop(option, snap, seeds, used):
    for crop, key in (
        ("WHEAT", "wheat"),
        ("STRAWBERRY", "strawberry"),
        ("MELON", "melon"),
    ):
        want = int(option.get(key) or 0)
        have = int(snap.get(key, 0) or 0) + int(used.get(crop, 0) or 0)
        left = int(seeds.get(crop, 0) or 0) - int(used.get(crop, 0) or 0)
        if left > 0 and have < max(want, 1 if crop == "WHEAT" else 0):
            return crop
    for crop in ("WHEAT", "STRAWBERRY", "MELON"):
        left = int(seeds.get(crop, 0) or 0) - int(used.get(crop, 0) or 0)
        if left > 0:
            return crop
    return None


def _standing_action(state, pos, inv, option, seeds, shed, tasks, snap, used_seeds, plant_tiles):
    fx, fy = int(pos[0]), int(pos[1])
    tile = state.tile(fx, fy)
    if tile == "LOCKED":
        return None
    if isinstance(tile, dict) and "animal" in tile and not tile.get("fed_today"):
        if _inv_qty(inv, "WHEAT") > 0:
            return ["FEED"]
    if isinstance(tile, dict) and tile.get("kind") == "PLANT" and not tile.get("watered_today"):
        return ["WATER"]
    if isinstance(tile, dict) and tile.get("kind") == "PLANT" and _inv_qty(inv, "FERTILIZER"):
        if (tile.get("crop") in FERTILIZE_CROPS
                and is_fertilizer_day(tile, state.day)
                and int(tile.get("fertilized_until_day", -1) or -1) < state.day):
            return ["FERTILIZE"]
    if isinstance(tile, dict) and tile.get("fertilizer_available") and "animal" in tile:
        if (_inv_qty(inv, "FERTILIZER") < 4
                and not tasks.get("water") and not tasks.get("feed")):
            return ["COLLECT_FERTILIZER"]
    if isinstance(tile, dict) and tile.get("kind") == "WEED":
        return ["DIG"]
    if isinstance(tile, dict) and int(tile.get("yield_units", 0) or 0) > 0:
        if tile.get("kind") == "PLANT":
            planted = int(tile.get("planted_day", 0) or 0)
            spec = CROPS.get(tile.get("crop") or "", {})
            if planted + int(spec.get("first_yield_day", 99)) <= state.day:
                return ["HARVEST"]
        elif "animal" in tile:
            return ["HARVEST"]
    if isinstance(tile, dict) and "animal" in tile and not tile.get("cared_today"):
        return ["CARE"]
    if isinstance(tile, dict) and tile.get("kind") == "PASTURE" and "animal" not in tile:
        if _inv_qty(inv, "COW"):
            return ["PLACE", "COW"]
        if _inv_qty(inv, "SHEEP"):
            return ["PLACE", "SHEEP"]
    if tile is None and state.is_unlocked(fx, fy):
        if (fx, fy) in plant_tiles:
            return None
        if int(shed.get("COW", 0) or 0) > 0 or int(shed.get("SHEEP", 0) or 0) > 0:
            if option.get("cows") or option.get("sheep") or shed.get("COW") or shed.get("SHEEP"):
                plant_tiles.add((fx, fy))
                return ["BUILD_PASTURE"]
        crop = _next_plant_crop(option, snap, seeds, used_seeds)
        if crop:
            used_seeds[crop] = int(used_seeds.get(crop, 0) or 0) + 1
            plant_tiles.add((fx, fy))
            return ["PLANT", crop]
    if _is_shed_adj(fx, fy):
        if _carry_units(inv) > 0:
            return ["DROP"]
        if tasks["feed"] and _inv_qty(inv, "WHEAT") == 0 and int(shed.get("WHEAT", 0) or 0) > 0:
            return ["PICKUP", "WHEAT", min(4, int(shed.get("WHEAT", 0) or 0))]
        for animal in ("COW", "SHEEP"):
            if int(shed.get(animal, 0) or 0) > 0 and not _inv_qty(inv, animal):
                return ["PICKUP", animal, 1]
    return None


def _walk_action(pos, inv, tasks, shed, claimed, tile=None):
    if tile == "LOCKED":
        return _step_toward(pos[0], pos[1], 3, 3), None
    if tasks["feed"] and _inv_qty(inv, "WHEAT") == 0 and int(shed.get("WHEAT", 0) or 0) > 0:
        return _step_toward(pos[0], pos[1], _SHED_CORNER[0], _SHED_CORNER[1]), None
    thirsty = bool(tasks.get("water") or tasks.get("feed"))
    if _carry_units(inv) > 0 and not _is_shed_adj(pos[0], pos[1]) and not thirsty:
        return _step_toward(pos[0], pos[1], _SHED_CORNER[0], _SHED_CORNER[1]), None
    for key in ("feed", "water", "harvest", "weeds", "empty"):
        tgt = _nearest(pos, tasks.get(key) or [], claimed)
        if tgt is not None:
            claimed.add(tgt)
            return _step_toward(pos[0], pos[1], tgt[0], tgt[1]), tgt
    if _carry_units(inv) > 0 and not _is_shed_adj(pos[0], pos[1]):
        return _step_toward(pos[0], pos[1], _SHED_CORNER[0], _SHED_CORNER[1]), None
    return ["PASS"], None


def _market_fill(state, option):
    """Hire/buy/sell under the 10-order cap. Safe to call several morning hours."""
    orders = []
    cash = state.money()
    reserve = WORKING_CAPITAL
    paid = max(0, len(state.farm.get("unlocked_quadrants") or ["NW"]) - 1)
    hires = state.hires_today()
    hands = state.hand_count()
    snap = snapshot_from_state(state)
    want_hands = max(int(option.get("hire") or 0), crew_for_load(snap, option))

    def remaining():
        return MAX_MARKET_ORDERS - len(orders)

    orders.extend(_market_sell(state, option)[:remaining()])
    while hands < want_hands and remaining() > 0:
        cost = engine_hire_cost(hires)
        if cash - cost < reserve:
            break
        orders.append(["HIRE"])
        cash -= cost
        hires += 1
        hands += 1
    if (int(option.get("land") or 0) and paid < 2
            and hands >= 3 and remaining() > 0):
        cost = LAND_PRICES[paid]
        if cash - cost >= reserve:
            orders.append(["BUY_LAND"])
            cash -= cost
    for kind, key, have in (
        ("COW", "cows", snap["cows"]),
        ("SHEEP", "sheep", snap["sheep"]),
    ):
        need = max(0, int(option.get(key) or 0) - have)
        for _ in range(need):
            if remaining() <= 0:
                break
            cost = ANIMAL_COST[kind]
            if cash - cost < reserve:
                break
            orders.append(["BUY_ANIMAL", kind, 1])
            cash -= cost
    seeds = state.seeds()
    for crop, key, have in (
        ("WHEAT", "wheat", snap["wheat"]),
        ("STRAWBERRY", "strawberry", snap["strawberry"]),
        ("MELON", "melon", snap["melon"]),
    ):
        if remaining() <= 0:
            break
        target = int(option.get(key) or 0)
        already = have + int(seeds.get(crop, 0) or 0)
        need = max(0, target - already)
        seed_p = CROPS[crop]["seed"]
        n = 0
        while n < need and cash - seed_p >= reserve:
            n += 1
            cash -= seed_p
        if n:
            orders.append(["BUY_SEED", crop, n])
    return orders[:MAX_MARKET_ORDERS]


def _market_sell(state, option):
    if option.get("sell") == "hold":
        return []
    shed = state.shed()
    frac = 1.0
    orders = []
    for item in _SELLABLES:
        have = int(shed.get(item, 0) or 0)
        n = int(have * frac)
        if n > 0:
            orders.append(["SELL", item, n])
    w = int(shed.get("WHEAT", 0) or 0)
    keep = snapshot_from_state(state)["cows"] + snapshot_from_state(state)["sheep"] + 4
    extra = w - keep
    if option.get("sell") == "dump" and extra > 0:
        orders.append(["SELL", "WHEAT", extra])
    elif option.get("sell") == "harvest_sell" and extra > 8:
        orders.append(["SELL", "WHEAT", extra - 4])
    return orders[:MAX_MARKET_ORDERS]


def agent(observation, configuration):
    state = GameState(observation)
    slot = _session(state.player)
    snap = snapshot_from_state(state)
    if slot["day"] != state.day or slot["option"] is None:
        raw = choose(snap)["winner"]
        slot["option"] = clamp_for_live_farm(snap, raw)
        slot["day"] = state.day
        slot["market_done"] = False
        slot["midday_sold"] = False
    option = slot["option"]
    tasks = _scan_tasks(state)
    seeds = state.seeds()
    shed = state.shed()
    invs = state.private.get("inventories") or [{}]
    positions = state.unit_positions()
    claimed = set()
    plant_tiles = set()
    used_seeds = {}
    farmer = ["PASS"]
    hands = []
    for idx, pos in enumerate(positions):
        inv = invs[idx] if idx < len(invs) else {}
        tile = state.tile(int(pos[0]), int(pos[1]))
        act = _standing_action(
            state, pos, inv, option, seeds, shed, tasks, snap, used_seeds, plant_tiles,
        )
        if act is None:
            act, tgt = _walk_action(pos, inv, tasks, shed, claimed, tile=tile)
            if tgt is not None:
                claimed.add(tgt)
        if idx == 0:
            farmer = act
        else:
            hands.append(act)
    market = []
    if state.hour <= 4:
        market = _market_fill(state, option)
    elif option.get("sell") != "hold" and not tasks["water"] and not tasks["feed"]:
        extra = _market_sell(state, option)
        if extra:
            market = extra
            slot["midday_sold"] = True
    return sanitize({"farmer": farmer, "hands": hands, "market": market}, state)
