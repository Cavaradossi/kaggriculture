from src.agent.constants import CROPS, MAX_MARKET_ORDERS, L1_CROP_CAPS
from src.agent.capability import CAP_ID


def build_market_orders(state, plan, budget, profile):

    orders = []
    if plan["bootstrap_day0"]:
        # CONS-001: only spend on seeds whose capability is consumable. If the
        # cap is gated/provisional/unresolved we skip the buy, so the agent
        # never acts on an unverified capability (E1 consumption gate). A None
        # profile is treated as permissive to keep fallback paths safe.
        if profile is None or profile.is_consumable(CAP_ID.BUY_USE_ORDER.value):
            for crop, target in L1_CROP_CAPS.items():        # {"WHEAT": 16, "CARROT": 4}
                have = state.seeds().get(crop, 0)
                need = target - have
                if need > 0 and state.money() >= need * CROPS[crop]["seed"]:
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
    return orders[:MAX_MARKET_ORDERS]
