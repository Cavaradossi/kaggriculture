from types import SimpleNamespace

import pytest

from src.agent.routing import (greedy_assignment, hungarian_assignment,
                               unit_home_quadrant, zone_assignment)
from src.agent.scheduler_turn import (_behavior_context, _plant_budget,
                                      _routing_tasks, _sort_tasks,
                                      _unit_action, build_turn_actions)
from src.agent.market_planner import _cohort_sell_cap, build_market_orders
from src.agent.planner_day import _staged_land_target
from src.agent.state_parser import GameState
from src.agent import strategy


def _state(inventories, shed=None, animal=None):
    tiles = [[None] * 10 for _ in range(10)]
    tiles[0][0] = {
        "kind": "PASTURE", "animal": animal or "COW", "yield_units": 0,
        "fed_today": False, "cared_today": False,
        "fertilizer_available": False, "consecutive_unfed": 1,
    }
    return GameState({
        "player": 0, "day": 5, "hour": 2, "step": 122,
        "farms": [{"money": 3000, "tiles": tiles, "farmer": [0, 1],
                   "hands": [[0, 0]], "unlocked_quadrants": ["NW"]}],
        "private": {"shed": shed or {}, "seeds": {}, "inventories": inventories},
        "market": {}, "town": {},
    })


def _plan():
    return {"enable_animals": True, "plant_caps": {}, "max_planted": 0}


def test_feed_task_is_compatible_only_with_the_backpack_holding_wheat():
    state = _state([{}, {"WHEAT": 1}])
    tasks = _routing_tasks(state, _plan(), _plant_budget(state))
    feed_index = next(i for i, task in enumerate(tasks) if task["kind"] == "feed")
    assert tasks[feed_index]["compatible"] == {1}
    units = state.unit_positions()
    assert greedy_assignment(units, tasks)[1] == feed_index
    assert hungarian_assignment(units, tasks)[1] == feed_index


def test_missing_backpack_wheat_creates_compatible_shed_pickup_tasks():
    state = _state([{}, {}], shed={"WHEAT": 5})
    tasks = _routing_tasks(state, _plan(), _plant_budget(state))
    assert not any(task["kind"] == "feed" for task in tasks)
    pickup = [task for task in tasks if task["kind"] == "pickup_wheat"]
    assert len(pickup) == 4
    assert all(task["compatible"] == {0, 1} for task in pickup)


def test_sch005_same_turn_wheat_pickups_do_not_exceed_shed_stock():
    state = _state([{}, {}], shed={"WHEAT": 1})
    state.farm["farmer"] = [4, 4]
    state.farm["hands"] = [[5, 4]]
    state.farm["unlocked_quadrants"] = ["NW", "NE", "SW", "SE"]
    plan = dict(_plan(), feed_pickup_batch=1, shared_pickup_budget=True)

    actions = build_turn_actions(state, plan)

    picked = sum(
        action[2] for action in actions
        if action[:2] == ["PICKUP", "WHEAT"]
    )
    assert picked == 1


def test_sch005_default_keeps_historical_unbudgeted_pickup_behavior():
    state = _state([{}, {}], shed={"WHEAT": 1})
    state.farm["farmer"] = [4, 4]
    state.farm["hands"] = [[5, 4]]
    state.farm["unlocked_quadrants"] = ["NW", "NE", "SW", "SE"]
    plan = dict(_plan(), feed_pickup_batch=1, shared_pickup_budget=False)

    actions = build_turn_actions(state, plan)

    picked = sum(
        action[2] for action in actions
        if action[:2] == ["PICKUP", "WHEAT"]
    )
    assert picked == 2


def test_other_backpack_goods_do_not_create_a_false_capacity_constraint():
    # CAP_UNIT_INVENTORY_CAP: 1.32.6 backpacks are unbounded dicts. A unit that
    # already carries wool remains eligible to PICKUP the wheat it needs.
    state = _state([{"WOOL": 99}, {}], shed={"WHEAT": 5})
    tasks = _routing_tasks(state, _plan(), _plant_budget(state))
    pickup = [task for task in tasks if task["kind"] == "pickup_wheat"]
    assert pickup and all(task["compatible"] == {0, 1} for task in pickup)


def test_malformed_farmer_positions_are_dropped_from_unit_positions():
    state = _state([{}, {}])
    state.farm["farmer"] = [4, 4, 9]
    state.farm["hands"] = [[5, 5], [6, 6, 7], "bad"]
    assert state.unit_positions() == [(5, 5)]


def test_valid_farmer_keeps_only_valid_hand_positions():
    state = _state([{}, {}])
    state.farm["farmer"] = [4, 4]
    state.farm["hands"] = [[5, 5], [6, 6, 7], ["bad", 2]]
    assert state.unit_positions() == [(4, 4), (5, 5)]


def test_occupied_animal_structures_ignore_empty_coops_and_pastures():
    state = _state([{}, {}])
    state.farm["tiles"][0][0] = {
        "kind": "PASTURE", "yield_units": 0, "fed_today": False,
        "cared_today": False, "fertilizer_available": False,
        "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][1] = {
        "kind": "COOP", "animal": "GOOSE", "yield_units": 0,
        "fed_today": False, "cared_today": False,
        "fertilizer_available": False, "consecutive_unfed": 1,
    }

    assert len(state.animal_structures()) == 2
    assert state.occupied_animal_structures() == [(1, 0, state.farm["tiles"][0][1])]


def test_staged_land_target_ignores_empty_animal_structures():
    state = _state([{}, {}])
    state.day = 6
    state.hour = 0
    state.step = state.day * 24
    state.farm["tiles"][0][0] = {
        "kind": "PASTURE", "yield_units": 0, "fed_today": False,
        "cared_today": False, "fertilizer_available": False,
        "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][1] = {
        "kind": "PASTURE", "yield_units": 0, "fed_today": False,
        "cared_today": False, "fertilizer_available": False,
        "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][2] = {
        "kind": "PASTURE", "yield_units": 0, "fed_today": False,
        "cared_today": False, "fertilizer_available": False,
        "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][3] = {
        "kind": "PASTURE", "yield_units": 0, "fed_today": False,
        "cared_today": False, "fertilizer_available": False,
        "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][4] = {
        "kind": "PASTURE", "yield_units": 0, "fed_today": False,
        "cared_today": False, "fertilizer_available": False,
        "consecutive_unfed": 0,
    }

    assert _staged_land_target(state) == 0
    assert _behavior_context(state)["herd"] == 0


def test_malformed_shed_and_tile_values_do_not_break_routing():
    state = _state([{}, {}], shed={"WHEAT": "bad", "FERTILIZER": float("nan")})
    state.farm["tiles"][0][0] = {
        "kind": "PASTURE", "animal": "COW", "yield_units": 0,
        "fed_today": False, "cared_today": False,
        "fertilizer_available": False, "consecutive_unfed": "bad",
    }
    plan = _plan()
    tasks = _routing_tasks(state, plan, _plant_budget(state))
    assert isinstance(tasks, list)
    assert all(
        isinstance(task, dict) and {"target", "rank", "kind", "seq", "compatible"} <= set(task)
        for task in tasks
    )


def test_nonfinite_tile_numbers_do_not_break_routing():
    state = _state([{}, {}], shed={"WHEAT": float("inf")})
    state.farm["tiles"][0][0] = {
        "kind": "PLANT", "crop": "WHEAT", "yield_units": float("nan"),
        "planted_day": "bad", "consecutive_unwatered": float("inf"),
        "watered_today": False,
    }
    tasks = _routing_tasks(state, _plan(), _plant_budget(state))
    assert isinstance(tasks, list)
    assert all(isinstance(task, dict) for task in tasks)


def test_incompatible_nearest_task_does_not_steal_assignment():
    units = [(0, 0), (9, 9)]
    tasks = [
        {"target": (0, 0), "rank": 0, "kind": "private", "compatible": {1}},
        {"target": (9, 9), "rank": 1, "kind": "public", "compatible": {0, 1}},
    ]
    assert hungarian_assignment(units, tasks) == [1, 0]


def test_zone_assignment_is_unmodified_with_only_nw_unlocked():
    """The zone experiment must be a no-op before any expansion is unlocked."""
    units = [(0, 0), (4, 4)]
    tasks = [
        {"target": (1, 1), "rank": 0, "kind": "work"},
        {"target": (4, 4), "rank": 1, "kind": "pickup_wheat"},
    ]
    homes = [unit_home_quadrant(i, ["NW"]) for i in range(len(units))]
    assert homes == ["NW", "NW"]
    assert zone_assignment(
        units, tasks, homes, lambda x, y: "NW", zone_penalty=6, shed_penalty=4
    ) == hungarian_assignment(units, tasks)


def test_spatial_crop_bias_is_consumed_after_herd_target_is_reached():
    state = _state([{}, {}])
    state.farm["unlocked_quadrants"] = ["NW", "NE", "SW"]
    state.farm["tiles"][0][0] = {
        "kind": "PASTURE", "animal": "COW", "yield_units": 0,
        "fed_today": True, "cared_today": True,
        "fertilizer_available": False, "consecutive_unfed": 0,
    }
    plan = {
        "enable_animals": True, "animal_target": 1,
        "plant_caps": {"STRAWBERRY": 3}, "max_planted": 3,
        "staged_cap2": True, "buy_land_target": 2,
        "plant_priority": ["STRAWBERRY"], "spatial_cluster": True,
        "plant_quadrants": {"STRAWBERRY": ["SW", "NE", "NW"]},
    }
    budget = _plant_budget(state)
    budget["seeds"]["STRAWBERRY"] = 3
    tasks = _routing_tasks(state, plan, budget)
    free = [task for task in tasks if task["kind"] == "free"]
    assert free
    sw_bias = min(task["bias"] for task in free
                  if state.quadrant_of(*task["target"]) == "SW")
    nw_bias = min(task["bias"] for task in free
                  if state.quadrant_of(*task["target"]) == "NW")
    assert sw_bias < nw_bias


def test_cap1_spatial_layer_changes_only_layout_flag():
    from src.agent.planner_day import decide

    state = _state([{}, {}])
    with strategy.temporary_overrides(layers={"spatial_cluster": False}):
        base = decide(state)
    with strategy.temporary_overrides(layers={"spatial_cluster": True}):
        candidate = decide(state)
    changed = {key for key in candidate if candidate[key] != base[key]}
    assert changed == {"spatial_cluster"}
    assert candidate["spatial_cluster"] is True


def test_capital_payback_stops_late_new_animal_commitments_only():
    from src.agent.planner_day import decide

    state = _state([{}, {}])
    state.day = 20
    state.hour = 0
    state.step = state.day * 24
    state.farm["tiles"][0][0] = {
        "kind": "PASTURE", "animal": "COW", "yield_units": 0,
        "fed_today": True, "cared_today": True,
        "fertilizer_available": False, "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][1] = {
        "kind": "PASTURE", "animal": "SHEEP", "yield_units": 0,
        "fed_today": True, "cared_today": True,
        "fertilizer_available": False, "consecutive_unfed": 0,
    }

    with strategy.temporary_overrides(layers={strategy.L_CAPITAL_PAYBACK: False}):
        base = decide(state)
    with strategy.temporary_overrides(layers={strategy.L_CAPITAL_PAYBACK: True}):
        candidate = decide(state)

    assert base["animal_target"] > 2
    assert candidate["animal_target"] == 2
    assert candidate["capital_payback"] is True


def test_animal_roi_guard_blocks_unpayable_species_targets_only():
    from src.agent.planner_day import decide

    state = _state([{}, {}])
    state.day = 22
    state.hour = 0
    state.step = state.day * 24
    state.market["prices"] = {"MILK": 160, "WOOL": 200, "EGG": 50}
    state.farm["unlocked_quadrants"] = ["NW", "NE", "SW"]
    state.farm["tiles"][0][0] = {
        "kind": "PASTURE", "animal": "COW", "yield_units": 0,
        "fed_today": True, "cared_today": True,
        "fertilizer_available": False, "consecutive_unfed": 0,
    }
    state.farm["tiles"][0][1] = {
        "kind": "PASTURE", "animal": "SHEEP", "yield_units": 0,
        "fed_today": True, "cared_today": True,
        "fertilizer_available": False, "consecutive_unfed": 0,
    }

    with strategy.temporary_overrides(layers={strategy.L_ANIMAL_ROI_GUARD: False}):
        base = decide(state)
    with strategy.temporary_overrides(layers={strategy.L_ANIMAL_ROI_GUARD: True}):
        candidate = decide(state)

    assert base["animal_target"] > candidate["animal_target"]
    assert candidate["animal_targets"]["COW"] == 1
    assert candidate["animal_targets"]["SHEEP"] == 1
    assert candidate["animal_roi_guard"] is True


@pytest.mark.archive
def test_option_consumer_requires_joint_macro_preconditions():
    from src.agent.planner_day import decide

    state = _state([{}, {}])
    state.day = 9
    state.hour = 0
    state.step = state.day * 24
    state.farm["money"] = 3200
    state.farm["hands"] = [[0, 0], [1, 0], [2, 0], [3, 0]]
    state.farm["unlocked_quadrants"] = ["NW", "NE"]
    for idx in range(10):
        state.farm["tiles"][idx // 10][idx % 10] = {
            "kind": "PASTURE", "animal": "COW", "yield_units": 0,
            "fed_today": True, "cared_today": True,
            "fertilizer_available": False, "consecutive_unfed": 0,
        }
    for idx in range(10, 46):
        state.farm["tiles"][idx // 10][idx % 10] = {
            "kind": "PLANT", "crop": "WHEAT", "planted_day": 8,
            "yield_units": 0, "watered_today": True,
            "consecutive_unwatered": 0,
        }

    with strategy.temporary_overrides(layers={strategy.L_OPTION_CONSUMER: False}):
        base = decide(state)
    with strategy.temporary_overrides(layers={strategy.L_OPTION_CONSUMER: True}):
        candidate = decide(state)

    assert base["option_consumer"] is False
    assert candidate["option_consumer"] is True
    assert candidate["option_consumer_state"]["triggered"] is True
    assert candidate["buy_land_target"] >= base["buy_land_target"]
    assert candidate["hire_count"] > base["hire_count"]
    assert candidate["hire_count"] == 10
    assert candidate["plant_caps"]["STRAWBERRY"] >= 40
    assert candidate["plant_caps"]["MELON"] <= base["plant_caps"]["MELON"]


@pytest.mark.archive
def test_option_consumer_is_noop_when_cash_gate_fails():
    from src.agent.planner_day import decide

    state = _state([{}, {}])
    state.day = 10
    state.hour = 0
    state.step = state.day * 24
    state.farm["money"] = 1000
    state.farm["unlocked_quadrants"] = ["NW", "NE"]

    with strategy.temporary_overrides(layers={strategy.L_OPTION_CONSUMER: True}):
        candidate = decide(state)

    assert candidate["option_consumer"] is True
    assert candidate["option_consumer_state"]["triggered"] is False


@pytest.mark.archive
def test_herd_feed_oracle_preserves_wheat_runway_before_cash_crops():
    from src.agent.planner_day import decide

    state = _state([{}, {}], shed={"WHEAT": 1})
    state.day = 15
    state.hour = 0
    state.step = state.day * 24
    state.farm["money"] = 8000
    state.farm["unlocked_quadrants"] = ["NW", "NE", "SW"]
    for idx in range(12):
        state.farm["tiles"][idx // 10][idx % 10] = {
            "kind": "PASTURE", "animal": "COW", "yield_units": 0,
            "fed_today": True, "cared_today": True,
            "fertilizer_available": False, "consecutive_unfed": 0,
        }
    for idx in range(12, 16):
        state.farm["tiles"][idx // 10][idx % 10] = {
            "kind": "PLANT", "crop": "WHEAT", "planted_day": 13,
            "yield_units": 0, "watered_today": True,
            "consecutive_unwatered": 0,
        }
    for idx in range(16, 26):
        state.farm["tiles"][idx // 10][idx % 10] = {
            "kind": "PLANT", "crop": "STRAWBERRY", "planted_day": 10,
            "yield_units": 0, "watered_today": True,
            "consecutive_unwatered": 0,
        }

    with strategy.temporary_overrides(layers={strategy.L_HERD_FEED_ORACLE: False}):
        base = decide(state)
    with strategy.temporary_overrides(layers={strategy.L_HERD_FEED_ORACLE: True}):
        candidate = decide(state)

    assert candidate["herd_feed_oracle"] is True
    assert candidate["herd_feed_oracle_state"]["triggered"] is True
    assert candidate["plant_priority"][0] == "WHEAT"
    assert candidate["seed_priority"][0] == "WHEAT"
    assert candidate["plant_caps"]["WHEAT"] >= base["plant_caps"]["WHEAT"]
    assert candidate["plant_caps"]["STRAWBERRY"] == state.crop_count("STRAWBERRY")
    assert candidate["plant_caps"]["MELON"] == state.crop_count("MELON")


@pytest.mark.archive
def test_herd_feed_oracle_is_noop_when_wheat_runway_is_sufficient():
    from src.agent.planner_day import decide

    state = _state([{}, {}], shed={"WHEAT": 40})
    state.day = 15
    state.hour = 0
    state.step = state.day * 24
    state.farm["unlocked_quadrants"] = ["NW", "NE", "SW"]
    for idx in range(12):
        state.farm["tiles"][idx // 10][idx % 10] = {
            "kind": "PASTURE", "animal": "COW", "yield_units": 0,
            "fed_today": True, "cared_today": True,
            "fertilizer_available": False, "consecutive_unfed": 0,
        }

    with strategy.temporary_overrides(layers={strategy.L_HERD_FEED_ORACLE: False}):
        base = decide(state)
    with strategy.temporary_overrides(layers={strategy.L_HERD_FEED_ORACLE: True}):
        candidate = decide(state)

    assert candidate["herd_feed_oracle"] is True
    assert candidate["herd_feed_oracle_state"]["triggered"] is False
    assert candidate["plant_caps"] == base["plant_caps"]
    assert candidate["plant_priority"] == base["plant_priority"]


def test_cohort_sell_cap_is_noop_for_cap1_plan():
    state = _state([{}, {}])
    plan = {"cohort_control": False}
    assert _cohort_sell_cap(state, "STRAWBERRY", 16, None, plan, False) == 16


def test_cohort_sell_cap_uses_absorption_and_terminal_override():
    state = _state([{}, {}])
    state.market["prices"] = {"STRAWBERRY": 40}
    plan = {"cohort_control": True, "cohort_price_floor": 0.65,
            "cohort_opponent_dump_threshold": 8}
    assert _cohort_sell_cap(state, "STRAWBERRY", 16, None, plan, False) == 1
    dumping = {"STRAWBERRY": SimpleNamespace(value={
        "Q_buy_opp": (0, 0), "Q_sell_opp": (9, 9),
    })}
    assert _cohort_sell_cap(state, "STRAWBERRY", 16, dumping, plan, False) == 0
    assert _cohort_sell_cap(state, "STRAWBERRY", 16, None, plan, True) == 16


def test_phase_policy_sell_cadence_is_default_off():
    state = _state([{}, {}], shed={"WHEAT": 20, "CARROT": 20, "MELON": 20})
    state.day = 13
    state.hour = 2
    state.step = state.day * 24 + state.hour
    plan = {
        "enable_animals": False,
        "sell_products": ["WHEAT", "CARROT", "MELON"],
        "plant_caps": {}, "max_planted": 0,
    }

    with strategy.temporary_overrides(layers={"dead_stock_sell": False}):
        default_orders = build_market_orders(state, plan, {}, None)
        on_plan = dict(plan, phase_policy=True,
                       phase_sell_slots={"production": 2},
                       phase_sell_cap={"production": 5})
        candidate_orders = build_market_orders(state, on_plan, {}, None)

    assert default_orders[:3] == [
        ["SELL", "WHEAT", 16],
        ["SELL", "CARROT", 16],
        ["SELL", "MELON", 16],
    ]
    assert candidate_orders[:2] == [
        ["SELL", "WHEAT", 5],
        ["SELL", "CARROT", 5],
    ]
    assert len(candidate_orders) == 2


def test_market_priority_reorders_only_the_sell_sequence():
    state = _state([{}, {}], shed={"MELON": 1, "WHEAT": 100})
    plan = {
        "enable_animals": False,
        "sell_products": ["MELON", "WHEAT"],
        "plant_caps": {}, "max_planted": 0,
    }

    with strategy.temporary_overrides(layers={"dead_stock_sell": False}):
        default_orders = build_market_orders(state, plan, {}, None)
        priority_orders = build_market_orders(
            state, dict(plan, market_priority=True), {}, None
        )

    assert default_orders[:2] == [
        ["SELL", "MELON", 1],
        ["SELL", "WHEAT", 16],
    ]
    assert priority_orders[:2] == [
        ["SELL", "WHEAT", 16],
        ["SELL", "MELON", 1],
    ]
    assert {tuple(order) for order in default_orders} == {
        ("SELL", "MELON", 1), ("SELL", "WHEAT", 16)
    }
    assert {tuple(order) for order in priority_orders} == {
        ("SELL", "MELON", 1), ("SELL", "WHEAT", 16)
    }


def test_opponent_supply_pressure_front_runs_visible_melon_supply():
    state = _state([{}, {}], shed={"WHEAT": 100, "MELON": 40})
    opp_tiles = [[None] * 10 for _ in range(10)]
    for i in range(12):
        y, x = divmod(i, 5)
        opp_tiles[y][x] = {
            "kind": "PLANT", "crop": "MELON", "planted_day": -12,
            "yield_units": 6, "watered_today": True,
            "consecutive_unwatered": 0,
        }
    state.farms.append({
        "money": 3000, "tiles": opp_tiles, "farmer": [0, 1],
        "hands": [], "unlocked_quadrants": ["NW"],
    })
    plan = {
        "enable_animals": False,
        "sell_products": ["WHEAT", "MELON"],
        "plant_caps": {}, "max_planted": 0,
    }

    default_orders = build_market_orders(state, plan, {}, None)
    with strategy.temporary_overrides(
            layers={strategy.L_OPPONENT_SUPPLY_PRESSURE: True}):
        pressure_orders = build_market_orders(
            state, dict(plan, opponent_supply_pressure=True), {}, None
        )

    assert default_orders[:2] == [
        ["SELL", "WHEAT", 16],
        ["SELL", "MELON", 16],
    ]
    assert pressure_orders[:2] == [
        ["SELL", "MELON", 32],
        ["SELL", "WHEAT", 16],
    ]


def test_supply_aware_macro_front_runs_melon_when_triggered():
    state = _state([{}, {}], shed={"WHEAT": 100, "MELON": 80})
    state.day = 10
    state.hour = 2
    state.step = 242
    plan = {
        "enable_animals": False,
        "sell_products": ["WHEAT", "MELON"],
        "plant_caps": {}, "max_planted": 0,
        "supply_aware_macro_triggered": True,
    }

    with strategy.temporary_overrides(
            layers={strategy.L_SUPPLY_AWARE_MACRO: True}):
        orders = build_market_orders(state, plan, {}, None)

    assert orders[:2] == [
        ["SELL", "MELON", 48],
        ["SELL", "WHEAT", 16],
    ]


def test_pressure_exec_macro_front_runs_melon_when_triggered():
    state = _state([{}, {}], shed={"WHEAT": 100, "MELON": 80})
    plan = {
        "enable_animals": False,
        "sell_products": ["WHEAT", "MELON"],
        "plant_caps": {}, "max_planted": 0,
        "pressure_exec_macro_state": {
            "triggered": True,
            "product": "MELON",
            "sell_cap": 48,
        },
    }

    orders = build_market_orders(state, plan, {}, None)

    assert orders[:2] == [
        ["SELL", "MELON", 48],
        ["SELL", "WHEAT", 16],
    ]


def test_pressure_exec_macro_biases_melon_harvest_tasks():
    state = _state([{}, {}])
    state.farm["tiles"][0][1] = {
        "kind": "PLANT", "crop": "MELON", "planted_day": -10,
        "yield_units": 6, "watered_today": True,
        "consecutive_unwatered": 0,
    }
    state.farm["tiles"][0][2] = {
        "kind": "PLANT", "crop": "WHEAT", "planted_day": -4,
        "yield_units": 6, "watered_today": True,
        "consecutive_unwatered": 0,
    }
    plan = {
        "enable_animals": False,
        "plant_caps": {}, "max_planted": 0,
        "pressure_exec_macro_state": {
            "triggered": True,
            "product": "MELON",
        },
    }

    tasks = _routing_tasks(state, plan, _plant_budget(state))
    harvests = [task for task in tasks if task["kind"] == "harvest"]

    assert min(task["bias"] for task in harvests if task["target"] == (1, 0)) < 0
    assert min(task["bias"] for task in harvests if task["target"] == (2, 0)) == 0


def test_colocated_units_do_not_duplicate_an_in_place_harvest():
    state = _state([{}, {}])
    state.farm["tiles"][0][0] = {
        "kind": "PLANT", "crop": "WHEAT", "planted_day": 0,
        "yield_units": 4, "watered_today": True,
        "consecutive_unwatered": 0,
    }
    state.farm["farmer"] = [0, 0]
    state.farm["hands"] = [[0, 0]]
    actions = build_turn_actions(
        state, {"enable_animals": False, "plant_caps": {}, "max_planted": 0}
    )
    assert sum(action == ["HARVEST"] for action in actions) == 1


def test_colocated_units_do_not_duplicate_an_in_place_plant():
    state = _state([{}, {}])
    state.farm["tiles"][0][0] = None
    state.farm["tiles"][0][1] = None
    state.farm["farmer"] = [0, 0]
    state.farm["hands"] = [[0, 0]]
    state.private["seeds"] = {"WHEAT": 2}
    actions = build_turn_actions(
        state, {
            "enable_animals": False,
            "plant_caps": {"WHEAT": 2},
            "max_planted": 2,
        }
    )

    assert sum(action == ["PLANT", "WHEAT"] for action in actions) == 1


def test_shed_access_tile_is_never_selected_as_a_plant_target():
    state = _state([{}])
    state.farm["tiles"][4][4] = None
    state.farm["farmer"] = [4, 4]
    state.private["seeds"] = {"WHEAT": 1}
    actions = build_turn_actions(
        state, {
            "enable_animals": False,
            "plant_caps": {"WHEAT": 1},
            "max_planted": 1,
        }
    )

    assert actions[0] != ["PLANT", "WHEAT"]


def test_sch004_does_not_plant_when_no_same_day_water_turn_remains():
    plan = {
        "enable_animals": False,
        "plant_caps": {"WHEAT": 1},
        "max_planted": 1,
    }
    early = _state([{}])
    early.hour = 22
    early.farm["tiles"][0][0] = None
    early.private["seeds"] = {"WHEAT": 1}
    assert build_turn_actions(early, plan)[0] == ["PLANT", "WHEAT"]

    late = _state([{}])
    late.hour = 23
    late.farm["tiles"][0][0] = None
    late.private["seeds"] = {"WHEAT": 1}
    assert build_turn_actions(late, plan)[0] == ["PASS"]


def test_deadline_sched_defers_free_tile_planting_for_dying_crop():
    state = _state([{}])
    state.farm["tiles"] = [[None] * 10 for _ in range(10)]
    state.farm["farmer"] = [0, 0]
    state.farm["unlocked_quadrants"] = ["NW"]
    state.private["seeds"] = {"WHEAT": 1}
    state.farm["tiles"][0][2] = {
        "kind": "PLANT", "crop": "WHEAT", "planted_day": 0,
        "yield_units": 0, "watered_today": False,
        "consecutive_unwatered": 1,
    }
    plan = {
        "enable_animals": False,
        "plant_caps": {"WHEAT": 2},
        "max_planted": 2,
    }

    assert build_turn_actions(state, plan)[0] == ["PLANT", "WHEAT"]
    urgent_plan = dict(plan, deadline_sched=True)
    assert build_turn_actions(state, urgent_plan)[0] == ["EAST"]


def test_sch010_stale_preferred_free_task_is_locally_repaired():
    state = _state([{}])
    state.farm["farmer"] = [0, 0]
    plan = {
        "enable_animals": False,
        "plant_caps": {"WHEAT": 1, "CARROT": 1},
        "max_planted": 2,
        "spatial_cluster": True,
    }
    budget = {
        "total": 1,
        "per_crop": {"WHEAT": 1, "CARROT": 0},
        "seeds": {"WHEAT": 0, "CARROT": 1},
    }
    stale = {
        "target": (0, 4), "rank": 3, "kind": "free",
        "crop": "WHEAT", "compatible": {0},
    }

    assert _unit_action(
        (0, 0), state, plan, claimed=set(), budget=budget, unit_idx=0,
        preferred_task=stale,
    ) == ["EAST"]


@pytest.mark.parametrize("replacement,target,expected", [
    ({"kind": "WEED"}, (0, 4), ["SOUTH"]),
    ({"kind": "PASTURE", "animal": "COW"}, (0, 4), ["PASS"]),
    ("LOCKED", (5, 0), ["PASS"]),
])
def test_sch003_stale_free_target_is_repaired_when_board_changes(
        replacement, target, expected):
    state = _state([{}])
    state.farm["farmer"] = [0, 0]
    for y in range(5):
        for x in range(5):
            state.farm["tiles"][y][x] = {
                "kind": "PASTURE", "animal": "COW",
            }
    state.farm["tiles"][target[1]][target[0]] = replacement
    state.farm["unlocked_quadrants"] = ["NW"]
    plan = {
        "enable_animals": False,
        "plant_caps": {"WHEAT": 1},
        "max_planted": 1,
    }
    budget = {
        "total": 0,
        "per_crop": {"WHEAT": 0},
        "seeds": {"WHEAT": 1},
    }
    stale = {
        "target": target, "rank": 3, "kind": "free",
        "crop": "WHEAT", "compatible": {0},
    }

    action = _unit_action(
        (0, 0), state, plan, claimed=set(), budget=budget, unit_idx=0,
        preferred_task=stale,
    )
    assert action == expected, action


def test_sch001_empty_or_missing_plan_returns_pass_per_unit():
    state = _state([{}, {}])
    state.farm["farmer"] = [0, 0]
    state.farm["hands"] = [[0, 1], [1, 0]]
    state.farm["tiles"][0][0] = {
        "kind": "PLANT", "crop": "WHEAT", "planted_day": 0,
        "yield_units": 4, "watered_today": True,
        "consecutive_unwatered": 0,
    }

    assert build_turn_actions(state, {}) == [["PASS"], ["PASS"], ["PASS"]]
    assert build_turn_actions(state, None) == [["PASS"], ["PASS"], ["PASS"]]


def test_sch002_same_rank_tasks_keep_stable_insertion_order():
    tasks = [
        {"target": (3, 3), "rank": 1, "bias": 0, "seq": 2, "kind": "late"},
        {"target": (1, 1), "rank": 1, "bias": 0, "seq": 1, "kind": "middle"},
        {"target": (2, 2), "rank": 1, "bias": 0, "seq": 0, "kind": "early"},
    ]

    sorted_tasks = _sort_tasks(tasks)

    assert [task["kind"] for task in sorted_tasks] == ["early", "middle", "late"]


def test_herd_expansion_builds_multiple_structures_when_below_target():
    """Multiple hands may commit animal structures in the SAME turn (no 1/turn cap).

    Earlier a "structure-commit" fix capped herd expansion at one pasture per
    turn to avoid a same-observation over-build race. The paired win-rate gate
    (champion head-to-head, `tools/winrate_gate.py`) showed the conservative
    cap *lowered* mean balance (~-2000 vs the champion's faster ramp) and the
    online champion (no cap) out-scored the capped build 692.8 > 680.2. The
    fast ramp is the better behaviour, so this test guards that we do NOT
    re-introduce a per-turn cap: with 8 hands and target 13 (> 12 pre-built),
    several BUILD_PASTURE are emitted in one turn.
    """
    tiles = [[None] * 10 for _ in range(10)]
    for x in range(5):
        for y in range(3):
            if len([t for row in tiles for t in row if t is not None]) >= 12:
                break
            tiles[y][x] = {
                "kind": "PASTURE", "animal": "COW", "yield_units": 0,
                "fed_today": True, "cared_today": True,
                "fertilizer_available": False, "consecutive_unfed": 0,
            }
    positions = [[x, 4] for x in range(1, 9)]
    state = GameState({
        "player": 0, "day": 20, "hour": 2, "step": 482,
        "farms": [{"money": 10000, "tiles": tiles, "farmer": [0, 4],
                   "hands": positions, "unlocked_quadrants": ["NW", "NE"]}],
        "private": {"shed": {}, "seeds": {}, "inventories": [{} for _ in range(9)]},
        "market": {}, "town": {},
    })
    plan = {"enable_animals": True, "animal_species": "COW",
            "animal_target": 13, "plant_caps": {}, "max_planted": 0}
    actions = build_turn_actions(state, plan)
    n_build = sum(action == ["BUILD_PASTURE"] for action in actions)
    assert n_build > 1, (
        f"herd expansion must not be capped at one structure/turn "
        f"(fast ramp beats the conservative cap); got {n_build}")
