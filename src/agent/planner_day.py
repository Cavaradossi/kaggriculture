from src.agent.constants import L1_CROP_CAPS

SELL_PRODUCTS = ["WHEAT", "CARROT"]  # deep products: sell promptly (A.2)


def decide(state):
    """L1 day plan. Stateless; called every turn.

    bootstrap_day0 must fire only once (the first turn of the match), not on every turn of day 0
    day 0 spans 24 turns, so \day == 0` alone would buy seeds/hire 24 times and drain the treasury.
    """
    # bootstrap = (state.day == 0 and state.hour == 0)
    bootstrap = (state.step == 0)
    return {
        "plant_caps": dict(L1_CROP_CAPS),
        "sell_products": list(SELL_PRODUCTS),
        "bootstrap_day0": bootstrap,
    }

