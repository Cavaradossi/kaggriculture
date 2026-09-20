"""Deterministic unit checks for the market-order compositor (CARD-MARKET-ORDER-POLICY-LAYER).

These test the pure overlay only; no engine, no I/O. The identity clause (empty table
reproduces the shipped emission and never mutates the caller's list) is the gate that lets an
empty-table candidate stand in for byte-identical parity against the shipped control.
"""

import copy

from tools.market_order_overlay import (
    compose_market_orders, context_key, day_quartile, price_bucket, inventory_bucket,
    block_of, EMPTY_TABLE,
)


def _ctx(step, prices, inventory, projected):
    return step, prices, inventory, projected


def test_empty_table_is_identity_and_does_not_mutate():
    orders = [["SELL", "WHEAT", 5], ["BUY_SEED", "WHEAT", 2], ["SELL", "WOOL", 3]]
    snapshot = copy.deepcopy(orders)
    prices = {"WHEAT": 25, "WOOL": 200}
    inventory = {"WHEAT": 9000, "WOOL": 8000}
    projected = {"WHEAT": 5, "WOOL": 3}
    out = compose_market_orders(orders, 100, prices, inventory, projected, EMPTY_TABLE)
    assert out == snapshot, out
    assert orders == snapshot, "input list was mutated"


def test_non_sell_orders_keep_their_positions_under_resequencing():
    # BUY at index 1 must stay at index 1 even though value_desc would float WHEAT's slot.
    orders = [["SELL", "WOOL", 1], ["BUY_SEED", "WHEAT", 2], ["SELL", "WHEAT", 4]]
    prices = {"WHEAT": 40, "WOOL": 100}      # WHEAT value 160 > WOOL value 100
    inventory = {"WHEAT": 9000, "WOOL": 9000}
    projected = {"WHEAT": 4, "WOOL": 1}
    table = {"sequence_rule": "value_desc", "quantity_arms": {}}
    out = compose_market_orders(orders, 100, prices, inventory, projected, table)
    assert out[1] == ["BUY_SEED", "WHEAT", 2]        # untouched, same slot
    assert [o for o in out if o[0] == "SELL"] == [["SELL", "WHEAT", 4], ["SELL", "WOOL", 1]]


def test_hold_drops_sell_and_frees_a_slot_without_touching_buys():
    orders = [["SELL", "MILK", 2], ["HIRE"], ["SELL", "EGG", 1]]
    ctx_key_milk = context_key("MILK", 100, {"MILK": 160}, {"MILK": 9000})
    table = {"sequence_rule": "shipped", "quantity_arms": {ctx_key_milk: "hold"}}
    out = compose_market_orders(orders, 100, {"MILK": 160, "EGG": 50},
                                {"MILK": 9000, "EGG": 9000}, {"MILK": 2, "EGG": 1}, table)
    assert out == [["HIRE"], ["SELL", "EGG", 1]]


def test_shed_capped_reduces_to_available_stock_and_zero_becomes_dropped():
    orders = [["SELL", "TOMATO", 10], ["SELL", "EGG", 4]]
    prices = {"TOMATO": 60, "EGG": 50}
    inventory = {"TOMATO": 9000, "EGG": 9000}
    arms = {context_key("TOMATO", 50, prices, inventory): "shed_capped",
            context_key("EGG", 50, prices, inventory): "shed_capped"}
    table = {"sequence_rule": "shipped", "quantity_arms": arms}
    # tomato has only 3 in stock -> capped to 3; egg has none -> dropped entirely
    out = compose_market_orders(orders, 50, prices, inventory, {"TOMATO": 3, "EGG": 0}, table)
    assert out == [["SELL", "TOMATO", 3]], out


def test_in_stock_first_promotes_sellable_items_over_zero_stock():
    orders = [["SELL", "MELON", 2], ["SELL", "CARROT", 2]]
    prices = {"MELON": 250, "CARROT": 35}
    inventory = {"MELON": 9000, "CARROT": 9000}
    projected = {"MELON": 0, "CARROT": 2}      # melon would abort the turn if it leads
    table = {"sequence_rule": "in_stock_first", "quantity_arms": {}}
    out = compose_market_orders(orders, 400, prices, inventory, projected, table)
    assert out[0] == ["SELL", "CARROT", 2], out


def test_malformed_order_is_left_untouched_and_never_raises():
    orders = [["SELL"], ["garbage", 99], ["SELL", "WHEAT", 2]]
    out = compose_market_orders(orders, 100, {}, {}, {}, {"sequence_rule": "value_desc",
                                                           "quantity_arms": {}})
    assert out[0] == ["SELL"] and out[1] == ["garbage", 99]


def test_context_and_bucket_helpers():
    assert day_quartile(0) == "d0" and day_quartile(8 * 24) == "d1"
    assert day_quartile(16 * 24) == "d2" and day_quartile(29 * 24) == "d3"
    assert price_bucket("WHEAT", {"WHEAT": 25 * 0.5}) == "low"
    assert price_bucket("WHEAT", {"WHEAT": 25 * 2.0}) == "high"
    assert price_bucket("WHEAT", {"WHEAT": 25}) == "mid"
    assert inventory_bucket("WHEAT", {"WHEAT": 100}) == "thirsty"
    assert inventory_bucket("WHEAT", {"WHEAT": 9999}) == "saturated"
    assert inventory_bucket("WHEAT", {"WHEAT": 7000}) == "normal"
    assert block_of("WHEAT", 0) == "WHEAT|d0"
    assert context_key("WOOL", 100, {"WOOL": 200}, {"WOOL": 7000}) == "WOOL|d0|mid|normal"


def test_census_counts_quantity_reductions_and_zero_stock_emissions():
    orders = [["SELL", "MILK", 6]]
    prices = {"MILK": 160}
    inventory = {"MILK": 9000}
    arm_key = context_key("MILK", 100, prices, inventory)
    table = {"sequence_rule": "shipped", "quantity_arms": {arm_key: "half"}}
    census = {}
    compose_market_orders(orders, 100, prices, inventory, {"MILK": 6}, table, census=census)
    assert census.get("quantity_reduced") == 1
    census2 = {}
    compose_market_orders([["SELL", "EGG", 2]], 100, {"EGG": 50}, {"EGG": 9000},
                          {"EGG": 0}, EMPTY_TABLE, census=census2)
    assert census2.get("zero_stock_sell_emitted") == 1
