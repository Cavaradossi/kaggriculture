"""Joint day-option teacher. Offline; not imported by policy.py.

Land, crew, animals, crops, and sell timing are one vector. A 3-day forward
uses pinned engine costs (hire fib, land prices, shed 100, plant-day water,
unfed escape). Score is predicted game-margin, not own cash.
"""
from __future__ import annotations

from copy import deepcopy

from src.agent.constants import (
    ANIMAL_COST, CROPS, LAND_PRICES, SHED_CAPACITY, WORKING_CAPITAL,
)
from tools.micro_teacher import hire_cost

AXES = ("land", "hire", "cows", "sheep", "wheat", "strawberry", "melon", "sell")
SELL_MODES = ("hold", "harvest_sell", "dump")
HORIZON_DAYS = 3
TASKS_PER_UNIT = 8


def empty_option(**overrides):
    opt = {
        "land": 0,
        "hire": 0,
        "cows": 0,
        "sheep": 0,
        "wheat": 0,
        "strawberry": 0,
        "melon": 0,
        "sell": "harvest_sell",
    }
    opt.update(overrides)
    return opt


def crew_for_load(state, option=None):
    """Hands needed so water+feed fit in one day. Not a strategy.json cap."""
    opt = option or {}
    plants = (
        max(int(state.get("wheat", 0) or 0), int(opt.get("wheat", 0) or 0))
        + max(int(state.get("strawberry", 0) or 0), int(opt.get("strawberry", 0) or 0))
        + max(int(state.get("melon", 0) or 0), int(opt.get("melon", 0) or 0))
    )
    herd = (
        max(int(state.get("cows", 0) or 0), int(opt.get("cows", 0) or 0))
        + max(int(state.get("sheep", 0) or 0), int(opt.get("sheep", 0) or 0))
    )
    load = max(0, plants) + max(0, herd)
    need = (load + TASKS_PER_UNIT - 1) // TASKS_PER_UNIT if load else 0
    want = max(int(opt.get("hire") or 0), need, 2 if load else 0)
    return max(0, min(int(want), 16))


def clamp_for_live_farm(state, option):
    """Drop commitments the current farm cannot execute this day.

    Feed before extra animals; crew before extra land; keep working cash.
    Hire follows water/feed load. Not a production cap table.
    """
    opt = empty_option(**{k: option.get(k, empty_option()[k]) for k in AXES})
    wheat = int(state.get("wheat", 0) or 0)
    crew = int(state.get("crew", 0) or 0)
    cows = int(state.get("cows", 0) or 0)
    shed_w = int((state.get("shed") or {}).get("WHEAT", 0) or 0)
    grain = wheat + shed_w
    if grain < 2:
        opt["cows"] = 0
        opt["sheep"] = 0
        opt["strawberry"] = 0
        opt["melon"] = 0
        opt["land"] = 0
        opt["wheat"] = max(int(opt["wheat"]), 4)
        opt["hire"] = max(int(opt["hire"]), 2)
        opt["sell"] = "hold"
    if wheat < 8:
        opt["strawberry"] = min(int(opt["strawberry"]), int(state.get("strawberry", 0) or 0))
        opt["melon"] = min(int(opt["melon"]), int(state.get("melon", 0) or 0))
    elif wheat < 16:
        opt["strawberry"] = min(int(opt["strawberry"]), max(int(state.get("strawberry", 0) or 0), 8))
        opt["melon"] = min(int(opt["melon"]), max(int(state.get("melon", 0) or 0), 8))
    opt["hire"] = max(int(opt["hire"]), crew_for_load(state, opt))
    paid = int(state.get("paid_land", 0) or 0)
    cash = float(state.get("cash", 0) or 0)
    if int(opt["hire"]) < 3 and crew < 3:
        opt["land"] = 0
    if paid >= 2:
        opt["land"] = 0
    elif paid == 0 and wheat < 12:
        opt["land"] = 0
    elif paid == 1 and wheat < 16:
        opt["land"] = 0
    if int(opt["land"]) and paid < 2:
        if cash - float(LAND_PRICES[paid]) < WORKING_CAPITAL:
            opt["land"] = 0
    if cows + int(opt["cows"]) > wheat + shed_w:
        opt["cows"] = max(0, wheat + shed_w - cows)
    berry_cost = int(opt["strawberry"]) * int(CROPS["STRAWBERRY"]["seed"])
    melon_cost = int(opt["melon"]) * int(CROPS["MELON"]["seed"])
    if cash - berry_cost < WORKING_CAPITAL + 400:
        opt["strawberry"] = 0
    if cash - melon_cost < WORKING_CAPITAL + 400:
        opt["melon"] = 0
    if cash < WORKING_CAPITAL + 200:
        opt["land"] = 0
        opt["cows"] = 0
        opt["sheep"] = 0
        opt["strawberry"] = 0
        opt["melon"] = 0
    berry_tiles = int(state.get("strawberry", 0) or 0)
    if (berry_tiles >= 4 and opt["sell"] == "hold"
            and int(state.get("opp_near_sell", 0) or 0) < 6):
        opt["sell"] = "harvest_sell"
    return opt


def joint_catalog():
    """Coupled board-scale bundles. Not a strategy.json cap table."""
    return [
        empty_option(hire=3, wheat=12, sell="hold"),
        empty_option(hire=4, wheat=20, sell="hold"),
        empty_option(hire=5, wheat=25, sell="harvest_sell"),
        empty_option(hire=6, wheat=25, cows=2, sell="hold"),
        empty_option(land=1, hire=6, wheat=18, strawberry=6, sell="harvest_sell"),
        empty_option(land=1, hire=8, wheat=25, strawberry=10, melon=6, sell="harvest_sell"),
        empty_option(land=1, hire=7, wheat=20, melon=8, sell="harvest_sell"),
        empty_option(hire=6, wheat=16, strawberry=8, sell="harvest_sell"),
        empty_option(hire=6, wheat=16, strawberry=4, melon=8, sell="harvest_sell"),
        empty_option(hire=8, wheat=20, strawberry=12, melon=8, sell="dump"),
        empty_option(hire=4, wheat=20, sell="dump"),
        empty_option(hire=0, sell="dump"),
        empty_option(hire=1, wheat=4, sell="harvest_sell"),
        empty_option(land=1, hire=0, wheat=8, strawberry=4, sell="harvest_sell"),
        empty_option(hire=2, sheep=2, wheat=16, sell="harvest_sell"),
        empty_option(hire=5, cows=3, wheat=25, sell="hold"),
        empty_option(land=1, hire=8, wheat=25, strawberry=16, melon=8, sell="harvest_sell"),
        empty_option(land=1, hire=10, wheat=25, strawberry=20, melon=12, sell="harvest_sell"),
        empty_option(land=1, hire=10, wheat=22, strawberry=24, melon=10, sell="dump"),
        empty_option(hire=8, wheat=25, strawberry=16, melon=8, sell="harvest_sell"),
        empty_option(hire=10, wheat=25, strawberry=20, melon=12, sell="harvest_sell"),
    ]


def normalize_state(raw):
    shed = raw.get("shed") if isinstance(raw.get("shed"), dict) else {}
    return {
        "day": int(raw.get("day", 0) or 0),
        "cash": float(raw.get("cash", 0) or 0),
        "paid_land": min(3, max(0, int(raw.get("paid_land", 0) or 0))),
        "crew": max(0, int(raw.get("crew", 0) or 0)),
        "hires_today": max(0, int(raw.get("hires_today", 0) or 0)),
        "cows": max(0, int(raw.get("cows", 0) or 0)),
        "sheep": max(0, int(raw.get("sheep", 0) or 0)),
        "wheat": max(0, int(raw.get("wheat", 0) or 0)),
        "strawberry": max(0, int(raw.get("strawberry", 0) or 0)),
        "melon": max(0, int(raw.get("melon", 0) or 0)),
        "shed": {k: max(0, int(v or 0)) for k, v in shed.items()},
        "opp_cash": float(raw.get("opp_cash", 0) or 0),
        "opp_near_sell": max(0, int(raw.get("opp_near_sell", 0) or 0)),
        "remaining_days": max(0, 30 - int(raw.get("day", 0) or 0)),
        "prices": dict(raw.get("prices") or {}),
    }


def _price(state, item, default):
    try:
        return float(state["prices"].get(item, default) or default)
    except (TypeError, ValueError):
        return float(default)


def _shed_used(shed):
    return sum(max(0, int(v or 0)) for v in shed.values())


def _capacity(crew):
    return max(1, int(crew) + 1) * TASKS_PER_UNIT


def apply_joint_day(state, option):
    """One day of joint commitments using engine hire/land/shed/sell costs."""
    s = deepcopy(state)
    opt = empty_option(**{k: option.get(k, empty_option()[k]) for k in AXES})
    cash = s["cash"]
    shed = dict(s["shed"])
    crew = s["crew"]
    hires = s["hires_today"]
    paid = s["paid_land"]
    cows = s["cows"]
    sheep = s["sheep"]
    wheat = s["wheat"]
    berry = s["strawberry"]
    melon = s["melon"]
    opp = s["opp_cash"]

    if int(opt["land"]) and paid < 2:
        cost = LAND_PRICES[paid]
        if cash >= cost:
            cash -= cost
            paid += 1

    want_crew = int(opt["hire"])
    crew = 0
    hires = 0
    while crew < want_crew:
        cost = hire_cost(hires)
        if cash < cost:
            break
        cash -= cost
        hires += 1
        crew += 1

    want_cows = int(opt["cows"])
    want_sheep = int(opt["sheep"])
    for kind, need in (("COW", max(0, want_cows - cows)), ("SHEEP", max(0, want_sheep - sheep))):
        for _ in range(need):
            cost = ANIMAL_COST[kind]
            if cash < cost or _shed_used(shed) >= SHED_CAPACITY:
                break
            cash -= cost
            if kind == "COW":
                cows += 1
            else:
                sheep += 1

    for crop, nkey, bucket, have in (
        ("WHEAT", "wheat", "wheat", wheat),
        ("STRAWBERRY", "strawberry", "strawberry", berry),
        ("MELON", "melon", "melon", melon),
    ):
        want = max(0, int(opt[nkey]) - int(have))
        seed = CROPS[crop]["seed"]
        planted = 0
        for _ in range(want):
            if cash < seed:
                break
            cash -= seed
            planted += 1
        if bucket == "wheat":
            wheat += planted
        elif bucket == "strawberry":
            berry += planted
        else:
            melon += planted

    water_need = wheat + berry + melon
    feed_need = cows + sheep
    cap = _capacity(crew)
    overflow = max(0, water_need + feed_need - cap)
    if overflow:
        lost = min(wheat + berry + melon, overflow)
        take_m = min(melon, lost)
        melon -= take_m
        lost -= take_m
        take_b = min(berry, lost)
        berry -= take_b
        lost -= take_b
        wheat = max(0, wheat - lost)

    wheat_shed = int(shed.get("WHEAT", 0) or 0)
    fed = min(feed_need, wheat_shed)
    shed["WHEAT"] = wheat_shed - fed
    escaped = feed_need - fed
    if escaped > 0 and cows:
        lose = min(cows, escaped)
        cows -= lose
        escaped -= lose
    if escaped > 0:
        sheep = max(0, sheep - escaped)

    milk = cows
    wool = sheep
    wheat_out = max(0, wheat)
    berry_out = max(0, berry)
    melon_out = max(0, melon)
    room = max(0, SHED_CAPACITY - _shed_used(shed))
    for item, n in (
        ("WHEAT", wheat_out),
        ("STRAWBERRY", berry_out),
        ("MELON", melon_out),
        ("MILK", milk),
        ("WOOL", wool),
    ):
        take = min(n, room)
        if take:
            shed[item] = shed.get(item, 0) + take
            room -= take

    mode = opt["sell"]
    sold_value = 0.0
    if mode == "dump":
        frac = 1.0
    elif mode == "harvest_sell":
        frac = 0.5
    else:
        frac = 0.0
    keep_wheat = mode != "dump"
    for item, base in (
        ("MELON", 250), ("STRAWBERRY", 120), ("MILK", 160), ("WOOL", 200),
        ("WHEAT", 25),
    ):
        if item == "WHEAT" and keep_wheat:
            continue
        have = int(shed.get(item, 0) or 0)
        n = int(have * frac)
        if n <= 0:
            continue
        px = _price(s, item, base)
        cash += n * px
        sold_value += n * px
        shed[item] = have - n

    if mode == "dump" and s["opp_near_sell"] >= 6:
        # Shared-market glut: extra own sales can raise opponent more (Q52).
        opp += 1.05 * sold_value
    elif mode == "dump":
        opp += 0.05 * sold_value

    s.update({
        "cash": cash,
        "paid_land": paid,
        "crew": crew,
        "hires_today": 0,
        "cows": cows,
        "sheep": sheep,
        "wheat": wheat,
        "strawberry": berry,
        "melon": melon,
        "shed": shed,
        "opp_cash": opp,
        "day": s["day"] + 1,
        "remaining_days": max(0, s["remaining_days"] - 1),
    })
    return s


def rollout(state, option, days=HORIZON_DAYS):
    cur = normalize_state(state)
    path = [cur["cash"]]
    packed = empty_option(**{k: option.get(k, empty_option()[k]) for k in AXES})
    for step in range(int(days)):
        today = dict(packed)
        if step > 0:
            today["land"] = 0
        cur = apply_joint_day(cur, today)
        path.append(cur["cash"])
        if cur["cash"] < 0:
            break
    margin = cur["cash"] - cur["opp_cash"]
    return {
        "cash": cur["cash"],
        "opp_cash": cur["opp_cash"],
        "margin": margin,
        "cash_path": path,
        "cows": cur["cows"],
        "crew": cur["crew"],
        "paid_land": cur["paid_land"],
        "wheat": cur["wheat"],
        "shed_used": _shed_used(cur["shed"]),
        "option": empty_option(**{k: option.get(k) for k in AXES if k in option}),
    }


def choose(raw_state, catalog=None):
    state = normalize_state(raw_state)
    options = catalog if catalog is not None else joint_catalog()
    scored = []
    for opt in options:
        packed = empty_option(**{k: opt.get(k, empty_option()[k]) for k in AXES})
        report = rollout(state, packed)
        scored.append((report["margin"], report["cash"], packed["sell"], packed, report))
    scored.sort(key=lambda row: (row[0], -abs(row[1] - state["opp_cash"]), row[2]))
    best = scored[-1]
    return {
        "winner": best[3],
        "margin": best[0],
        "cash": best[1],
        "reports": [
            {"option": row[3], "margin": row[0], "cash": row[1]}
            for row in scored
        ],
    }
