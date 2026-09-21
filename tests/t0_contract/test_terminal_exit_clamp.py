"""Contract checks for the terminal exit clamp layer."""
from __future__ import annotations

import copy

import pytest

from tools.terminal_exit_clamp import (
    LAST_STEP, MAX_ORDERS, TERMINAL_WINDOW_START, TerminalExitState, clamp_market_orders,
    decide,
)


def observation(step, shed, extra=None):
    base = {"step": step, "player": 0, "private": {"shed": dict(shed)},
            "market": {"inventory": {}, "prices": {}}}
    base.update(extra or {})
    return base


def parent_action(market, hands=None):
    return {"farmer": ["PASS"], "hands": hands or [["PASS"]], "market": market}


def test_outside_the_window_the_parent_action_is_returned_unchanged():
    state = TerminalExitState()
    for step in (0, 144, 623):
        action = parent_action([["SELL", "WHEAT", 40], ["HIRE"]])
        snapshot = copy.deepcopy(action)
        assert decide(observation(step, {"WHEAT": 1}), action, state) == snapshot


def test_a_sell_beyond_the_shed_is_clamped_and_the_rest_of_the_turn_survives():
    state = TerminalExitState()
    action = parent_action([["SELL", "CARROT", 27], ["SELL", "WHEAT", 5], ["HIRE"]])
    result = decide(observation(TERMINAL_WINDOW_START, {"WHEAT": 9}), action, state)
    assert ["SELL", "CARROT", 27] not in result["market"], "an empty shed must not be asked"
    assert ["SELL", "WHEAT", 5] in result["market"], "a later real order must not be aborted"
    assert ["HIRE"] in result["market"]
    assert state.unsold == {"CARROT": 27}


def test_remainder_is_offered_again_on_a_later_turn_once_the_goods_exist():
    state = TerminalExitState()
    clamp_market_orders([["SELL", "MELON", 12]], {}, state)
    assert state.unsold == {"MELON": 12}
    orders, held = clamp_market_orders([], {"MELON": 5}, state)
    assert orders == [["SELL", "MELON", 5]]
    assert held == {"MELON": 7}
    assert state.unsold == {"MELON": 7}


def test_partial_shed_clamps_to_what_is_held_and_keeps_the_difference():
    state = TerminalExitState()
    orders, held = clamp_market_orders([["SELL", "WHEAT", 30]], {"WHEAT": 12}, state)
    assert orders == [["SELL", "WHEAT", 12]]
    assert held == {"WHEAT": 18}


def test_two_orders_for_the_same_item_never_double_spend_the_shed():
    state = TerminalExitState()
    orders, _ = clamp_market_orders(
        [["SELL", "EGG", 6], ["SELL", "EGG", 6]], {"EGG": 8}, state)
    assert sum(int(order[2]) for order in orders if order[0] == "SELL") == 8


def test_order_slot_cap_and_last_step_are_respected():
    state = TerminalExitState()
    many = [["SELL", item, 3] for item in
            ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL",
             "FERTILIZER", "WHEAT", "CARROT")]
    shed = {item: 40 for item in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG",
                                  "MILK", "WOOL", "FERTILIZER")}
    orders, _ = clamp_market_orders(many, shed, state)
    assert len(orders) <= MAX_ORDERS
    assert decide(observation(LAST_STEP, shed), parent_action(many), state)["market"]


def test_non_sell_and_unknown_product_orders_pass_through_untouched():
    state = TerminalExitState()
    orders, held = clamp_market_orders(
        [["BUY_PRODUCT", "WHEAT", 4], ["SELL", "GOOSE", 2], ["HIRE"]],
        {"WHEAT": 0}, state)
    assert ["BUY_PRODUCT", "WHEAT", 4] in orders and ["HIRE"] in orders
    assert ["SELL", "GOOSE", 2] in orders, "an animal is not a shed product in this contract"
    assert held == {}


@pytest.mark.parametrize("broken", [
    {}, {"step": 700}, {"step": 700, "private": None},
    {"step": 700, "private": {"shed": {"WHEAT": None}}},
])
def test_a_broken_observation_still_returns_a_schema_valid_action(broken):
    state = TerminalExitState()
    action = decide(broken, parent_action([["SELL", "WHEAT", 3]]), state)
    assert set(action) == {"farmer", "hands", "market"}
    assert isinstance(action["market"], list)


def test_restarting_an_episode_clears_the_memory_of_unsold_goods():
    state = TerminalExitState()
    clamp_market_orders([["SELL", "MILK", 4]], {}, state)
    assert state.unsold == {"MILK": 4}
    state.restart_episode(0)
    assert state.unsold == {}
