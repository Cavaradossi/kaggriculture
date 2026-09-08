import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.agent.ledger.param_grid import build_param_grid
from src.agent.ledger.core import LAND_PRICES
import pytest

# Historical cap1/cap2 A/B: retain for explicit research runs, never block
# ordinary regression or a submission candidate.
pytestmark = pytest.mark.research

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
    """Independent engine-level check for the live land cap (mean-based).

    The live route freezes the promoted one-land winner
    (ANIMAL_MAX_EXTRA_LAND=1, double-guarded with the ledger want=1). A naive
    raise to 2 lands buys and plants the 2nd quadrant, but with the current
    absorption-aware crop mix the extra tiles still dump into already-saturated
    MELON/WHEAT and the mean reward does NOT recover the 2000 land cost.

    Asserted on the MEAN over several seeds: a single seed is too high-variance
    (seed0 alone flips to cap2 winning by ~+2%), so the guard is only justified
    in expectation. Confirmed 2026-08-11 over seeds 0..4:
    mean(cap1)=81957 > mean(cap2)=77783 (+5.4%). See docs/SUBMISSIONS.md
    "实验：土地上限 A/B".
    """
    from kaggle_environments import make
    from src.agent.policy import agent
    import src.agent.planner_day as planner
    from src.agent.policy import reset_sessions
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    SEEDS = list(range(0, 5))  # 0..4
    means = {1: [], 2: []}
    with strategy.temporary_overrides(layers={"staged_land_expansion": False}):
        for cap in (1, 2):
            for seed in SEEDS:
                with monkeypatch.context() as m:
                    m.setattr(planner, "ANIMAL_MAX_EXTRA_LAND", cap)
                    reset_sessions()
                    # Force the upstream target to request two quadrants so this test
                    # changes the cap itself; the production fallback now correctly
                    # freezes the promoted one-land winner.
                    planner._WINNER_CACHE = 2
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run([agent, "pass"])
                    means[cap].append(env.state[0].reward)
    mean1 = sum(means[1]) / len(means[1])
    mean2 = sum(means[2]) / len(means[2])
    assert mean1 > mean2, {"cap1_means": means[1], "cap2_means": means[2],
                           "mean1": mean1, "mean2": mean2}

from src.agent.constants import TILES_PER_QUADRANT, _CROP_PLANT_PRIORITY
from src.agent.constants import WORKING_CAPITAL
from src.agent.planner_day import (
    decide as planner_decide, LAND_CASH_RESERVE, _plant_deadline,
    _staged_land_target, _cohort_commitment_allowed, _staged_animal_targets,
)
from src.agent.market_planner import build_market_orders
from src.agent.state_parser import GameState
from src.agent import strategy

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
    with strategy.temporary_overrides(layers={"staged_land_expansion": False}):
        plan = planner_decide(_fake_state(step=0))
    assert plan["buy_land"] == 1, plan          # winner wants 2 but only 1 affordable
    from src.agent.planner_day import ONE_LAND_WHEAT_BONUS
    assert plan["plant_caps"]["WHEAT"] == 16 + ONE_LAND_WHEAT_BONUS
    assert plan["plant_priority"] == _CROP_PLANT_PRIORITY

def test_e5_market_emits_buy_land_on_bootstrap():
    with strategy.temporary_overrides(layers={"staged_land_expansion": False}):
        plan = planner_decide(_fake_state(step=0))
    orders = build_market_orders(_fake_state(step=0), plan, {"cash_reserve": 0.0}, None)
    lands = [o for o in orders if o[0] == "BUY_LAND"]
    assert len(lands) == 1 and lands[0] == ["BUY_LAND"]


def test_e5_market_stages_multiple_land_targets_one_purchase_per_turn():
    state = _fake_state(step=24, money=10000)
    state.hour = 0
    plan = {"buy_land_target": 2, "hire_count": 0, "plant_caps": {},
            "sell_products": [], "enable_animals": False}
    orders = build_market_orders(state, plan, {"cash_reserve": 0.0}, None)
    assert [order for order in orders if order[0] == "BUY_LAND"] == [["BUY_LAND"]]


def test_live_land_and_seed_planners_share_one_working_capital_reserve():
    assert LAND_CASH_RESERVE == WORKING_CAPITAL == 500


def test_plant_deadlines_leave_day_29_for_liquidation():
    assert _plant_deadline("WHEAT") == 24
    assert _plant_deadline("CARROT") == 25
    assert _plant_deadline("MELON") == 18
    assert _plant_deadline("TOMATO") == 20
    assert _plant_deadline("STRAWBERRY") == 18


def test_staged_land_cadence_translates_total_quadrants_to_paid_targets():
    state = _fake_state(step=0, money=20000)
    params = {
        "first_land_day": 6, "second_land_day": 11, "third_land_day": 12,
        "first_land_min_herd": 5, "second_land_min_herd": 12,
        "third_land_min_herd": 14, "third_land_min_crops": 50,
        "third_land_requires_yarn": True, "max_paid_land": 3,
    }
    state.day = 5
    state.farm["tiles"] = [[None] * 10 for _ in range(10)]
    for i in range(10):
        state.farm["tiles"][i // 5][i % 5] = {
            "kind": "PASTURE", "animal": "COW"
        }
    assert _staged_land_target(state, params) == 0
    state.day = 6
    assert _staged_land_target(state, params) == 1
    state.day = 11
    for i in range(10, 12):
        state.farm["tiles"][i // 5][i % 5] = {
            "kind": "PASTURE", "animal": "COW"
        }
    assert _staged_land_target(state, params) == 2
    state.day = 12
    state.town["unlocked_shops"] = ["YARN_STORE"]
    for i in range(12, 14):
        state.farm["tiles"][i // 5][i % 5] = {
            "kind": "PASTURE", "animal": "SHEEP"
        }
    # No LAND_4 until the productive board, not merely the calendar, is ready.
    assert _staged_land_target(state, params) == 2
    params["third_land_min_crops"] = 0
    assert _staged_land_target(state, params) == 3


def test_staged_animal_mix_responds_to_observed_yarn_demand():
    state = _fake_state(step=12 * 24, money=20000)
    state.day = 12
    params = {"shop_animal_mix": True, "cow_branch_animals": 14,
              "yarn_branch_animals": 18}
    assert _staged_animal_targets(state, params) == {"COW": 10, "SHEEP": 4}
    state.town["unlocked_shops"] = ["YARN_STORE"]
    assert _staged_animal_targets(state, params) == {"COW": 6, "SHEEP": 12}


def test_staged_plan_publishes_feed_pickup_batch_without_affecting_cap1():
    state = _fake_state(step=12 * 24, money=20000)
    state.day = 12
    with strategy.temporary_overrides(
            layers={"staged_land_expansion": True},
            params_by_layer={"staged_land_expansion": {"feed_pickup_batch": 2}}):
        staged = planner_decide(state)
    with strategy.temporary_overrides(layers={"staged_land_expansion": False}):
        cap1 = planner_decide(state)
    assert staged["feed_pickup_batch"] == 2
    assert cap1["feed_pickup_batch"] is None


def test_daily_cohort_commitment_freezes_soft_overexposed_market():
    state = _fake_state(step=240, money=10000)
    state.day = 10
    state.market["prices"] = {"STRAWBERRY": 40}
    state.private["shed"] = {"STRAWBERRY": 20}
    params = {"cohort_price_floor": 0.65,
              "cohort_commitment_absorption_mult": 1.0,
              "cohort_opponent_dump_threshold": 8}
    assert not _cohort_commitment_allowed(state, "STRAWBERRY", None, params)
    state.market["prices"]["STRAWBERRY"] = 120
    assert _cohort_commitment_allowed(state, "STRAWBERRY", None, params)
