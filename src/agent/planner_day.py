import os
from src.agent.constants import L1_CROP_CAPS

SELL_PRODUCTS = ["WHEAT", "CARROT"]  # deep products: sell promptly (A.2)

ANIMAL_CFG_PATH_HINT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "params", "budget.json"
)

def _load_animal_cfg():
    # Reuse policy.py's path-resolution pattern (globals __file__ fallback).
    base = globals().get("__file__") or os.path.join(
        os.getcwd(), "src", "agent", "planner_day.py"
    )
    path = os.path.join(os.path.dirname(base), "params", "budget.json")
    try:
        import json
        with open(path) as f:
            return json.load(f).get("animals", {}) or {}
    except FileNotFoundError:
        return {}


def decide(state):
    bootstrap = (state.step == 0)
    acfg = _load_animal_cfg()
    return {
        "plant_caps": dict(L1_CROP_CAPS),
        "sell_products": list(SELL_PRODUCTS),
        "bootstrap_day0": bootstrap,
        "enable_animals": bool(acfg.get("enable", False)),
        "animal_species": acfg.get("species", "GOOSE"),
    }


