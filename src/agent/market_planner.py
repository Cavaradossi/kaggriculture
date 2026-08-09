from src.agent.constants import ANIMALS, ANIMAL_COST, CROPS, MAX_MARKET_ORDERS, SHED_CAPACITY, PRODUCTS
from src.agent.capability import CAP_ID


def build_market_orders(state, plan, budget, profile):
    """Compose the market orders for one turn.

    `budget` is now a live input (was a dead parameter before this cleanup):
      - cash_reserve: never let money drop below this after a BUY_SEED.
      - shed_warn_threshold: when shed utilization crosses this (percent),
        flush any non-sell_products stock too. L1 already sells all
        sell_products daily, so this is a no-op at current scale but keeps
        the field wired for the E3 sell-cadence redesign.
    """
    orders = []
    cash_reserve = float(budget.get("cash_reserve", 0.0)) if budget else 0.0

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
        if structs and not placed and not have_animal and state.money() >= ANIMAL_COST.get(species, 1 << 30):
            orders.append(["BUY_ANIMAL", species, 1])
        # sell accrued animal products present in shed (not FERTILIZER: keep
        # it for crop use / avoid shed-cap pressure at L2a scale).
        for prod in ("EGG", "MILK", "WOOL"):
            q = int(state.shed().get(prod, 0))
            if q > 0:
                orders.append(["SELL", prod, q])


        # INV-004 proactive flush: if shed utilization crosses shed_warn_threshold,
        # sell any remaining stock not already in sell_products. No-op at L1 scale.
        if budget:
            threshold = float(budget.get("shed_warn_threshold", 90)) / 100.0
            shed_units = sum(int(state.shed().get(p, 0)) for p in PRODUCTS)
            if SHED_CAPACITY and (shed_units / SHED_CAPACITY) >= threshold:
                for item in PRODUCTS:
                    if item in plan["sell_products"]:
                        continue
                    # WHEAT is goose feed when animals are on; never flush it.
                    if plan.get("enable_animals") and item == "WHEAT":
                        continue
                    q = int(state.shed().get(item, 0))
                    if q > 0:
                        orders.append(["SELL", item, q])

    return orders[:MAX_MARKET_ORDERS]
