from src.agent.constants import (
    SHED_CAPACITY, TOWN_CENTER_PRODUCTS, CROPS, STARTING_MONEY, SHOPS,
    MAX_SHOP_INSTANCES,
)
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.ledger.absorption import daily_absorption, unlocked_instance_count
from src.agent.consumption import LedgerValue, Provenance, Usage
# price_for is re-exported: tests/t2_ledger pins the LED-001 anchor through
# ledger.core, which stays the single public face of the ledger (BLUEPRINT §7).
from src.agent.lib.prices import price_for, price_path, _MARKET  # noqa: F401

# Land economics — source: kaggriculture.py:82-83 (pinned 1.32.6).
LAND_ORDER = ["NE", "SW", "SE"]          # unlock order beyond NW
LAND_PRICES = [1000, 2000, 4000]         # cost of 1st/2nd/3rd extra quadrant
TILES_PER_QUADRANT = 25                   # boardSize=10 -> 5x5 per quadrant


# Hired-hand cost is NOT a ledger price (no market formula exists for it).
# Conservative proxy used ONLY by E4 score_candidate; replace with a verified
# figure when one becomes available.
HAND_COST_PER_UNIT = 100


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
    return h * HAND_COST_PER_UNIT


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
    revenue, shed_peak, actions = 0.0, 0, 0
    # CAP_ONGOING_FERT_CAP: +2/tile yield if fed+watered (proxy; see HAND_COST note).
    fert_bonus = 2 if p.get("fert_buy", 0) > 0 else 0
    for crop, n in p.get("crops", {}).items():
        spec = CROPS.get(crop)
        if not spec:
            continue
        cycles = max(0, (30 - spec["first_yield_day"]) // spec["max_yield_day"])
        max_yield = spec["max_yield"] + fert_bonus
        qty = n * cycles * max_yield
        # Clearable quantity bounded by full-season town absorption (ledger-derived).
        clearable = min(qty, _scenario_absorption(crop))
        path = crop_price_path(crop, int(clearable))
        crop_rev = sum(path.value["path"]) if path else clearable * spec.get("base_value", 0)
        revenue += crop_rev
        shed_peak += qty
        actions += n * spec["max_yield_day"]

    # --- E5: BUY_LAND as a knob (MODELING L2c) ---
    # Screening estimate: assumes the extra quadrant is planted to WHEAT at the
    # same intensity. The live planner now wires this (planner_day raises
    # plant_caps["WHEAT"] by TILES_PER_QUADRANT and market_planner buys the extra
    # seeds + emits BUY_LAND on bootstrap), so this is an optimistic upper bound
    # (it omits the extra WHEAT seed cost), not a realized reward.
    n_land = p.get("buy_land", 0)
    land_cost = 0
    if n_land:
        extra_tiles = n_land * TILES_PER_QUADRANT
        ws = CROPS["WHEAT"]
        w_cycles = max(0, (30 - ws["first_yield_day"]) // ws["max_yield_day"])
        w_max = ws["max_yield"] + fert_bonus
        extra_qty = extra_tiles * w_cycles * w_max
        extra_clear = min(extra_qty, _scenario_absorption("WHEAT"))
        wp = crop_price_path("WHEAT", int(extra_clear))
        revenue += sum(wp.value["path"]) if wp else extra_clear * ws.get("base_value", 0)
        shed_peak += extra_qty
        actions += extra_tiles * ws["max_yield_day"]
        land_cost = sum(LAND_PRICES[:n_land])   # cumulative land cost

    cost = p.get("seed_cost", 0) + land_cost
    cost += _hand_cost(p.get("hands", 0))
    wheat_buy = p.get("wheat_buy", 0)
    if wheat_buy:
        cost += wheat_buy * wheat_price_path(wheat_buy).value["avg_price"]
    fert_buy = p.get("fert_buy", 0)
    if fert_buy:
        cost += fert_buy * 100  # FERTILIZER unit price proxy (not ledger-derived)
    terminal_value = revenue - cost
    # "land" = board tiles used (max 100); distinct from shed_peak (lifetime
    # units produced), which is NOT a simultaneous-inventory bound. Land is the
    # real capacity that E5 (BUY_LAND) can relax.
    tile_count = sum(p.get("crops", {}).values())
    tiles_used = sum(p.get("crops", {}).values()) + n_land * TILES_PER_QUADRANT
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
        # Fall back to the flat unit proxy when no pinned formula exists. NOTE:
        # the `cost` term above still uses the flat 100 proxy on purpose -- that
        # number feeds terminal_value/param_grid, and repricing it here would
        # move the reward, which is out of E6 scope.
        shared["FERTILIZER"] = (fp.value["path"] if fp is not None
                                else [100] * fert_buy)
    return {"binding_constraint": binding, "clearable_revenue": revenue,
            "clearable_revenue_per_tile": revenue / max(1, shed_peak),
            "clearable_revenue_per_action": revenue / max(1, actions),
            "shared_procurement_cost_path": shared, "terminal_value": terminal_value,
            "shed_peak": shed_peak, "latest_commitment_day": p.get("latest_commitment_day", 1)}

