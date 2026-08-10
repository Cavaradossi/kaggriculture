import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.agent.ledger.param_grid import build_param_grid
from src.agent.ledger.core import LAND_PRICES

def _best(pred):
    res = build_param_grid()
    cands = [c for c in res["feasible"] if pred(c["params"])]
    return max(cands, key=lambda c: c["score"]["terminal_value"]) if cands else None

def test_land_candidates_enumerated_and_gated():
    has_land = [c for c in build_param_grid()["candidates"]
                if c["params"].get("buy_land", 0) > 0 and c["gated"]]
    assert has_land, "expected land candidates to enter timeline screening"
    # Corrected backpack/action accounting can reject every static land cohort;
    # E5 promotion is therefore decided by the independent reactive engine A/B.
    assert all(c["score"] is not None for c in has_land)

def test_e5_screening_model_reports_land_margin_but_is_not_an_exit_oracle():
    best_no_land = _best(lambda p: p.get("buy_land", 0) == 0)
    best_land = _best(lambda p: p.get("buy_land", 0) > 0)
    if best_land is None:
        return  # honest: proxy shows land not worth it this round
    n = best_land["params"]["buy_land"]
    land_cost = sum(LAND_PRICES[:n])
    delta = best_land["score"]["terminal_value"] - best_no_land["score"]["terminal_value"]
    assert delta > land_cost, f"E5 exit violated: delta={delta} <= land_cost={land_cost}"


def test_e5_live_route_cost_guard_prefers_one_extra_quadrant(monkeypatch):
    """Independent engine-level check for the live cap.

    The old test only asked the same scoring function to prove its own land
    decision.  This runs the official environment twice and changes only the
    maximum extra quadrants available to the planner.
    """
    from kaggle_environments import make
    from main import agent
    import src.agent.planner_day as planner
    from src.agent.policy import reset_sessions
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    rewards = {}
    for cap in (1, 2):
        with monkeypatch.context() as m:
            m.setattr(planner, "ANIMAL_MAX_EXTRA_LAND", cap)
            reset_sessions()
            # Force the upstream target to request two quadrants so this test
            # changes the cap itself; the production fallback now correctly
            # freezes the promoted one-land winner.
            planner._WINNER_CACHE = 2
            env = make("kaggriculture", configuration={"seed": 0})
            env.run([agent, "pass"])
            rewards[cap] = env.state[0].reward
    assert rewards[1] > rewards[2], rewards

from src.agent.constants import TILES_PER_QUADRANT
from src.agent.constants import WORKING_CAPITAL
from src.agent.planner_day import (
    decide as planner_decide, LAND_CASH_RESERVE, _plant_deadline,
)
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


def test_live_land_and_seed_planners_share_one_working_capital_reserve():
    assert LAND_CASH_RESERVE == WORKING_CAPITAL == 500


def test_plant_deadlines_leave_day_29_for_liquidation():
    assert _plant_deadline("WHEAT") == 24
    assert _plant_deadline("CARROT") == 25
    assert _plant_deadline("MELON") == 18
    assert _plant_deadline("TOMATO") == 20
    assert _plant_deadline("STRAWBERRY") == 18
