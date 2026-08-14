"""One-day opponent supply forecast + finite-inventory sales DP.

Consumes predictions only at crop commitment, financing (cash reserve), and
sell quantity. Open-loop replay may train the forecast table; win-rate never
uses replay as an oracle.
"""
import os

from src.agent.campaign.features import features
from src.agent.campaign.tree import load_tree, predict
from src.agent.lib.prices import market_i0
from src.agent.strategy import params as strategy_params, L_CAMPAIGN_MARKET

_TREE = None
_TREE_LOADED = False
_FORECAST = None
_FORECAST_LOADED = False


def reset_tree_cache():
    global _TREE, _TREE_LOADED, _FORECAST, _FORECAST_LOADED
    _TREE = None
    _TREE_LOADED = False
    _FORECAST = None
    _FORECAST_LOADED = False

CASH_CROPS = ("STRAWBERRY", "MELON", "TOMATO", "CARROT")


def _tree():
    global _TREE, _TREE_LOADED
    if not _TREE_LOADED:
        _TREE_LOADED = True
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        _TREE = load_tree(os.path.join(base, "params", "campaign_trees", "market.json"))
    return _TREE


def _forecast_table():
    global _FORECAST, _FORECAST_LOADED
    if not _FORECAST_LOADED:
        _FORECAST_LOADED = True
        import json
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, "params", "campaign_trees", "market_forecast.json")
        data = {}
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh) or {}
        _FORECAST = data
    return _FORECAST


def _glut(state, item):
    inv = ((state.market or {}).get("inventory") or {}).get(item, 0) or 0
    i0 = market_i0(item) or 10000
    ratio = float(state.price_ratio(item))
    table = _forecast_table() or {}
    day_key = str(int(state.day))
    expected = 0.0
    by_day = table.get("opp_sell_by_day") or {}
    if isinstance(by_day, dict):
        expected = float((by_day.get(day_key) or {}).get(item, 0) or 0)
    return ratio < 0.85 or inv > i0 * 1.02 or expected > 8.0


def _sales_dp(state, item, quantity, liquidate):
    if liquidate or quantity <= 0:
        return int(quantity)
    hours_left = max(1, 24 - int(state.hour))
    ratio = float(state.price_ratio(item))
    glut = _glut(state, item)
    # Finite-horizon drip: town absorbs ~1 unit/turn; remaining inventory can
    # wait if the quote is already soft. Value of selling q now vs holding.
    absorb = hours_left
    if glut and ratio < 0.7:
        return 0
    if glut and ratio < 0.85:
        return min(int(quantity), 2)
    if ratio >= 1.05:
        return min(int(quantity), max(6, absorb))
    if ratio >= 0.95:
        return min(int(quantity), min(8, absorb))
    return min(int(quantity), min(4, absorb))


def _policy(state):
    tree = _tree()
    if tree is None:
        return "oracle"
    return str(predict(tree, features(state)) or "oracle")


def adjust_sell_n(state, item, sell_n, plan, liquidate):
    del plan
    policy = _policy(state)
    if policy == "dump":
        return int(sell_n)
    if policy == "withhold" and not liquidate:
        return 0 if item in CASH_CROPS else min(int(sell_n), 2)
    if policy == "drip" and not liquidate:
        return min(int(sell_n), 3)
    return _sales_dp(state, item, sell_n, liquidate)


def adjust_commitments(plan, state, opp_intervals=None):
    del opp_intervals
    plan = dict(plan)
    caps = dict(plan.get("plant_caps") or {})
    policy = _policy(state)
    strawberry_glut = _glut(state, "STRAWBERRY")
    melon_glut = _glut(state, "MELON")
    if policy in ("oracle", "withhold", "drip") or strawberry_glut:
        if strawberry_glut and int(state.day) < 26:
            caps["STRAWBERRY"] = min(
                int(caps.get("STRAWBERRY", 0) or 0),
                max(state.crop_count("STRAWBERRY"), 6),
            )
    if melon_glut and int(state.day) < 20:
        caps["MELON"] = min(
            int(caps.get("MELON", 0) or 0),
            max(state.crop_count("MELON"), 4),
        )
    if strawberry_glut or melon_glut:
        plan["campaign_cash_reserve"] = max(
            float(plan.get("campaign_cash_reserve") or 0.0), 1200.0
        )
    cfg = strategy_params(L_CAMPAIGN_MARKET)
    if bool(cfg.get("freeze_on_glut", True)):
        plan["plant_caps"] = caps
    plan["campaign_market_policy"] = policy
    return plan
