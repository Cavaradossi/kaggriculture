from src.agent.constants import CROPS, MAX_MARKET_ORDERS, L1_CROP_CAPS, SHED_CAPACITY, PRODUCTS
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
            for crop, target in L1_CROP_CAPS.items():        # {"WHEAT": 16, "CARROT": 4}
                have = state.seeds().get(crop, 0)
                need = target - have
                cost = need * CROPS[crop]["seed"]
                if need > 0 and (state.money() - cost) >= cash_reserve:
                    orders.append(["BUY_SEED", crop, need])
        # CONS-002: only HIRE when the hire-timing cap is consumable.
        if profile is None or profile.is_consumable(CAP_ID.HIRE_TIMING.value):
            orders += [["HIRE"], ["HIRE"], ["HIRE"]]
    else:
        # Sell deep products promptly (keeps shed low -> INV-004 trivially holds)
        for item in plan["sell_products"]:
            q = int(state.shed().get(item, 0))
            if q > 0:
                orders.append(["SELL", item, q])

        # INV-004 proactive flush: if shed utilization crosses shed_warn_threshold,
        # sell any remaining stock not already in sell_products. No-op at L1 scale.
        if budget:
            threshold = float(budget.get("shed_warn_threshold", 90)) / 100.0
            shed_units = sum(int(state.shed().get(p, 0)) for p in PRODUCTS)
            if SHED_CAPACITY and (shed_units / SHED_CAPACITY) >= threshold:
                for item in PRODUCTS:
                    if item in plan["sell_products"]:
                        continue
                    q = int(state.shed().get(item, 0))
                    if q > 0:
                        orders.append(["SELL", item, q])

    return orders[:MAX_MARKET_ORDERS]
