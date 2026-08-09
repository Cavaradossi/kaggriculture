from src.agent.constants import ANIMALS, ANIMAL_COST, CROPS, MAX_MARKET_ORDERS, SHED_CAPACITY, PRODUCTS
from src.agent.capability import CAP_ID
from src.agent.ledger.core import check_shed_inequality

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


def _feed_reserve(state, plan):
    """WHEAT held back as feed: each placed animal eats 1/day."""
    if not plan.get("enable_animals"):
        return 0
    species = plan.get("animal_species", "GOOSE")
    kind = ANIMALS.get(species)
    placed = sum(1 for (_x, _y, t) in state.animal_structures()
                 if t.get("kind") == kind and t.get("animal"))
    return min(placed, int(state.shed().get("WHEAT", 0)))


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


def build_market_orders(state, plan, budget, profile):
    """Compose the market orders for one turn.

    `budget` is a live input (it was a dead parameter before this cleanup):
      - cash_reserve: never let money drop below this after a BUY_SEED.
      - shed_buffer: the INV-004 headroom that gates every shed-inbound order.
      - shed_warn_threshold: the earlier, softer trip-wire for the proactive flush.
    """
    orders = []
    cash_reserve = float(budget.get("cash_reserve", 0.0)) if budget else 0.0
    shed_buffer = int(budget.get("shed_buffer", 0)) if budget else 0
    feed_reserve = _feed_reserve(state, plan)

    if plan["bootstrap_day0"]:
        # CONS-001: only spend on seeds whose capability is consumable. If the
        # cap is gated/provisional/unresolved we skip the buy, so the agent
        # never acts on an unverified capability (E1 consumption gate). A None
        # profile is treated as permissive to keep fallback paths safe.
        if profile is None or profile.is_consumable(CAP_ID.BUY_USE_ORDER.value):
            # Seed to plan["plant_caps"], NOT L1_CROP_CAPS: when E5 buys extra
            # land, plant_caps["WHEAT"] is raised by TILES_PER_QUADRANT so the new
            # quadrant is actually filled (otherwise BUY_LAND spends 1000 on empty
            # land and the agent regresses below the 3500 gate).
            for crop, target in plan["plant_caps"].items():
                have = state.seeds().get(crop, 0)
                need = target - have
                cost = need * CROPS[crop]["seed"]
                if need > 0 and (state.money() - cost) >= cash_reserve:
                    orders.append(["BUY_SEED", crop, need])
        # CONS-002: only HIRE when the hire-timing cap is consumable.
        if profile is None or profile.is_consumable(CAP_ID.HIRE_TIMING.value):
            orders += [["HIRE"], ["HIRE"], ["HIRE"]]
        # E5: unlock extra quadrants (NE->SW->SE). Env no-ops if unaffordable.
        for _ in range(int(plan.get("buy_land", 0))):
            orders.append(["BUY_LAND"])

    else:
        # Sell deep products promptly (keeps shed low -> INV-004 trivially holds).
        # When animals are on, WHEAT is reserved as goose feed (1/day) and must
        # NOT be liquidated, or the animal starves and the loop yields nothing.
        sell_products = list(plan["sell_products"])
        if plan.get("enable_animals"):
            sell_products = [p for p in sell_products if p != "WHEAT"]
        for item in sell_products:
            q = int(state.shed().get(item, 0))
            if q > 0:
                orders.append(["SELL", item, q])

    # E3: acquire + liquidate animal economy (reads plan, not ledger directly;
    # the species economics still come from ledger/animal.py via archetypes).
    if plan.get("enable_animals"):
        species = plan.get("animal_species", "GOOSE")
        structs = [t for (_x, _y, t) in state.animal_structures()
                   if t.get("kind") == ANIMALS.get(species)]
        placed = any(s.get("animal") for s in structs)
        # The animal may sit in the backpack (PICKUP'd) OR still in the shed
        # (just bought, not yet picked up) -- don't double-buy in either case.
        have_animal = state.animals_in_backpack(species) > 0 or state.shed().get(species, 0) > 0
        if (structs and not placed and not have_animal
                and state.money() >= ANIMAL_COST.get(species, 1 << 30)):
            # Shed-inbound: _enforce_shed_inequality below drops this if there is
            # no room once the preceding SELLs are accounted for.
            orders.append(["BUY_ANIMAL", species, 1])
        # sell accrued animal products present in shed (not FERTILIZER: keep
        # it for crop use / avoid shed-cap pressure at L2a scale).
        for prod in ("EGG", "MILK", "WOOL"):
            q = int(state.shed().get(prod, 0))
            if q > 0:
                orders.append(["SELL", prod, q])

    # INV-004 proactive flush. Fires when the invariant is already violated, or
    # earlier at shed_warn_threshold. Draining here is what keeps the end-of-day
    # _drop_inventories_to_shed from discarding the day's harvest, so the trigger
    # is measured on shed + backpack inbound, not on the shed alone.
    # NOTE: this block used to be nested under `enable_animals`, which is False in
    # params/budget.json -- i.e. it was dead code. It is unconditional now.
    if budget:
        threshold = float(budget.get("shed_warn_threshold", 90)) / 100.0
        projected = _shed_units(state) + _backpack_inbound(state)
        over_warn = bool(SHED_CAPACITY) and (projected / SHED_CAPACITY) >= threshold
        if over_warn or not check_shed_inequality(projected, 0, feed_reserve, shed_buffer):
            already_selling = {o[1] for o in orders if o[0] == "SELL"}
            for item in PRODUCTS:
                if item in already_selling:
                    continue
                # WHEAT is goose feed when animals are on; never flush it.
                if plan.get("enable_animals") and item == "WHEAT":
                    continue
                q = int(state.shed().get(item, 0))
                if q > 0:
                    orders.append(["SELL", item, q])

    orders = _enforce_shed_inequality(orders, state, feed_reserve, shed_buffer)
    return orders[:MAX_MARKET_ORDERS]
