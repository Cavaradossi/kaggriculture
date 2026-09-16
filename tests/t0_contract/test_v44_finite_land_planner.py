from tools.build_v44_finite_land_planner import (
    build,
    funding_sells,
    land_plan,
    next_land_cost,
    projected_cash_after_orders,
)
from tools.run_v44_finite_land_planner_train import action_delta, seed_cluster_summary


def _observation(**overrides):
    base = {
        "step": 9 * 24,
        "player": 0,
        "farms": [{
            "money": 3600,
            "hires_today": 0,
            "unlocked_quadrants": ["NW", "NE"],
        }],
        "market": {"prices": {"TOMATO": 40, "WHEAT": 20}},
        "private": {"shed": {"TOMATO": 20, "WHEAT": 40}},
    }
    base.update(overrides)
    return base


def _config(**overrides):
    base = {
        "start_day": 8,
        "end_day": 14,
        "last_hour": 2,
        "required_quadrants": 2,
        "cash_reserve": 1200,
        "allow_inventory_funding": True,
        "min_funding_price": 2,
        "max_funding_sell_orders": 2,
        "max_funding_units_per_order": 8,
        "reserves": {"WHEAT": 18},
    }
    base.update(overrides)
    return base


def test_next_land_cost_follows_engine_extra_land_order():
    assert next_land_cost(1) == 1000
    assert next_land_cost(2) == 2000
    assert next_land_cost(3) == 4000
    assert next_land_cost(4) is None


def test_generated_config_uses_python_literals_not_json_booleans():
    body = build("def agent(observation, configuration=None):\n    return {}\n", _config())
    assert "'allow_inventory_funding': True" in body
    assert '"allow_inventory_funding": true' not in body
    compile(body, "<generated>", "exec")


def test_projected_cash_accounts_for_parent_market_orders():
    orders = [["SELL", "TOMATO", 2], ["BUY_SEED", "WHEAT", 3], ["BUY_LAND"]]
    assert projected_cash_after_orders(3000, orders, {"TOMATO": 50}, 1, 0) == 2070


def test_land_plan_adds_buy_land_when_reserve_is_met():
    plan = land_plan({"market": []}, _observation(), _config(allow_inventory_funding=False))
    assert plan["sell_orders"] == []
    assert plan["land_order"] == ["BUY_LAND"]


def test_land_plan_uses_bounded_inventory_funding_without_touching_reserve():
    obs = _observation(farms=[{
        "money": 2900,
        "hires_today": 0,
        "unlocked_quadrants": ["NW", "NE"],
    }])
    plan = land_plan({"market": []}, obs, _config())
    assert plan["sell_orders"] == [["SELL", "TOMATO", 8]]
    assert plan["land_order"] == ["BUY_LAND"]


def test_land_plan_respects_window_slots_and_existing_land_order():
    assert land_plan({"market": []}, _observation(step=7 * 24), _config()) is None
    assert land_plan({"market": [["BUY_LAND"]]}, _observation(), _config()) is None
    full = {"market": [["SELL", "TOMATO", 1] for _ in range(10)]}
    assert land_plan(full, _observation(), _config()) is None


def test_funding_sells_respects_existing_sales_and_item_reserve():
    orders, raised = funding_sells(
        {"TOMATO": 10, "WHEAT": 30},
        {"TOMATO": 20, "WHEAT": 10},
        {"TOMATO": 4},
        200,
        {
            "reserves": {"WHEAT": 25},
            "min_funding_price": 2,
            "max_funding_sell_orders": 3,
            "max_funding_units_per_order": 8,
        },
    )
    assert orders == [["SELL", "TOMATO", 6], ["SELL", "WHEAT", 5]]
    assert raised == 170


def test_runner_action_delta_reports_land_timing_shift():
    candidate = [{"market": []}, {"market": [["BUY_LAND"]]}]
    control = [{"market": []}, {"market": []}, {"market": [["BUY_LAND"]]}]
    delta = action_delta(candidate, control)
    assert delta["changed_actions"] == 2
    assert delta["candidate_first_land_step"] == 1
    assert delta["control_first_land_step"] == 2
    assert delta["land_step_delta"] == -1


def test_seed_cluster_summary_uses_seed_opponent_clusters():
    rows = [
        {"opponent": "a", "seed": 1, "outcome": 1.0},
        {"opponent": "a", "seed": 1, "outcome": 0.0},
        {"opponent": "a", "seed": 2, "outcome": 1.0},
    ]
    summary = seed_cluster_summary(rows)
    assert summary["n"] == 2
    assert summary["wins"] == 1
    assert summary["draws"] == 1
