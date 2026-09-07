from src.agent.constants import (
    ANIMALS, ANIMAL_COST, CROPS, MAX_MARKET_ORDERS, SHED_CAPACITY, PRODUCTS,
    LAND_PRICES, HANDS_PER_DAY, TILES_PER_QUADRANT, SELL_PRICE_FLOOR_FRAC,
    WORKING_CAPITAL, hire_cost, FERTILIZE_CROPS, is_production_day,
    is_fertilizer_day, TURNS_PER_DAY,
)

# How far ahead the FERTILIZER reserve looks when deciding what NOT to sell.
# One strawberry settle window is 3 days wide (engine:468) and its interval is 2,
# so a 4-day horizon covers the next window for every tile without hoarding.
FERT_STOCK_DAYS = 4

# From this day on, dump the shed at any price: reward is final money, so goods
# still on hand at the final turn are worth exactly nothing.
LIQUIDATE_FROM_DAY = 28

# Opponent-aware sell-HOLD (L3 e6_consumer) only withholds a crop when its quote
# is already SOFT (below this fraction of base), i.e. the opponent is actively
# crashing that market. If the price is still healthy we sell and capture it --
# holding a high-quoting crop would just forfeit revenue, not protect anything.
HOLD_SOFT_FRAC = 0.85

PHASES = (
    ("opening", 0, 5),
    ("expansion", 5, 12),
    ("production", 12, 27),
    ("liquidation", 27, 30),
)


from src.agent.capability import CAP_ID
from src.agent.ledger.core import check_shed_inequality
from src.agent.ledger.absorption import daily_absorption
from src.agent.strategy import is_enabled as strategy_is_enabled, params as strategy_params
from src.agent import strategy as _strategy
from src.agent.planner_day import milk_inventory_hold_state

# Hire pricing comes from constants.hire_cost (HIRE-FIB-001). This module used to
# carry its OWN 11-entry copy of the fib table; when HANDS_PER_DAY was raised to
# 14 the copy went out of range, IndexError propagated into policy.agent's ONLINE
# catch-all, and the agent silently PASSed every turn from day 12 on.

# Hires are emitted at most this many per turn. The engine honours only
# MAX_MARKET_ORDERS (10) orders per turn, and hour 0 also has to fit the
# FERTILIZER sale, BUY_LAND, the animals' WHEAT feed and BUY_ANIMAL. A 12-hire
# morning would fill the queue and silently drop the feed order, starving the
# herd. Hires are therefore spread over the opening hours of the day: a hand
# hired at hour 3 still works the remaining 21 turns.
HIRE_ORDERS_PER_TURN = 5
# Last hour at which hiring is still worth the wage (hands are wiped nightly).
HIRE_LAST_HOUR = 5


def _milk_inventory_hold_blocks_sell(state, item, liquidate):
    if item != "MILK" or liquidate:
        return False
    try:
        return bool(milk_inventory_hold_state(state).get("triggered"))
    except Exception:
        return False


def _dead_stock_min_quote():
    params = _strategy.params(_strategy.L_DEAD_STOCK_SELL)
    try:
        return float(params.get("min_quote", 1))
    except (TypeError, ValueError):
        return 1.0


def _append_dead_stock_sells(orders, state, plan, feed_reserve, fert_reserve):
    """Fill leftover market slots with shed goods the cadence did not sell."""
    if not _strategy.is_enabled(_strategy.L_DEAD_STOCK_SELL):
        return orders
    try:
        day = int(getattr(state, "day", 0) or 0)
    except (TypeError, ValueError):
        day = 0
    if day >= LIQUIDATE_FROM_DAY:
        return orders
    if len(orders) >= MAX_MARKET_ORDERS:
        return orders
    planned = {}
    for row in orders:
        if not (isinstance(row, list) and row and row[0] == "SELL" and len(row) >= 3):
            continue
        item = row[1]
        try:
            planned[item] = planned.get(item, 0) + int(row[2])
        except (TypeError, ValueError):
            continue
    min_quote = _dead_stock_min_quote()
    extras = []
    for item in PRODUCTS:
        try:
            have = int(state.shed().get(item, 0) or 0)
        except (TypeError, ValueError):
            have = 0
        if item == "WHEAT" and plan.get("enable_animals"):
            have = max(0, have - int(feed_reserve or 0))
        if item == "FERTILIZER":
            have = max(0, have - int(fert_reserve or 0))
        leftover = have - int(planned.get(item, 0) or 0)
        if leftover <= 0:
            continue
        if _milk_inventory_hold_blocks_sell(state, item, False):
            continue
        try:
            quote = float(state.price(item))
        except (TypeError, ValueError):
            quote = 0.0
        if quote <= min_quote:
            continue
        extras.append((quote * leftover, item, leftover))
    extras.sort(reverse=True)
    filled = list(orders)
    for _value, item, leftover in extras:
        if len(filled) >= MAX_MARKET_ORDERS:
            break
        filled.append(["SELL", item, leftover])
    return filled

# A crop dies after 2 consecutive unwatered days (kaggriculture.py:770), so the
# sustained farm size is bounded by how many tiles the actors can water: each
# tile needs ~1 WATER per 2 days. With H actors that is ~2*H tiles. Buying more
# seeds than that just loses them to WEED. Within that budget we favour
# high-value ONGOING crops (they yield repeatedly from one planting) and keep a
# wheat floor for early cash + animal feed.

# Sell at most this many units of a product per turn. Dumping the whole shed
# each turn craters the market price (T is small for every crop); selling to
# match town/shop consumption keeps the price near base and is what the strong
# opponents do. The INV-004 proactive flush still liquidates the FULL shed when
# it is near capacity (to avoid end-of-day discard), so this cap only shapes
# the steady-state cadence.
SELL_CAP_PER_TURN = 16
FEED_STOCK_DAYS = 3

# A quadrant's worth of WHEAT, funded before anything else. Wheat is the cash
# ENGINE: 10/seed, 4-day cycle, 4 units at base 25 => ~10x return per cycle,
# and its "log" price curve never gluts. Melon is worth more per tile-day but
# locks capital for 10 days; funding melon first left the farm with 6 cash and
# therefore NO HANDS (hiring needs a 300 reserve) for 13 straight days -- one
# actor instead of nine. Cash flow before capital gains.
WHEAT_ENGINE_TILES = 25

# Never spend the farm below this at the seed counter. The next morning has to
# afford 8 hires (54) plus a margin; running dry is what silently disabled the
# entire hand-hiring system.
# Crops served after the wheat engine, best net-value-per-tile-day first
# (MELON 118.3 >> CARROT 28.3 > STRAWBERRY 23.8 > TOMATO 17.3). WHEAT then runs
# a second time to soak up whatever tiles and cash are left over.
_SEED_ORDER = ["MELON", "CARROT", "TOMATO", "STRAWBERRY", "WHEAT"]


def _cohort_sell_cap(state, item, quantity, opp_intervals, plan, liquidate):
    """Bound staged sales by live absorption and opponent pressure.

    This is deliberately a sell-side guard only. It never changes cap1 and it
    never blocks terminal liquidation. A shallow market with a confident
    opponent dump is allowed to wait; a healthy quote or a near deadline sells
    at the live absorption rate rather than dumping the whole cohort.
    """
    if (not plan.get("cohort_control") or liquidate
            or item not in PRODUCTS or quantity <= 0):
        return quantity
    shops = state.unlocked_shops() if hasattr(state, "unlocked_shops") else []
    absorption = daily_absorption(item, state.day, shops)
    turns_left = max(1, (TURNS_PER_DAY - int(getattr(state, "hour", 0))))
    per_turn = max(1, int((absorption * float(
        plan.get("cohort_sell_absorption_mult", 1.0)) + turns_left - 1
    ) // turns_left))
    price_ok = state.price_ratio(item) >= float(
        plan.get("cohort_price_floor", 0.65))
    opponent_dump = 0.0
    if opp_intervals:
        try:
            lv = opp_intervals.get(item)
            value = getattr(lv, "value", {}) or {}
            buys = value.get("Q_buy_opp", (0, 0))
            sells = value.get("Q_sell_opp", (0, 0))
            opponent_dump = (float(sells[0]) + float(sells[1])
                             - float(buys[0]) - float(buys[1])) / 2.0
        except (AttributeError, TypeError, ValueError, IndexError):
            opponent_dump = 0.0
    if opponent_dump >= float(plan.get("cohort_opponent_dump_threshold", 8)) and not price_ok:
        return 0
    if price_ok:
        # Capture a healthy quote now. Town absorption is a recovery budget,
        # not a sales quota; applying it while the market is healthy merely
        # strands inventory until terminal liquidation.
        return int(quantity)
    return min(int(quantity), per_turn)


def _free_tiles(state):
    """Count plantable tiles: unlocked, empty, not a shed-access square."""
    n = 0
    tiles = state.farm.get("tiles", [])
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            if tiles[y][x] is None and state.is_unlocked(x, y) \
                    and not state.is_shed_access(x, y):
                n += 1
    return n


def _allocate_seeds(state, caps, free_tiles, budget, priority=None):
    """How many EXTRA seeds to buy of each crop this morning.

    Bounded jointly by three real constraints, in this order:
      - the crop's cap (absorption-derived; see planner_day.decide),
      - tiles actually available to plant into,
      - cash on hand after the reserve.
    The mandatory WHEAT cash-engine floor is funded first. Remaining cash uses
    the plan's planting priority, so a land-specific crop mix is executable
    rather than merely aspirational. Returns {crop: n_to_buy}.
    """
    alloc = {}
    seeds = state.seeds()
    budget -= WORKING_CAPITAL
    if budget <= 0:
        return alloc

    def take(crop, tile_limit=None):
        """Buy up to `tile_limit` (or the crop cap) tiles worth of `crop`."""
        nonlocal free_tiles, budget
        if crop not in CROPS or free_tiles <= 0 or budget <= 0:
            return
        cap = int(caps.get(crop, 0))
        if cap <= 0:
            return
        # Planted tiles AND seeds already in the bag count against the cap,
        # otherwise we re-buy the same seed every morning and go broke.
        have = state.crop_count(crop) + int(seeds.get(crop, 0)) + alloc.get(crop, 0)
        want = min(cap - have, free_tiles)
        if tile_limit is not None:
            want = min(want, tile_limit - have)
        if want <= 0:
            return
        unit = CROPS[crop]["seed"]
        if unit > 0:
            want = min(want, int(budget // unit))
        if want <= 0:
            return
        alloc[crop] = alloc.get(crop, 0) + want
        budget -= want * unit
        free_tiles -= want

    take("WHEAT", WHEAT_ENGINE_TILES)   # cash engine first, always
    order = []
    for crop in list(priority or _SEED_ORDER) + list(_SEED_ORDER):
        if crop not in order:
            order.append(crop)
    for crop in order:
        take(crop)                      # then value crops, then wheat again
    return alloc

# Market ops whose committed units land in private["shed"] and are therefore
# rejected once the shed is full (kaggriculture.py _commit_unit:654,669).
# BUY_SEED is deliberately absent: seeds go to private["seeds"] and never touch
# the shed. SELL is the only op that frees shed room.
_SHED_INBOUND_OPS = ("BUY_PRODUCT", "BUY_ANIMAL")


def _shed_units(state):
    return sum(int(state.shed().get(p, 0)) for p in PRODUCTS)


def _backpack_inbound(state):
    """Units sitting in unit backpacks that _drop_inventories_to_shed pushes into
    the shed at end of day (kaggriculture.py:830-844). They are not in shed() yet,
    but they are committed inbound for INV-004 purposes: that drop clamps to the
    remaining room and then `del inv[item]`, so the overflow is silently DISCARDED.
    Reserving room for them is the whole point of the invariant.

    Sized off unit_inventories() because that is the list the engine's drop loop
    walks; counting hands instead would undercount, and stopping at the first
    empty backpack would undercount a unit that simply carries nothing.
    """
    total = 0
    for inv in state.unit_inventories():
        total += sum(int(n) for item, n in inv.items() if item in PRODUCTS and n > 0)
    return total


def _append_buy_land(orders, state, target_paid_land, money, land_reserve):
    """Append at most one BUY_LAND while keeping the purchase stage observable."""
    unlocked = list(state.farm.get("unlocked_quadrants", ["NW"]))
    target_paid_land = max(0, int(target_paid_land))
    land_buys = 0
    while (land_buys < 1
           and len(unlocked) < 1 + target_paid_land
           and (len(unlocked) - 1) < len(LAND_PRICES)):
        price = LAND_PRICES[len(unlocked) - 1]
        if money - price - land_reserve < 0:
            break
        orders.append(["BUY_LAND"])
        money -= price
        unlocked.append("X")
        land_buys += 1
    return money


def _feed_reserve(state, plan):
    """Shed WHEAT held for the next few animal-maintenance days."""
    if not plan.get("enable_animals"):
        return 0
    placed = _placed_animals(state)
    remaining_feed_days = max(0, 29 - int(state.day))
    target = placed * min(FEED_STOCK_DAYS, remaining_feed_days)
    backpack_wheat = sum(int(inv.get("WHEAT", 0)) for inv in state.unit_inventories())
    shed_target = max(0, target - backpack_wheat)
    return min(shed_target, int(state.shed().get("WHEAT", 0)))


def _fertilizer_reserve(state, plan):
    """Shed FERTILIZER held back for upcoming fertilizer days.

    Until now every collected unit was sold (see the `sale_items` branch below),
    which is a straight value leak: FERTILIZER is excluded from
    TOWN_CENTER_PRODUCTS and stocked by no shop, so it has no town sink and our
    own dumping walks its quote down toward 0.40*base. We were converting a
    240-per-unit input into ~40-70 of cash.

    The reserve is sized off REAL demand -- tiles that actually settle inside the
    next FERT_STOCK_DAYS days -- not off a flat guess, so a farm with no
    strawberries still liquidates exactly as it did before and the change stays
    neutral where it should be neutral.

    FERT-ONESHOT-001: the demand scan asks is_fertilizer_day, not
    is_production_day. The latter is a SETTLE predicate and answers False for
    every one-shot crop, so the moment any one-shot crop enters FERTILIZE_CROPS
    this loop would reserve nothing for it while the scheduler happily asked for
    it, and the sale branch below would dump the very stock that was about to be
    needed. FERTILIZE_CROPS is {STRAWBERRY} today, so the two predicates agree
    either way right now -- this is kept aligned so the reserve cannot silently
    disagree with the scheduler if that set changes. Keeping both sides on one
    shared predicate is the whole reason it lives in constants.
    """
    if not FERTILIZE_CROPS:
        return 0
    day = int(state.day)
    need = 0
    for y, row in enumerate(state.farm.get("tiles", [])):
        for x, tile in enumerate(row):
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            if tile.get("crop") not in FERTILIZE_CROPS:
                continue
            covered_to = int(tile.get("fertilized_until_day", -1))
            for d in range(day, day + FERT_STOCK_DAYS):
                if d <= covered_to:
                    continue
                if is_fertilizer_day(tile, d):
                    need += 1
                    break       # one unit covers this tile's next settle window
    backpack = sum(int(inv.get("FERTILIZER", 0)) for inv in state.unit_inventories())
    shed_target = max(0, need - backpack)
    return min(shed_target, int(state.shed().get("FERTILIZER", 0)))


def _placed_animals(state):
    return sum(1 for (_x, _y, tile) in state.animal_structures()
               if tile.get("animal"))


def _phase_for_day(day):
    for name, start, end in PHASES:
        if start <= int(day) < end:
            return name
    return None


def _phase_sell_limit(plan, state, key, default):
    if not plan.get("phase_policy"):
        return default
    phase = _phase_for_day(getattr(state, "day", 0))
    if phase is None:
        return default
    values = plan.get(key)
    if not isinstance(values, dict):
        return default
    try:
        value = int(values.get(phase, default))
    except (TypeError, ValueError):
        value = default
    return max(1, value)


def _inventory_total(state, item):
    return int(state.shed().get(item, 0)) + sum(
        int(inv.get(item, 0)) for inv in state.unit_inventories()
    )


def _liquidation_value(state, item, quantity):
    try:
        q = max(0, int(quantity))
    except (TypeError, ValueError):
        q = 0
    return q * state.price(item)


def _market_priority_value(state, item, quantity):
    """Immediate cash value used to order SELL slots when enabled."""
    try:
        q = max(0, int(quantity))
    except (TypeError, ValueError):
        q = 0
    return q * state.price(item)


def _opponent_visible_supply(state, product, lookahead_days):
    """Visible opponent units likely to reach market soon.

    This is a public-state forecast, not a belief model: mature yield already on
    opponent tiles or animal structures is counted, and near-mature one-shot /
    ongoing plants count their current held yield only. It intentionally ignores
    hidden sheds, backpacks, and opponent future actions.
    """
    total = 0
    for farm in state.opponent_farms():
        tiles = farm.get("tiles", [])
        if not isinstance(tiles, list):
            continue
        for row in tiles:
            if not isinstance(row, list):
                continue
            for tile in row:
                if not isinstance(tile, dict):
                    continue
                if tile.get("kind") == "PLANT" and tile.get("crop") == product:
                    spec = CROPS.get(product)
                    if spec is None:
                        continue
                    age = int(state.day) - int(tile.get("planted_day", 0) or 0)
                    if age + lookahead_days >= int(spec.get("first_yield_day", 0)):
                        total += max(0, int(tile.get("yield_units", 0) or 0))
                elif tile.get("kind") in ("COOP", "PASTURE"):
                    animal = tile.get("animal")
                    held = max(0, int(tile.get("yield_units", 0) or 0))
                    if animal == "COW" and product == "MILK":
                        total += held
                    elif animal == "SHEEP" and product == "WOOL":
                        total += held
                    elif animal == "GOOSE" and product == "EGG":
                        total += held
    return total


def _opponent_supply_pressure_caps(state, plan):
    if not plan.get("opponent_supply_pressure"):
        return {}, set()
    cfg = strategy_params(_strategy.L_OPPONENT_SUPPLY_PRESSURE)
    try:
        lookahead = max(0, int(cfg.get("lookahead_days", 1)))
        threshold = max(1, int(cfg.get("supply_threshold", 12)))
        healthy = float(cfg.get("healthy_price_ratio", 0.85))
        sell_cap = max(1, int(cfg.get("sell_cap", SELL_CAP_PER_TURN)))
    except (TypeError, ValueError):
        return {}, set()
    caps = {}
    priority = set()
    for item in list(cfg.get("products", [])):
        if item not in PRODUCTS:
            continue
        if int(state.shed().get(item, 0)) <= 0:
            continue
        if state.price_ratio(item) < healthy:
            continue
        if _opponent_visible_supply(state, item, lookahead) >= threshold:
            caps[item] = sell_cap
            priority.add(item)
    return caps, priority


def _supply_aware_macro_caps(state, plan):
    if not plan.get("supply_aware_macro_triggered"):
        return {}, set()
    cfg = strategy_params(_strategy.L_SUPPLY_AWARE_MACRO)
    product = cfg.get("product", "MELON")
    if product not in PRODUCTS:
        return {}, set()
    if int(state.shed().get(product, 0)) <= 0:
        return {}, set()
    try:
        healthy = float(cfg.get("healthy_price_ratio", 0.70))
        sell_cap = max(1, int(cfg.get("sell_cap", SELL_CAP_PER_TURN)))
    except (TypeError, ValueError):
        return {}, set()
    if state.price_ratio(product) < healthy:
        return {}, set()
    return {product: sell_cap}, {product}


def _pressure_exec_macro_caps(state, plan):
    macro = plan.get("pressure_exec_macro_state")
    if not (isinstance(macro, dict) and macro.get("triggered")):
        return {}, set()
    product = macro.get("product", "MELON")
    if product not in PRODUCTS:
        return {}, set()
    if int(state.shed().get(product, 0)) <= 0:
        return {}, set()
    try:
        sell_cap = max(1, int(macro.get("sell_cap", SELL_CAP_PER_TURN)))
    except (TypeError, ValueError):
        sell_cap = SELL_CAP_PER_TURN
    return {product: sell_cap}, {product}


def _priority_sale_value(state, plan, item, feed_reserve, fert_reserve):
    """Value of the sale this turn before the final guard chain runs."""
    q = int(state.shed().get(item, 0))
    if item == "WHEAT" and plan.get("enable_animals"):
        q = max(0, q - feed_reserve)
    if item == "FERTILIZER":
        q = max(0, q - fert_reserve)
    if q <= 0 or state.price_ratio(item) < SELL_PRICE_FLOOR_FRAC:
        return 0
    cap = _phase_sell_limit(plan, state, "phase_sell_cap", SELL_CAP_PER_TURN)
    return _market_priority_value(state, item, min(q, cap))


def _enforce_shed_inequality(orders, state, feed_reserve, buffer):
    """INV-004 on the ACTUAL emitted order list.

    _process_market walks the queue by index (kaggriculture.py:549), so a SELL at
    position i frees shed room before a BUY at position i+1 is quoted. A point
    check against the current shed would therefore be wrong in both directions:
    too strict after a big SELL, too loose after several BUYs. This walks the list
    in emission order, tracks projected occupancy, and drops any shed-inbound
    order that would break the invariant.

    Dropping (rather than clamping) matches the engine: _commit_unit returns False
    on a full shed and _process_market then kills the remainder of that order
    outright, so a doomed BUY only wastes one of maxMarketOrdersPerTurn slots.
    """
    projected = _shed_units(state) + _backpack_inbound(state)
    remaining = {p: int(state.shed().get(p, 0)) for p in PRODUCTS}
    kept = []
    for order in orders:
        op = order[0]
        if op == "SELL":
            item, n = order[1], int(order[2])
            sold = min(n, remaining.get(item, 0))
            remaining[item] = remaining.get(item, 0) - sold
            projected -= sold
        elif op in _SHED_INBOUND_OPS:
            n = int(order[2]) if len(order) >= 3 else 1
            if not check_shed_inequality(projected, n, feed_reserve, buffer):
                continue
            projected += n
        kept.append(order)
    return kept


def _inventory_control_sell_n(state, item, sell_n, liquidate):
    """Trim a SELL so later units do not walk too far down the sale curve."""
    if liquidate or sell_n <= 0:
        return sell_n
    if not _strategy.is_enabled(_strategy.L_INVENTORY_CONTROL):
        return sell_n
    params = _strategy.params(_strategy.L_INVENTORY_CONTROL)
    products = params.get("products") or []
    if products and item not in products:
        return sell_n
    try:
        min_frac = float(params.get("min_marginal_frac", 0.90))
        inv = int((state.market.get("inventory") or {}).get(item, 10000) or 10000)
    except (TypeError, ValueError):
        return sell_n
    from src.agent.lib.prices import sale_price_path
    path = sale_price_path(item, int(sell_n), I0=inv)
    if not path:
        return sell_n
    first = float(path[0] or 0.0)
    if first <= 0:
        return 0
    kept = 0
    for quote in path:
        if float(quote) < min_frac * first:
            break
        kept += 1
    return kept


def _supply_interval_sell_n(state, item, sell_n, liquidate, plan):
    """E3: when opponent recent net-sell dumps a product, hold our own dump."""
    if liquidate or not plan.get("supply_interval"):
        return sell_n
    cfg = strategy_params(_strategy.L_SUPPLY_INTERVAL)
    products = cfg.get("products") or ["MELON", "STRAWBERRY"]
    if item not in products:
        return sell_n
    try:
        dump = float(cfg.get("dump_threshold", 6))
        hold_cap = max(0, int(cfg.get("hold_cap", 0)))
    except (TypeError, ValueError):
        return sell_n
    recent = 0.0
    blob = plan.get("opp_recent_net") or {}
    if isinstance(blob, dict):
        try:
            recent = float(blob.get(item, 0.0) or 0.0)
        except (TypeError, ValueError):
            recent = 0.0
    if recent >= dump:
        return min(int(sell_n), hold_cap)
    return sell_n


def build_market_orders(state, plan, budget, profile, opp_intervals=None,
                        opp_confidence=None):
    """Compose the market orders for one turn.

    `budget` is a live input:
      - cash_reserve: never let money drop below this after a BUY_*.
      - shed_buffer: the INV-004 headroom that gates every shed-inbound order.
      - shed_warn_threshold: the earlier, softer trip-wire for the proactive flush.

    Ordering invariant (INV-004): every SELL is emitted BEFORE every BUY, so a
    SELL that frees shed room is quoted before a downstream BUY_ANIMAL is. The
    day-start setup buys (land/hands/seeds) and the animal buy all live AFTER
    the sells.
    """
    orders = []
    cash_reserve = float(budget.get("cash_reserve", 0.0)) if budget else 0.0
    shed_buffer = int(budget.get("shed_buffer", 0)) if budget else 0
    feed_reserve = _feed_reserve(state, plan)
    fert_reserve = _fertilizer_reserve(state, plan)

    # Day-start setup is SPLIT ACROSS TWO TURNS on purpose. Only
    # MAX_MARKET_ORDERS (10) orders are honoured per turn (engine:538) and the
    # rest are dropped, so emitting land + 8 hires + seeds together silently
    # truncated the seed buys -- the farm then had hands but nothing to plant.
    #   hour 0: land, then hires (throughput first -- hands work the whole day)
    #   hour 1: seeds (the hands now have something to put in the ground)
    hour = getattr(state, "hour", 0)
    setup_land_hire = (hour == 0)
    setup_seeds = (hour == 1)
    new_day = setup_land_hire or setup_seeds

    # HIRE-QUEUE-001. `plan["hire_count"]` is a SET-POINT (target crew for the
    # day, including hands already bought this morning), so the owed count is a
    # plain difference. Spreading matters because ten orders per turn cannot
    # carry a 14-hire burst plus land/feed/animal; hours 0..HIRE_LAST_HOUR each
    # queue up to HIRE_ORDERS_PER_TURN of them.
    hires_done = state.hires_today() if hasattr(state, "hires_today") else 0
    hires_owed = max(0, int(plan.get("hire_count", 0)) - int(hires_done))
    hire_turn = hires_owed > 0 and 0 <= hour <= HIRE_LAST_HOUR
    # On a spread-hire turn the SELLs must not eat the slots the hires need
    # (SELLs are emitted first for INV-004). Reserve this turn's hire slots plus
    # one trailing buy; the other ~18 turns of the day still sell unthrottled.
    sell_slots = MAX_MARKET_ORDERS
    if hire_turn and not setup_land_hire:
        sell_slots = max(1, MAX_MARKET_ORDERS - HIRE_ORDERS_PER_TURN - 1)
    sell_slots = min(
        sell_slots,
        _phase_sell_limit(plan, state, "phase_sell_slots", sell_slots),
    )

    # --- 1) SELL (gradual, every turn) -------------------------------------
    # Deep products first; WHEAT is reserved as feed when animals are on.
    # Capped per turn so we don't crash the market price (see SELL_CAP_PER_TURN).
    sell_products = list(plan.get("sell_products", []))
    # Endgame: unsold goods score nothing (reward == final money), so on the
    # last days we liquidate everything regardless of price.
    liquidate = state.day >= LIQUIDATE_FROM_DAY
    # Archived L2/L3 sell-side modules remain in-tree for historical tests.
    # Production never imports them; empty caps/holds match the default-OFF path.
    mi_caps = {}
    hold_set = set()
    pressure_caps, pressure_priority = _opponent_supply_pressure_caps(state, plan)
    macro_caps, macro_priority = _supply_aware_macro_caps(state, plan)
    pressure_caps.update(macro_caps)
    pressure_priority.update(macro_priority)
    exec_caps, exec_priority = _pressure_exec_macro_caps(state, plan)
    pressure_caps.update(exec_caps)
    pressure_priority.update(exec_priority)
    # At hour 0 the 10-order budget is reserved for land + hires. SELLs are
    # emitted first (INV-004 ordering), so letting them run here would truncate
    # away the hires and cost us the whole day's throughput. There are 23 other
    # turns in the day to liquidate, so nothing is lost.
    sale_items = sell_products
    if setup_land_hire:
        # The transient animal archetype is financed by selling yesterday's
        # fertilizer before the same-turn HIRE/BUY_PRODUCT orders.  Other sales
        # wait so the ten-slot prefix remains deterministic.
        sale_items = ["FERTILIZER"] if plan.get("enable_animals") else []
    elif pressure_priority:
        sale_items = sorted(
            sale_items,
            key=lambda item: (
                item in pressure_priority,
                _priority_sale_value(state, plan, item, feed_reserve, fert_reserve),
            ),
            reverse=True,
        )
    elif ((liquidate and len(sale_items) > sell_slots)
          or (plan.get("market_priority") and len(sale_items) > 1)):
        # END-002: if a future policy lists more product classes than the engine
        # will accept in one turn, retain the largest terminal cash conversions.
        sale_items = sorted(
            sale_items,
            key=lambda item: (
                _priority_sale_value(state, plan, item, feed_reserve, fert_reserve)
                if plan.get("market_priority") and not liquidate
                else _liquidation_value(state, item, state.shed().get(item, 0))
            ),
            reverse=True,
        )
    for item in sale_items:
        if len(orders) >= sell_slots:
            break  # HIRE-QUEUE-001 reservation
        # L3 opponent-aware hold: withhold only when the opponent is dumping AND
        # the quote is already soft -- never sit on a crop that still quotes well.
        if item in hold_set and state.price_ratio(item) < HOLD_SOFT_FRAC:
            continue
        q = int(state.shed().get(item, 0))
        if item == "WHEAT" and plan.get("enable_animals"):
            q = max(0, q - feed_reserve)
        if item == "FERTILIZER" and not liquidate:
            q = max(0, q - fert_reserve)
        if q <= 0:
            continue
        if _milk_inventory_hold_blocks_sell(state, item, liquidate):
            continue
        # Price gate: market inventory only recovers via slow town consumption,
        # so a glutted product stays glutted. Holding is strictly better than
        # selling into the floor -- STRAWBERRY/MILK/WOOL reach PRICE_FLOOR (1)
        # after ~50 units, and a strawberry-volume build scored 212 by ignoring
        # exactly this.
        if not liquidate and state.price_ratio(item) < SELL_PRICE_FLOOR_FRAC:
            continue
        phase_cap = _phase_sell_limit(plan, state, "phase_sell_cap", SELL_CAP_PER_TURN)
        cap = mi_caps.get(item, phase_cap)
        cap = max(cap, pressure_caps.get(item, cap))
        sell_n = q if liquidate else min(q, cap)
        sell_n = _cohort_sell_cap(state, item, sell_n, opp_intervals, plan, liquidate)
        sell_n = _inventory_control_sell_n(state, item, sell_n, liquidate)
        sell_n = _supply_interval_sell_n(state, item, sell_n, liquidate, plan)
        if sell_n > 0:
            orders.append(["SELL", item, sell_n])
    # INV-004 proactive flush (unconditional; was dead code under enable_animals).
    if budget:
        threshold = float(budget.get("shed_warn_threshold", 90)) / 100.0
        projected = _shed_units(state) + _backpack_inbound(state)
        over_warn = bool(SHED_CAPACITY) and (projected / SHED_CAPACITY) >= threshold
        if over_warn or not check_shed_inequality(projected, 0, feed_reserve, shed_buffer):
            already_selling = {o[1] for o in orders if o[0] == "SELL"}
            for item in PRODUCTS:
                if len(orders) >= sell_slots:
                    break  # HIRE-QUEUE-001 reservation
                if item in already_selling:
                    continue
                if item in hold_set:
                    continue
                q = int(state.shed().get(item, 0))
                if item == "WHEAT" and plan.get("enable_animals"):
                    q = max(0, q - feed_reserve)
                if item == "FERTILIZER" and not liquidate:
                    q = max(0, q - fert_reserve)
                if q <= 0:
                    continue
                if _milk_inventory_hold_blocks_sell(state, item, liquidate):
                    continue
                if q > 0:
                    orders.append(["SELL", item, q])

    # --- 2) BUYS (day-start setup only) ------------------------------------
    # SELLs are only intended orders at planning time. If a SELL is rejected or
    # partially fills, downstream BUYs still must not spend unconfirmed cash.
    money = state.money()
    if setup_land_hire:
        # 2a) Land: unlock NE->SW->SE progressively, as soon as affordable.
        # Land must also leave working capital behind: a quadrant that costs us
        # the next morning's hands is a bad trade (25 idle tiles).
        land_reserve = max(cash_reserve, WORKING_CAPITAL)
        money = _append_buy_land(
            orders, state, plan.get("buy_land_target", plan.get("buy_land", 0)),
            money, land_reserve
        )
    elif plan.get("intraday_buy_land") and hour > HIRE_LAST_HOUR:
        land_reserve = max(cash_reserve, WORKING_CAPITAL)
        money = _append_buy_land(
            orders, state,
            plan.get("land_desired_target", plan.get("buy_land_target", 0)),
            money, land_reserve
        )
    # 2b) Hands: re-hire every morning (they are wiped at day-end). The
    #     dominant PERF-GAP lever -- a 14-hand crew vs the old solo farmer.
    #     HIRE-QUEUE-001: emitted over hours 0..HIRE_LAST_HOUR rather than dumped
    #     at hour 0, so the ten-order queue still has room for the feed/animal
    #     orders behind them. Costs come from constants.hire_cost (unbounded
    #     memo) priced from `hires_done` -- the env charges fib(hires_today).
    if hire_turn:
        can_hire = profile is None or profile.is_consumable(CAP_ID.HIRE_TIMING.value)
        if can_hire:
            k = 0
            while k < hires_owed and k < HIRE_ORDERS_PER_TURN:
                if len(orders) >= MAX_MARKET_ORDERS:
                    break
                c = hire_cost(int(hires_done) + k)
                if money - c - cash_reserve < 0:
                    break
                orders.append(["HIRE"])
                money -= c
                k += 1
    if setup_land_hire:
        # Five placed animals consume at most five wheat/day.  Buy only the
        # shortage after accounting for shed and all backpacks; the preceding
        # fertilizer sale can finance this order in the same market queue.
        can_product = profile is None or profile.is_consumable(CAP_ID.BUY_PRODUCT.value)
        if plan.get("enable_animals") and can_product:
            need_feed = max(0, _placed_animals(state) - _inventory_total(state, "WHEAT"))
            if need_feed > 0:
                unit = max(1.0, state.price("WHEAT"))
                affordable = int(max(0.0, money - cash_reserve) // unit)
                buy = min(need_feed, affordable)
                if buy > 0:
                    orders.append(["BUY_PRODUCT", "WHEAT", buy])
                    money -= buy * unit
    # 2c) Seeds (hour 1, so the 10-order budget isn't shared with the hires).
    if setup_seeds:
        can_seed = profile is None or profile.is_consumable(CAP_ID.BUY_USE_ORDER.value)
        if can_seed:
            # Fill the whole board. Earlier tunings throttled seed buying to
            # ~1 tile per actor on the theory that watering throughput was the
            # binding constraint; it isn't. 9 actors x 24 turns = 216 unit
            # actions per day, while a tile costs ~2 actions to establish and
            # ~1 water/day to keep -- so the board (100 tiles) runs out long
            # before the actions do. Throttling to 9 tiles is what held the
            # score near the do-nothing baseline of 3000.
            # Buy for tiles we can actually keep watered, not every empty
            # square: seeds bought beyond the crew's capacity just fund weeds.
            free_tiles = _free_tiles(state)
            max_planted = plan.get("max_planted")
            if max_planted is not None:
                planted = sum(state.crop_count(c) for c in CROPS)
                free_tiles = min(free_tiles, max(0, int(max_planted) - planted))
            alloc = _allocate_seeds(
                state, plan.get("plant_caps", {}), free_tiles,
                money - cash_reserve, priority=plan.get("seed_priority"),
            )
            for crop, need in alloc.items():
                unit = CROPS[crop]["seed"]
                orders.append(["BUY_SEED", crop, int(need)])
                money -= int(need) * unit

    # --- 3) Animal acquisition (any turn; sheds-inbound, gated by INV-004) -
    if plan.get("enable_animals"):
        species = plan.get("animal_species", "GOOSE")
        target = int(plan.get("animal_target", 5))
        structs = [t for (_x, _y, t) in state.animal_structures()]
        placed = sum(1 for s in structs if s.get("animal"))
        empty = [s for s in structs if not s.get("animal")]
        targets = plan.get("animal_targets") or {species: target}
        deficits = []
        for candidate in ("COW", "SHEEP", "GOOSE"):
            wanted = int(targets.get(candidate, 0))
            if wanted <= 0:
                continue
            owned = sum(1 for s in structs if s.get("animal") == candidate)
            owned += int(state.shed().get(candidate, 0) or 0)
            owned += sum(int(inv.get(candidate, 0) or 0)
                         for inv in state.unit_inventories())
            deficits.append((wanted - owned, candidate))
        if deficits:
            deficit, species = max(deficits, key=lambda row: (row[0], row[1] == "COW"))
        else:
            deficit = target - placed
        have_animal = (state.animals_in_backpack(species) > 0
                       or state.shed().get(species, 0) > 0)
        # Buy one animal per turn to fill an empty pasture, up to the expansion
        # target. Legacy code only bought when NO structure had an animal, so
        # once the opening five were filled it never bought again -> herd froze.
        animal_cost = ANIMAL_COST.get(species, 1 << 30)
        can_animal = profile is None or profile.is_consumable(CAP_ID.BUY_ANIMAL.value)
        if (can_animal and placed < target and deficit > 0 and empty and not have_animal
                and money - cash_reserve >= animal_cost):
            orders.append(["BUY_ANIMAL", species, 1])
            money -= animal_cost

    orders = _enforce_shed_inequality(orders, state, feed_reserve, shed_buffer)
    orders = _append_dead_stock_sells(orders, state, plan, feed_reserve, fert_reserve)
    return orders[:MAX_MARKET_ORDERS]
