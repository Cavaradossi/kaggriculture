"""Day-start capital beam over land, crew, animals, crop cohort, and cash reserve."""
import os

from src.agent.campaign.features import features
from src.agent.campaign.tree import load_tree, predict
from src.agent.constants import HANDS_PER_DAY, LAND_PRICES, TILES_PER_QUADRANT
from src.agent.strategy import params as strategy_params, L_CAMPAIGN_CAPITAL

_TREE = None
_TREE_LOADED = False
_FORCED_MACRO = None


def reset_tree_cache():
    global _TREE, _TREE_LOADED
    _TREE = None
    _TREE_LOADED = False


def force_macro(name):
    """Offline counterfactual hook: pin the day-start macro for one rollout."""
    global _FORCED_MACRO
    _FORCED_MACRO = name

MACROS = (
    "default",
    "delay_land",
    "reserve_2k",
    "extra_crew",
    "pause_animals",
    "grow_herd",
    "strawberry_tilt",
    "wheat_tilt",
)


def _tree():
    global _TREE, _TREE_LOADED
    if not _TREE_LOADED:
        _TREE_LOADED = True
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        _TREE = load_tree(os.path.join(base, "params", "campaign_trees", "capital.json"))
    return _TREE


def _apply_macro(plan, name):
    plan = dict(plan)
    caps = dict(plan.get("plant_caps") or {})
    hire = int(plan.get("hire_count") or 0)
    land = int(plan.get("buy_land_target") or 0)
    animals = int(plan.get("animal_target") or 5)
    reserve = float(plan.get("campaign_cash_reserve") or 0.0)
    if name == "delay_land":
        land = max(0, land - 1)
        reserve = max(reserve, 1500.0)
    elif name == "reserve_2k":
        reserve = max(reserve, 2000.0)
    elif name == "extra_crew":
        hire = min(14, max(hire + 2, HANDS_PER_DAY))
    elif name == "pause_animals":
        animals = min(animals, max(5, animals - 4))
    elif name == "grow_herd":
        animals = animals + 2
    elif name == "strawberry_tilt":
        caps["STRAWBERRY"] = int(caps.get("STRAWBERRY", 0) or 0) + 6
        caps["MELON"] = max(0, int(caps.get("MELON", 0) or 0) - 4)
    elif name == "wheat_tilt":
        caps["WHEAT"] = int(caps.get("WHEAT", 0) or 0) + 8
        caps["STRAWBERRY"] = max(0, int(caps.get("STRAWBERRY", 0) or 0) - 6)
    plan["plant_caps"] = caps
    plan["hire_count"] = hire
    plan["buy_land_target"] = land
    plan["animal_target"] = animals
    plan["campaign_cash_reserve"] = reserve
    plan["max_planted"] = max(int(plan.get("max_planted") or 0),
                              (1 + hire) * 8)
    plan["campaign_capital_macro"] = name
    return plan


def maybe_cash_reserve(plan, cash_reserve):
    extra = float(plan.get("campaign_cash_reserve") or 0.0)
    if extra <= 0:
        return cash_reserve
    from src.agent.strategy import is_enabled, L_CAMPAIGN_CAPITAL, L_CAMPAIGN_MARKET
    if is_enabled(L_CAMPAIGN_CAPITAL) or is_enabled(L_CAMPAIGN_MARKET):
        return max(float(cash_reserve), extra)
    return cash_reserve


def _score(plan, state):
    feat = features(state)
    days_left = max(1, 30 - int(state.day))
    crew = 1 + int(plan.get("hire_count") or 0)
    land = int(plan.get("buy_land_target") or 0)
    herd = int(plan.get("animal_target") or feat["herd"])
    caps = plan.get("plant_caps") or {}
    planted = min(
        feat["planted"] + sum(int(v or 0) for v in caps.values()) * 0.15,
        crew * 18,
        max(1, land + 1) * TILES_PER_QUADRANT,
    )
    cash = feat["cash"] - float(plan.get("campaign_cash_reserve") or 0.0)
    score = cash + days_left * (planted * 45.0 + herd * 90.0 + crew * 80.0)
    if land >= 2 and crew < 8:
        score -= 8000
    if feat["day"] >= 24 and crew < 4:
        score -= 4000
    if feat["dying"] > crew:
        score -= 2500 * (feat["dying"] - crew)
    if cash < 0:
        score -= 6000
    next_land = land
    if 0 <= next_land < len(LAND_PRICES) and feat["cash"] < LAND_PRICES[next_land] + 800:
        if plan.get("campaign_capital_macro") != "delay_land":
            score -= 1200
    return score


def choose_macro(state, plan, forced=None):
    if forced:
        return forced
    if _FORCED_MACRO:
        return _FORCED_MACRO
    tree = _tree()
    if tree is not None:
        label = predict(tree, features(state))
        if label in MACROS:
            return label
    cfg = strategy_params(L_CAMPAIGN_CAPITAL)
    beam = list(cfg.get("macros") or MACROS)
    best_name = "default"
    best_score = None
    for name in beam:
        scored = _score(_apply_macro(plan, name), state)
        if best_score is None or scored > best_score:
            best_score = scored
            best_name = name
    return best_name


def adjust_plan(plan, state, opp_intervals=None, opp_money=None):
    del opp_intervals, opp_money
    if int(getattr(state, "hour", 0) or 0) > 1:
        return plan
    name = choose_macro(state, plan)
    return _apply_macro(plan, name)
