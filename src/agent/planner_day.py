import os
from src.agent.constants import (
    L1_CROP_CAPS, CROPS, STARTING_MONEY, LAND_PRICES, TILES_PER_QUADRANT,
)
from src.agent.ledger.param_grid import build_param_grid

SELL_PRODUCTS = ["WHEAT", "CARROT"]  # deep products: sell promptly (A.2)

ANIMAL_CFG_PATH_HINT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "params", "budget.json"
)

_WINNER_CACHE = None

def _load_animal_cfg():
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

def _land_winner_buy():
    """E5: how many extra quadrants the ledger search wants (0/1/2)."""
    global _WINNER_CACHE
    if _WINNER_CACHE is None:
        w = build_param_grid().get("winner")
        _WINNER_CACHE = w["params"].get("buy_land", 0) if w else 0
    return _WINNER_CACHE

def _affordable_land(seed_cost):
    """Max extra quadrants buyable after reserving cash for seeds (start 3000)."""
    money = STARTING_MONEY - seed_cost
    k = 0
    for price in LAND_PRICES:
        if money >= price:
            money -= price
            k += 1
        else:
            break
    return k

def decide(state):
    bootstrap = (state.step == 0)
    acfg = _load_animal_cfg()
    seed_cost = sum(CROPS[c]["seed"] * n for c, n in L1_CROP_CAPS.items())
    want = _land_winner_buy()
    # Joint cash constraint: cannot buy land we can't afford after seeds.
    buy_land = min(want, _affordable_land(seed_cost)) if bootstrap else 0
    plant_caps = dict(L1_CROP_CAPS)
    # Realize the model's "new quadrant planted to WHEAT" assumption.
    plant_caps["WHEAT"] = plant_caps.get("WHEAT", 0) + buy_land * TILES_PER_QUADRANT
    return {
        "plant_caps": plant_caps,
        "sell_products": list(SELL_PRODUCTS),
        "buy_land": buy_land,
        "bootstrap_day0": bootstrap,
        "enable_animals": bool(acfg.get("enable", False)),
        "animal_species": acfg.get("species", "GOOSE"),
    }
