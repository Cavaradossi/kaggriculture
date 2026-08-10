from src.agent.constants import (
    SHED_CAPACITY, TOWN_CENTER_PRODUCTS, CROPS, STARTING_MONEY, SHOPS,
    MAX_SHOP_INSTANCES,
)
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.ledger.absorption import daily_absorption, unlocked_instance_count
from src.agent.consumption import LedgerValue, Provenance, Usage
# price_for is re-exported: tests/t2_ledger pins the LED-001 anchor through
# ledger.core, which stays the single public face of the ledger (BLUEPRINT §7).
from src.agent.lib.prices import price_for, price_path, sale_price_path, _MARKET  # noqa: F401

# Land economics — source: kaggriculture.py:82-83 (pinned 1.32.6).
LAND_ORDER = ["NE", "SW", "SE"]          # unlock order beyond NW
LAND_PRICES = [1000, 2000, 4000]         # cost of 1st/2nd/3rd extra quadrant
TILES_PER_QUADRANT = 25                   # boardSize=10 -> 5x5 per quadrant


_FIB = (1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987)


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
    """Exact cumulative same-day hire cost from the pinned interpreter."""
    h = max(0, int(h))
    return sum(_FIB[:h])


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


def score_candidate(c, opp_intervals=None):
    """MODELING 3.6 / BLUEPRINT E4: deterministic ledger clearable-value estimate
    + binding_constraint + shared procurement cost path. NOT a live reward.

    Animals are intentionally NOT scored here: the animal ledger rows are
    usage=score_only, so their numbers cannot enter param_grid (BLUEPRINT §13
    red line 2 / MODELING 3.5). Animal-carrying candidates are pruned upstream in
    param_grid before this is ever called.
    """
    p = c.params
    revenue, actions, seed_cost = 0.0, 0, 0.0
    n_land = max(0, int(p.get("buy_land", 0)))
    crop_tiles = dict(p.get("crops", {}))
    crop_tiles["WHEAT"] = crop_tiles.get("WHEAT", 0) + n_land * TILES_PER_QUADRANT
    fert_remaining = max(0, int(p.get("fert_buy", 0)))
    production = {}
    for crop, n in crop_tiles.items():
        spec = CROPS.get(crop)
        if not spec or n <= 0:
            continue
        if spec.get("ongoing"):
            cycles = 1
            base_qty = n * spec["max_yield"]
            seed_cost += n * spec["seed"]
            actions += n * (1 + spec["max_yield"] + spec["first_yield_day"])
        else:
            cycles = max(0, 30 // crop_cycle_days(crop))
            base_qty = n * cycles * crop_yield(crop, fertilized=False)
            seed_cost += n * cycles * spec["seed"]
            actions += n * cycles * (crop_cycle_days(crop) + 2)
        # One fertilizer application covers one crop-cycle opportunity.  It
        # cannot fertilize every tile merely because ``fert_buy > 0``.
        delta = max(0, crop_yield(crop, fertilized=True)
                    - crop_yield(crop, fertilized=False))
        opportunities = n * cycles
        used = min(fert_remaining, opportunities) if delta else 0
        fert_remaining -= used
        actions += used
        production[crop] = base_qty + used * delta

    # Town demand improves later quotes but never caps volume.  Until a full
    # sale schedule is represented, integrate the conservative no-recovery SELL
    # path once per product (not once per land tranche).
    for crop, qty in production.items():
        path = crop_sale_price_path(crop, int(qty))
        revenue += sum(path.value["path"]) if path else 0.0

    lifetime_production = sum(production.values())
    land_cost = sum(LAND_PRICES[:n_land])
    cost = seed_cost + land_cost
    cost += 30 * _hand_cost(p.get("hands", 0))
    wheat_buy = p.get("wheat_buy", 0)
    if wheat_buy:
        cost += sum(wheat_price_path(wheat_buy).value["path"])
    fert_buy = p.get("fert_buy", 0)
    if fert_buy:
        cost += sum(crop_price_path("FERTILIZER", fert_buy).value["path"])
    terminal_value = revenue - cost
    # "land" = board tiles used (max 100); distinct from shed_peak (lifetime
    # units produced), which is NOT a simultaneous-inventory bound. Land is the
    # real capacity that E5 (BUY_LAND) can relax.
    tiles_used = sum(crop_tiles.values())
    slack = {"action": 4000 - actions, "land": 100 - tiles_used,
             "market": 7200 - len(p.get("crops", {})),
             "cash": STARTING_MONEY - cost}

    binding = min(slack, key=lambda k: slack[k])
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
    return {"binding_constraint": binding, "clearable_revenue": revenue,
            "clearable_revenue_per_tile": revenue / max(1, tiles_used),
            "clearable_revenue_per_action": revenue / max(1, actions),
            "shared_procurement_cost_path": shared, "terminal_value": terminal_value,
            # Backward-compatible field name; this is a lifetime-production
            # upper bound until the day-indexed shed simulation lands.
            "shed_peak": lifetime_production,
            "lifetime_production": lifetime_production,
            "latest_commitment_day": p.get("latest_commitment_day", 1)}
