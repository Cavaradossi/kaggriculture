from src.agent.constants import (
    SHED_CAPACITY, TOWN_CENTER_PRODUCTS, CROPS, STARTING_MONEY, SHOPS,
    MAX_SHOP_INSTANCES, cumulative_hire_cost,
)
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.ledger.absorption import daily_absorption, unlocked_instance_count
from src.agent.consumption import LedgerValue, Provenance, Usage
# price_for is re-exported: tests/t2_ledger pins the LED-001 anchor through
# ledger.core, which stays the single public face of the ledger (BLUEPRINT §7).
from src.agent.lib.prices import price_for, price_path, sale_price_path, _MARKET  # noqa: F401
from src.agent.ledger.timeline import day_indexed_ledger, route_bounds
from src.agent.ledger.animal import animal_quota_row

# Land economics — source: kaggriculture.py:82-83 (pinned 1.32.6).
LAND_ORDER = ["NE", "SW", "SE"]          # unlock order beyond NW
LAND_PRICES = [1000, 2000, 4000]         # cost of 1st/2nd/3rd extra quadrant
TILES_PER_QUADRANT = 25                   # boardSize=10 -> 5x5 per quadrant


def check_shed_inequality(projected_shed, inbound, feed_reserve, buffer):
    """INV-004: projected_shed + inbound + feed_reserve <= capacity - buffer."""
    return (projected_shed + inbound + feed_reserve) <= (SHED_CAPACITY - buffer)

def absorption_row(product, day, unlocked_shops):
    return LedgerValue(
        value={"daily_absorption": daily_absorption(product, day, unlocked_shops)},
        provenance=Provenance.LEDGER,
        usage=Usage.SCORE,               # screening anchor only; never enters param_grid
    cap_id="CAP_TOWN_BOUNDARY",
    env_version=ENV_VERSION, source_hash=SOURCE_HASH,
)


# Offline scenario composition. Shops unlock WITH replacement in 1.32.6, so
# "all 8 distinct shops are live" is not just unlikely -- it is unreachable in
# practice (seed 0 finishes the season with 8 instances over 5 distinct shops).
# What survives is the MEAN: each of the MAX_SHOP_INSTANCES draws is uniform over
# SHOPS, so E[multiplicity of shop s] = MAX_SHOP_INSTANCES / len(SHOPS) = 1.
# One copy of every shop is therefore the *expected* composition at the cap --
# same list as the old _FULL_UNLOCK_SHOPS, but it now means "mean-field at cap",
# not "guaranteed variety". Any realized season is a draw around this point.
# The len(SHOPS) == MAX_SHOP_INSTANCES coincidence that makes this exact is
# pinned by tests/t2_ledger/test_absorption.py (asserts are forbidden here --
# ONLINE runs assert-free, see tools/boundary_scan.py).
_EXPECTED_SHOPS_AT_CAP = list(SHOPS.keys())


def _hand_cost(h):
    """Exact cumulative same-day hire cost from the pinned interpreter.

    HIRE-FIB-001: delegates to constants.cumulative_hire_cost. This module used
    to keep a 16-entry fib tuple of its own; three independent copies of the
    same ladder is how a 14-hand crew turned into a silent IndexError in the
    live order path.
    """
    return cumulative_hire_cost(h)


def crop_cycle_days(crop):
    """Tile occupancy of one non-ongoing crop cycle.

    ``max_yield_day`` is an age, not a duration.  A wheat planted on day d is
    harvested at age 4 and can be replanted afterwards, so the complete cycle
    occupies five calendar days (ages 0..4); carrot occupies four.
    """
    spec = CROPS[crop]
    if spec.get("ongoing"):
        return spec["first_yield_day"] + spec["interval"] * (spec["max_yield"] - 1) + 2
    units = 1
    window_start = (spec["max_yield_day"] + 1) // 2
    for age in range(window_start, spec["max_yield_day"] + 1):
        units = min(spec["max_yield"], units + 1)
        if units >= spec["max_yield"] and age >= spec["first_yield_day"]:
            return age + 1
    return spec["max_yield_day"] + 1


def crop_yield(crop, fertilized=False):
    """Reachable per-harvest yield under daily watering, matching the engine."""
    spec = CROPS[crop]
    if spec.get("ongoing"):
        return spec["max_yield"]
    window_start = (spec["max_yield_day"] + 1) // 2
    watering_events = spec["max_yield_day"] - window_start + 1
    increment = 2 if fertilized else 1
    return min(spec["max_yield"], 1 + watering_events * increment)


def crop_season_quantity(crop, tiles, season_days=30, fertilized=False):
    """Deterministic production quantity before route/logistics losses."""
    spec = CROPS[crop]
    tiles = max(0, int(tiles))
    if spec.get("ongoing"):
        return tiles * spec["max_yield"]
    cycles = max(0, int(season_days) // crop_cycle_days(crop))
    return tiles * cycles * crop_yield(crop, fertilized=fertilized)


def absorption_grid_row(product, unlocked_shops, day=20):
    """E4 grid entry (usage=QUOTA): concrete town absorption computed by
    daily_absorption (never the §3.4 table). Distinct from the score_only
    screening absorption_row (BLUEPRINT §6)."""
    return LedgerValue(
        value={"daily_absorption": daily_absorption(product, day, unlocked_shops),
               "scenario": "expected_at_cap", "day": day},
        provenance=Provenance.LEDGER, usage=Usage.QUOTA,
        cap_id="CAP_TOWN_BOUNDARY",
        env_version=ENV_VERSION, source_hash=SOURCE_HASH,
    )


def wheat_price_path(q, I0=None):
    """E4 grid entry (usage=QUOTA): wheat make-or-buy marginal price path."""
    p = _MARKET["WHEAT"]
    prices = price_path("WHEAT", q, I0)
    base = p["base"]
    return LedgerValue(
        {"avg_price": (sum(prices) / len(prices)) if prices else base,
         "marginal_price": prices[-1] if prices else base, "path": prices},
        Provenance.LEDGER, Usage.QUOTA, cap_id="MARKET_PARAMS",
        env_version=ENV_VERSION, source_hash=SOURCE_HASH,
    )


def crop_price_path(crop, q, I0=None):
    """E4 grid entry (usage=QUOTA): per-crop marginal make-or-sell price path.
    Only crops with a pinned ledger price formula (WHEAT, CARROT in _MARKET) are
    in E4 scope; others (TOMATO/STRAWBERRY/MELON) are E5/E7 market-depth search."""
    if crop not in _MARKET:
        return None
    p = _MARKET[crop]
    prices = price_path(crop, q, I0)
    base = p["base"]
    return LedgerValue(
        {"avg_price": (sum(prices) / len(prices)) if prices else base,
         "marginal_price": prices[-1] if prices else base, "path": prices},
        Provenance.LEDGER, Usage.QUOTA, cap_id="MARKET_PARAMS",
        env_version=ENV_VERSION, source_hash=SOURCE_HASH,
    )


def crop_sale_price_path(crop, q, I0=None):
    """Marginal sale path; inventory rises once for every successful SELL."""
    if crop not in _MARKET:
        return None
    p = _MARKET[crop]
    prices = sale_price_path(crop, q, I0)
    return LedgerValue(
        {"avg_price": (sum(prices) / len(prices)) if prices else p["base"],
         "marginal_price": prices[-1] if prices else p["base"], "path": prices},
        Provenance.LEDGER, Usage.QUOTA, cap_id="MARKET_PARAMS",
        env_version=ENV_VERSION, source_hash=SOURCE_HASH,
    )


def _expected_daily_absorption(product, day):
    """Mean-field daily absorption on `day`, accounting for the unlock RAMP.

    Only `unlocked_instance_count(day)` of the MAX_SHOP_INSTANCES draws exist
    yet, and each is uniform over SHOPS, so the shop term scales linearly in the
    instance count. The center term does not (it is live from step 0).
    """
    at_cap = daily_absorption(product, day, _EXPECTED_SHOPS_AT_CAP)
    center_only = daily_absorption(product, day, [])
    live = unlocked_instance_count(day)
    return center_only + (at_cap - center_only) * live / MAX_SHOP_INSTANCES


def _scenario_absorption(product, day=20):
    """Season-to-`day` town absorption for `product`. Used as the clearable cap.

    Was `daily_absorption(full 8 shops, day) * day`, which double-counted twice
    under 1.32.6: it charged the day-`day` rate to every earlier day (shops
    unlock one per 3 days, so the cap is not reached until day 24) and it
    inherited the deleted center ramp. Now it INTEGRATES the ramped expected
    rate. Horizon stays 20 days on purpose -- absorption is a clearable upper
    bound, so under-counting is the safe direction.
    """
    return sum(_expected_daily_absorption(product, d) for d in range(max(0, int(day))))


def _animal_schedule(animal_mix, season_days=30):
    """Day-indexed tasks, feed and joint products for the live E3 archetype."""
    tasks = [0 for _ in range(season_days)]
    inbound = {day: {} for day in range(season_days)}
    consumption = {day: {} for day in range(season_days)}
    production = {}
    total = sum(max(0, int(n)) for n in (animal_mix or {}).values())
    if total <= 0:
        return {"tasks": tasks, "inbound": inbound, "consumption": consumption,
                "production": production}

    # Four opening backpack operations plus BUILD/PLACE/FEED/CARE per animal.
    # Movement is represented by the shared route bound, not hidden here.
    tasks[0] += 4 + 4 * total
    consumption[0]["WHEAT"] = total
    for species, quantity in (animal_mix or {}).items():
        consumption[0][species] = max(0, int(quantity))
    for day in range(1, min(season_days, 29)):
        fed = day != 1  # verified financing bridge deliberately skips day-1 feed
        tasks[day] += 2 * total  # CARE + COLLECT_FERTILIZER
        if fed:
            tasks[day] += total
            consumption[day]["WHEAT"] = total
        inbound[day]["FERTILIZER"] = total
        production["FERTILIZER"] = production.get("FERTILIZER", 0) + total

    for species, raw_count in (animal_mix or {}).items():
        count = max(0, int(raw_count))
        row = animal_quota_row(species)
        if count <= 0 or row is None:
            continue
        spec = row.value
        pending_bonus = 0
        for day in range(min(season_days - 1, 29)):
            fed = day != 1
            next_day = day + 1
            since_first = next_day - int(spec["first_yield_day"])
            if since_first >= 0 and since_first % int(spec["interval_days"]) == 0:
                per_animal = min(int(spec["max_held"]),
                                 1 + (pending_bonus if fed else 0))
                harvest_day = day + 1
                if harvest_day < season_days and harvest_day <= 28:
                    product = spec["product"]
                    quantity = count * per_animal
                    inbound[harvest_day][product] = (
                        inbound[harvest_day].get(product, 0) + quantity
                    )
                    production[product] = production.get(product, 0) + quantity
                    tasks[harvest_day] += count
                pending_bonus = 0
            if fed:
                pending_bonus += 1
    return {"tasks": tasks, "inbound": inbound, "consumption": consumption,
            "production": production}


def _candidate_schedule(crop_tiles, fert_buy, season_days=30, animal_mix=None):
    """Explicit plant/water/harvest cohorts for the E4 screening crops.

    A harvested one-shot tile may be replanted later on the same game day, so
    repeated cohorts are generated from concrete plant/harvest dates rather
    than by dividing the season length by a lifecycle label.  The daily action
    spike is retained for the route/capacity gate below.
    """
    seed_orders = {day: [] for day in range(season_days)}
    inbound = {day: {} for day in range(season_days)}
    consumption = {day: {} for day in range(season_days)}
    tasks = [0 for _ in range(season_days)]
    production = {}
    fert_remaining = max(0, int(fert_buy))
    latest_commitment = 0
    for crop, raw_tiles in crop_tiles.items():
        tiles = max(0, int(raw_tiles))
        spec = CROPS.get(crop)
        if not spec or tiles <= 0:
            continue
        production[crop] = 0
        if spec.get("ongoing"):
            final_yield_day = (spec["first_yield_day"]
                               + spec["interval"] * (spec["max_yield"] - 1))
            if final_yield_day > season_days - 2:
                continue
            seed_orders[0].append(["BUY_SEED", crop, tiles])
            tasks[0] += 2 * tiles
            # Water every other day is the minimum survival schedule. Include
            # all planned-yield days as well, then harvest once at the cap.
            water_days = set(range(1, final_yield_day + 1, 2))
            water_days.update(spec["first_yield_day"] + spec["interval"] * k
                              for k in range(spec["max_yield"]))
            for day in water_days:
                tasks[day] += tiles
            tasks[final_yield_day] += tiles
            qty = tiles * spec["max_yield"]
            inbound[final_yield_day][crop] = qty
            production[crop] += qty
            continue

        harvest_age = crop_cycle_days(crop) - 1
        window_start = (spec["max_yield_day"] + 1) // 2
        plant_day = 0
        while plant_day + harvest_age <= season_days - 2:
            harvest_day = plant_day + harvest_age
            seed_orders[plant_day].append(["BUY_SEED", crop, tiles])
            tasks[plant_day] += 2 * tiles
            for day in range(plant_day + 1, harvest_day + 1):
                age = day - plant_day
                if age % 2 == 0 or age >= window_start:
                    tasks[day] += tiles
            tasks[harvest_day] += tiles
            used = min(fert_remaining, tiles)
            fert_remaining -= used
            if used:
                fert_day = plant_day + window_start
                tasks[fert_day] += used
                consumption[fert_day]["FERTILIZER"] = (
                    consumption[fert_day].get("FERTILIZER", 0) + used
                )
            base = crop_yield(crop, fertilized=False)
            bonus = crop_yield(crop, fertilized=True) - base
            qty = tiles * base + used * bonus
            inbound[harvest_day][crop] = inbound[harvest_day].get(crop, 0) + qty
            production[crop] += qty
            latest_commitment = max(latest_commitment, plant_day)
            # Replant after harvesting later on the same day. The action spike
            # is visible in tasks[day] and can make the cohort infeasible.
            plant_day = harvest_day
    animals = _animal_schedule(animal_mix or {}, season_days)
    for day in range(season_days):
        tasks[day] += animals["tasks"][day]
        for item, quantity in animals["inbound"][day].items():
            inbound[day][item] = inbound[day].get(item, 0) + quantity
        for item, quantity in animals["consumption"][day].items():
            consumption[day][item] = consumption[day].get(item, 0) + quantity
    for item, quantity in animals["production"].items():
        production[item] = production.get(item, 0) + quantity
    return {
        "seed_orders": seed_orders, "inbound": inbound,
        "consumption": consumption, "tasks": tasks,
        "production": production, "fertilizer_unused": fert_remaining,
        "latest_commitment_day": latest_commitment,
    }


def _mean_field_shop_schedule(season_days=30):
    """Deterministic nominal unlock path; not a claim about a realized seed."""
    shops = list(SHOPS)
    return {day: shops[:unlocked_instance_count(day)] for day in range(season_days)}


def _timeline_score(params, crop_tiles, opp_intervals=None):
    animal_mix = dict(params.get("animals", {}))
    schedule = _candidate_schedule(crop_tiles, params.get("fert_buy", 0),
                                   animal_mix=animal_mix)
    day_orders = {}
    produced = sorted(schedule["production"])
    for day in range(30):
        turns = []
        for hour in range(24):
            queue = [] if hour == 0 else [["SELL", crop, 8] for crop in produced]
            if hour == 0:
                if day == 0:
                    if not animal_mix:
                        queue.extend([["BUY_LAND"] for _ in range(max(0, int(params.get("buy_land", 0))))])
                    for species, quantity in sorted(animal_mix.items()):
                        if quantity:
                            queue.append(["BUY_ANIMAL", species, int(quantity)])
                    wheat = max(0, int(params.get("wheat_buy", 0)))
                    fert = max(0, int(params.get("fert_buy", 0)))
                    if animal_mix:
                        wheat += sum(int(n) for n in animal_mix.values())
                    if wheat:
                        queue.append(["BUY_PRODUCT", "WHEAT", wheat])
                    if fert:
                        queue.append(["BUY_PRODUCT", "FERTILIZER", fert])
                elif animal_mix:
                    queue.append(["SELL", "FERTILIZER", 8])
                    if day != 1:
                        queue.append(["BUY_PRODUCT", "WHEAT",
                                      sum(int(n) for n in animal_mix.values())])
                hires = (4 if animal_mix and day == 0 else
                         min(max(0, int(params.get("hands", 0))), max(1, day))
                         if animal_mix else max(0, int(params.get("hands", 0))))
                queue.extend([["HIRE"] for _ in range(hires)])
            if hour == 1:
                queue.extend(schedule["seed_orders"].get(day, ()))
            turns.append(queue)
        day_orders[day] = turns

    initial_market = {item: data["I0"] for item, data in _MARKET.items()}
    if opp_intervals:
        for item, lv in opp_intervals.items():
            if item not in initial_market:
                continue
            buy = lv.value.get("Q_buy_opp", (0, 0))
            sell = lv.value.get("Q_sell_opp", (0, 0))
            net_buy = int((buy[0] + buy[1] - sell[0] - sell[1]) / 2)
            initial_market[item] -= net_buy

    ledger = day_indexed_ledger(
        market_inventory=initial_market,
        day_orders=day_orders,
        day_inbound=schedule["inbound"],
        day_consumption={d: goods for d, goods in schedule["consumption"].items() if goods},
        day_shops=_mean_field_shop_schedule(),
    )
    hands = max(0, int(params.get("hands", 0)))
    active_hands = [(4 if animal_mix and day == 0 else
                     min(hands, max(1, day)) if animal_mix else hands)
                    for day in range(30)]
    route_days = [route_bounds(task_count, 1 + active_hands[day], 0.510)
                  for day, task_count in enumerate(schedule["tasks"])]
    # HIRE is processed after unit actions at hour 0, so each new hand has 23
    # usable turns that day; only the farmer has all 24.
    capacities = [24 + 23 * value for value in active_hands]
    route_violations = [day for day, bounds in enumerate(route_days)
                        if bounds["nominal"] > capacities[day]]
    buy_failures = [failure for failure in ledger["failed_orders"]
                    if failure.get("op") != "SELL"]
    violations = []
    if buy_failures:
        violations.append("cash_or_order_execution")
    if ledger["overflow"]:
        violations.append("shed_capacity")
    if route_violations:
        violations.append("nominal_route_capacity")
    max_orders = max((len(queue) for turns in day_orders.values() for queue in turns),
                     default=0)
    return ledger, schedule, route_days, route_violations, violations, max_orders


def _fast_score_candidate(c):
    """Cheap online fallback; the detailed timeline is offline-only."""
    p = c.params
    tiles = sum(int(v) for v in p.get("crops", {}).values())
    land = max(0, int(p.get("buy_land", 0)))
    revenue = 0.0
    actions = 0
    for crop, n in p.get("crops", {}).items():
        if crop not in CROPS:
            continue
        qty = crop_season_quantity(crop, int(n), fertilized=False)
        path = crop_sale_price_path(crop, qty)
        revenue += sum(path.value["path"]) if path else 0.0
        actions += max(1, int(n))
    cost = sum(LAND_PRICES[:land]) + 30 * _hand_cost(p.get("hands", 0))
    return {"binding_constraint": "online-proxy", "constraint_slack": {},
            "clearable_revenue": revenue,
            "clearable_revenue_per_tile": revenue / max(1, tiles),
            "clearable_revenue_per_action": revenue / max(1, actions),
            "shared_procurement_cost_path": {}, "terminal_value": revenue - cost,
            "terminal_balance": STARTING_MONEY + revenue - cost,
            "min_cash_balance": STARTING_MONEY - cost,
            "cash_path": [], "daily_sales": revenue,
            "shed_peak": 0, "shed_overflow": 0, "lifetime_production": 0,
            "sale_timing_value_gap": 0, "latest_commitment_day": 1,
            "route_days": [], "route_violation_days": [], "feasible": True,
            "violations": [], "uncertain": ["online_proxy"],
            "ledger_schema_version": 1}


def score_candidate(c, opp_intervals=None, detailed=True):
    """MODELING 3.6 / BLUEPRINT E4: deterministic ledger clearable-value estimate
    + binding_constraint + shared procurement cost path. NOT a live reward.

    Animal candidates use quota-promoted rows derived from the same verified
    capability anchors and run through this exact cash/shed/task timeline.
    """
    if not detailed:
        return _fast_score_candidate(c)
    p = c.params
    n_land = max(0, int(p.get("buy_land", 0)))
    crop_tiles = dict(p.get("crops", {}))
    crop_tiles["WHEAT"] = crop_tiles.get("WHEAT", 0) + n_land * TILES_PER_QUADRANT
    ledger, schedule, route_days, route_violations, violations, max_orders = _timeline_score(
        p, crop_tiles, opp_intervals=opp_intervals,
    )
    production = schedule["production"]
    lifetime_production = sum(production.values())
    actions = sum(schedule["tasks"])
    revenue = ledger["sales_revenue"]
    terminal_balance = ledger["terminal_cash"][0]
    terminal_value = terminal_balance - STARTING_MONEY
    tiles_used = sum(crop_tiles.values())
    animal_mix = dict(p.get("animals", {}))
    hands = max(0, int(p.get("hands", 0)))
    capacities = [24 + 23 * (4 if animal_mix and day == 0 else
                             min(hands, max(1, day)) if animal_mix else hands)
                  for day in range(len(route_days))]
    route_slack = min(capacities[index] - day["nominal"]
                      for index, day in enumerate(route_days))
    slack = {"action": route_slack, "land": 100 - tiles_used,
             "market": 10 - max_orders,
             "cash": ledger["min_cash"],
             "shed": SHED_CAPACITY - ledger["shed_peak"]}
    capacity = max(capacities)
    normalized = {
        "action": slack["action"] / max(1, capacity),
        "land": slack["land"] / 100,
        "market": slack["market"] / 10,
        "cash": slack["cash"] / STARTING_MONEY,
        "shed": slack["shed"] / SHED_CAPACITY,
    }
    binding = min(normalized, key=lambda k: normalized[k])
    shared = {}
    # Opponent net BUY per product, in units removed from shared market
    # inventory. Captured here so our OWN procurement paths below can start from
    # the opponent-adjusted inventory instead of discarding the signal.
    opp_net_buy = {}
    if opp_intervals:
        for prod, lv in opp_intervals.items():
            # Defensive: opponent intervals may cover products that have no pinned
            # price formula. Without one we cannot price the inventory shift, so
            # skip rather than KeyError on _MARKET[prod].
            if prod not in _MARKET:
                continue
            qb, qs = lv.value["Q_buy_opp"], lv.value["Q_sell_opp"]
            net = (qb[0] + qb[1]) / 2 - (qs[0] + qs[1]) / 2   # >0 = opponent net buyer
            # A net BUY removes units from the shared pool (kaggriculture.py:648),
            # and price_for decreases in inventory below I0, so the effective
            # inventory must go DOWN for our price to go UP.
            opp_net_buy[prod] = int(net)
            path = crop_price_path(prod, 1, I0=_MARKET[prod]["I0"] - int(net))
            if path is None:
                continue
            shared[prod] = path.value["path"]
    wheat_buy = p.get("wheat_buy", 0)
    fert_buy = p.get("fert_buy", 0)
    # Our own procurement is priced from the opponent-adjusted inventory: MERGE
    # both signals rather than letting our own quantity overwrite the opponent
    # one (the overwrite silently dropped the opponent path in exactly the case
    # where shared-pool competition matters most).
    if wheat_buy:
        i0 = _MARKET["WHEAT"]["I0"] - opp_net_buy.get("WHEAT", 0)
        shared["WHEAT"] = wheat_price_path(wheat_buy, I0=i0).value["path"]
    if fert_buy:
        i0 = _MARKET.get("FERTILIZER", {}).get("I0", 0) - opp_net_buy.get("FERTILIZER", 0)
        fp = crop_price_path("FERTILIZER", fert_buy, I0=i0)
        shared["FERTILIZER"] = fp.value["path"] if fp is not None else []
    concentrated = 0
    for crop, qty in production.items():
        path = crop_sale_price_path(crop, int(qty))
        concentrated += sum(path.value["path"]) if path else 0
    return {"binding_constraint": binding, "constraint_slack": slack,
            "clearable_revenue": revenue,
            "clearable_revenue_per_tile": revenue / max(1, tiles_used),
            "clearable_revenue_per_action": revenue / max(1, actions),
            "shared_procurement_cost_path": shared, "terminal_value": terminal_value,
            "terminal_balance": terminal_balance,
            "min_cash_balance": ledger["min_cash"],
            "cash_path": [row["cash"][0] for row in ledger["days"]],
            "daily_sales": ledger["sales_revenue"],
            "shed_peak": ledger["shed_peak"], "shed_overflow": ledger["overflow"],
            "lifetime_production": lifetime_production,
            "sale_timing_value_gap": revenue - concentrated,
            "latest_commitment_day": schedule["latest_commitment_day"],
            "route_days": route_days, "route_violation_days": route_violations,
            "feasible": not violations, "violations": violations,
            "uncertain": ["realized_shop_unlocks", "weed_workload", "task_geometry"],
            "ledger_schema_version": ledger["schema_version"]}
