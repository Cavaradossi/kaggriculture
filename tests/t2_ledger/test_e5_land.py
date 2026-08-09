import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.agent.ledger.param_grid import build_param_grid
from src.agent.ledger.core import LAND_PRICES

def _best(pred):
    res = build_param_grid()
    cands = [c for c in res["feasible"] if pred(c["params"])]
    return max(cands, key=lambda c: c["score"]["terminal_value"]) if cands else None

def test_land_candidates_enumerated_and_gated():
    has_land = [c for c in build_param_grid()["feasible"]
                if c["params"].get("buy_land", 0) > 0]
    assert has_land, "expected gated buy_land candidates"

def test_e5_exit_marginal_profit_exceeds_land_cost():
    best_no_land = _best(lambda p: p.get("buy_land", 0) == 0)
    best_land = _best(lambda p: p.get("buy_land", 0) > 0)
    if best_land is None:
        return  # honest: proxy shows land not worth it this round
    n = best_land["params"]["buy_land"]
    land_cost = sum(LAND_PRICES[:n])
    delta = best_land["score"]["terminal_value"] - best_no_land["score"]["terminal_value"]
    assert delta > land_cost, f"E5 exit violated: delta={delta} <= land_cost={land_cost}"

from src.agent.constants import TILES_PER_QUADRANT
from src.agent.planner_day import decide as planner_decide
from src.agent.market_planner import build_market_orders
from src.agent.state_parser import GameState

def _fake_state(step=0, money=3000):
    class Obs(dict): pass
    obs = Obs()
    obs["player"] = 0; obs["day"] = 0; obs["hour"] = 0; obs["step"] = step
    tiles = [[None] * 10 for _ in range(10)]
    obs["farms"] = [{"money": money, "tiles": tiles,
                    "unlocked_quadrants": ["NW"], "farmer": [4, 4], "hands": []}]
    obs["private"] = {"shed": {}, "seeds": {}, "inventories": [{}]}
    obs["market"] = {}; obs["town"] = {}
    return GameState(obs)

def test_e5_planner_buys_affordable_land():
    plan = planner_decide(_fake_state(step=0))
    assert plan["buy_land"] == 1, plan          # winner wants 2 but only 1 affordable
    assert plan["plant_caps"]["WHEAT"] == 16 + TILES_PER_QUADRANT

def test_e5_market_emits_buy_land_on_bootstrap():
    plan = planner_decide(_fake_state(step=0))
    orders = build_market_orders(_fake_state(step=0), plan, {"cash_reserve": 0.0}, None)
    lands = [o for o in orders if o[0] == "BUY_LAND"]
    assert len(lands) == 1 and lands[0] == ["BUY_LAND"]

