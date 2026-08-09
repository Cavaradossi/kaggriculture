import os
from src.agent.constants import (
    L1_CROP_CAPS, CROPS, STARTING_MONEY, LAND_PRICES, TILES_PER_QUADRANT,
)
from src.agent import budget as budget_mod
from src.agent.ledger.param_grid import build_param_grid

SELL_PRODUCTS = ["WHEAT", "CARROT"]  # deep products: sell promptly (A.2)

ANIMAL_CFG_PATH_HINT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "params", "budget.json"
)

_WINNER_CACHE = None

#: Pinned mirror of the E5 grid winner's ``buy_land``, used only when the
#: degrade ladder strips the candidate re-score (BLUEPRINT §3 rung 3) before the
#: real search has ever run. It is NOT a second source of truth:
#: ``test_degrade.py`` fails if the live grid winner ever drifts away from it,
#: so the fallback cannot quietly go stale.
FALLBACK_BUY_LAND = 1

def _load_animal_cfg():
    # Delegates to the layer-0 budget loader (single parse + cache).
    return budget_mod.animals()

def _land_winner_buy(allow_rescore=True):
    """E5: how many extra quadrants the ledger search wants (0/1/2).

    ``allow_rescore=False`` is the degrade path: return the warm cache if we
    have one (free), otherwise the pinned fallback. The cache is deliberately
    left unpopulated in that case, so a later healthy turn still runs the real
    search instead of freezing the guess for the rest of the episode.
    """
    global _WINNER_CACHE
    if _WINNER_CACHE is not None:
        return _WINNER_CACHE
    if not allow_rescore:
        return FALLBACK_BUY_LAND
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

def decide(state, allow_rescore=True):
    bootstrap = (state.step == 0)
    acfg = _load_animal_cfg()
    seed_cost = sum(CROPS[c]["seed"] * n for c, n in L1_CROP_CAPS.items())
    want = _land_winner_buy(allow_rescore=allow_rescore)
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
