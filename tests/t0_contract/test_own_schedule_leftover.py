"""Last-day leftover symptoms are diagnostic, not a promotion metric."""
from tools.own_schedule_leftover import (
    count_unfilled_sells,
    last_day_symptom,
    update_last_day_stats,
    empty_last_day_stats,
)
from tools.own_schedule_panel import stage0_decision


def test_harvest_left_on_field_is_a_last_day_symptom():
    assert last_day_symptom({"harvestable_yield_final": 3}) is True


def test_shed_goods_alone_are_not_a_symptom():
    assert last_day_symptom({
        "harvestable_yield_final": 0,
        "last_day_execution_noops": 0,
        "unfilled_sell_orders": 0,
        "backpack_units_max_last_day": 0,
        "shed_at_capacity_last_day": False,
        "shed_nonseed_max_last_day": 80,
    }) is False


def test_backpack_only_counts_with_full_shed():
    assert last_day_symptom({
        "backpack_units_max_last_day": 4,
        "shed_at_capacity_last_day": False,
    }) is False
    assert last_day_symptom({
        "backpack_units_max_last_day": 4,
        "shed_at_capacity_last_day": True,
    }) is True


def test_unfilled_sell_compares_requested_qty_to_shed_drop():
    assert count_unfilled_sells([["SELL", "WHEAT", 5]], {"WHEAT": 5}, {"WHEAT": 5}) == 1
    assert count_unfilled_sells([["SELL", "WHEAT", 5]], {"WHEAT": 5}, {"WHEAT": 0}) == 0


def test_update_ignores_days_before_last():
    stats = empty_last_day_stats()
    before = {"day": 10, "player": 0, "private": {"shed": {}, "inventories": [{}]},
              "farms": [{"tiles": [], "hires_today": 0}]}
    after = dict(before)
    update_last_day_stats(stats, before, after, {"market": []}, 2)
    assert stats["last_day_steps"] == 0
    assert stats["last_day_execution_noops"] == 0


def test_stage0_continue_requires_loss_and_symptom():
    fast = [{
        "opponent_id": "oss-seven-turn-rescue",
        "seed": 4604,
        "candidate_first": True,
        "wdl": "L",
        "status": "DONE",
        "our_reward": 1,
        "opp_reward": 2,
    }]
    inst = [{
        "opponent_id": "oss-seven-turn-rescue",
        "seed": 4604,
        "candidate_first": True,
        "last_day_symptom": True,
        "last_day": {"harvestable_yield_final": 2},
        "route": {"route_kind": "default_plan_0"},
    }]
    decision = stage0_decision(fast, inst, [])
    assert decision["verdict"] == "CONTINUE_TERMINAL"
    assert decision["continue_terminal"] is True


def test_stage0_losses_without_symptom_skip_terminal():
    fast = [{
        "opponent_id": "oss-shop-router-0908",
        "seed": 4604,
        "candidate_first": True,
        "wdl": "L",
        "status": "DONE",
    }]
    inst = [{
        "opponent_id": "oss-shop-router-0908",
        "seed": 4604,
        "candidate_first": True,
        "last_day_symptom": False,
        "status": "DONE",
    }]
    decision = stage0_decision(fast, inst, [])
    assert decision["verdict"] == "SKIP_TERMINAL_CONTINUE_MIDGAME"
    assert decision["continue_midgame"] is True


def test_stage0_overlay_losses_continue_terminal_without_leftover():
    fast = [{
        "opponent_id": "oss-seven-turn-rescue",
        "seed": 4604,
        "candidate_first": True,
        "wdl": "L",
        "status": "DONE",
        "our_reward": 100.0,
        "opp_reward": 105.0,
    }]
    decision = stage0_decision(fast, [], [])
    assert decision["verdict"] == "CONTINUE_TERMINAL"
    assert decision["continue_terminal"] is True


def test_stage0_no_losses_is_saturated_not_a_win():
    fast = [{
        "opponent_id": "tschinkel-router",
        "seed": 4604,
        "candidate_first": True,
        "wdl": "W",
        "status": "DONE",
    }]
    decision = stage0_decision(fast, [], [])
    assert decision["verdict"] == "SCREEN_SATURATED"
    assert decision["run_shelf_remainder"] is True


def test_stage0_missing_examiner_blocks():
    decision = stage0_decision([], [], [{"opponent_id": "oss-seven-turn-rescue"}])
    assert decision["verdict"] == "BLOCKED"
