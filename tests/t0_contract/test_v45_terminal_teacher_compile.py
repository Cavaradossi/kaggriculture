from tools.v45_terminal_teacher_compile import extra_production_sells, transform_action


def test_no_late_buys_keeps_sells_and_removes_purchases_after_terminal_start():
    action = {
        "farmer": ["PASS"],
        "hands": [],
        "market": [
            ["SELL", "WHEAT", 10],
            ["BUY_SEED", "WHEAT", 3],
            ["BUY_PRODUCT", "FERTILIZER", 2],
            ["HIRE"],
        ],
    }
    changed, did_change = transform_action(action, 27 * 24, "no_late_buys")
    assert did_change
    assert changed["market"] == [["SELL", "WHEAT", 10]]


def test_variants_are_inert_before_terminal_start_and_sell_only_is_stricter():
    action = {
        "market": [["SELL", "WHEAT", 1], ["BUY_PRODUCT", "WHEAT", 1]],
    }
    early, did_change = transform_action(action, 27 * 24 - 1, "no_late_buys")
    assert not did_change
    assert early["market"] == action["market"]

    late, did_change = transform_action(action, 27 * 24, "sell_only_late_market")
    assert did_change
    assert late["market"] == [["SELL", "WHEAT", 1]]


def test_production_extra_sell_respects_reserves_and_order_slots():
    action = {"market": [["SELL", "TOMATO", 2]]}
    observation = {
        "private": {"shed": {"TOMATO": 6, "WHEAT": 30, "CARROT": 5}},
        "market": {"prices": {"TOMATO": 2, "WHEAT": 9, "CARROT": 4}},
    }
    orders = extra_production_sells(action, observation, max_orders=2)
    assert ["SELL", "WHEAT", 6] in orders
    assert ["SELL", "CARROT", 5] in orders
