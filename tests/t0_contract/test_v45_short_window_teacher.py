from tools.v45_short_window_teacher import transform_market


OBS = {
    "private": {"shed": {"WHEAT": 30, "MILK": 8}},
    "market": {"prices": {"WHEAT": 40, "MILK": 120}},
}


def test_source_is_exact_noop():
    market = [["SELL", "MILK", 2], ["BUY_SEED", "WHEAT", 1]]
    assert transform_market(market, 552, "source", OBS, {}, {}) == market


def test_high_value_first_only_reorders_existing_sells():
    market = [["SELL", "WHEAT", 2], ["BUY_SEED", "WHEAT", 1], ["SELL", "MILK", 1]]
    assert transform_market(market, 552, "high_value_first", OBS, {}, {}) == [
        ["SELL", "MILK", 1], ["SELL", "WHEAT", 2], ["BUY_SEED", "WHEAT", 1]
    ]


def test_feed_reserve_caps_wheat_sell_fail_open_for_other_items():
    market = [["SELL", "WHEAT", 10], ["SELL", "MILK", 3]]
    assert transform_market(market, 552, "feed_reserve_first", OBS, {}, {}) == [
        ["SELL", "WHEAT", 6], ["SELL", "MILK", 3]
    ]


def test_delay_moves_sell_to_next_day_without_touching_buy():
    delayed = {}
    market = [["SELL", "MILK", 3], ["BUY_SEED", "WHEAT", 1]]
    assert transform_market(market, 552, "sell_delay_24h", OBS, {}, delayed) == [
        ["BUY_SEED", "WHEAT", 1]
    ]
    assert transform_market([], 576, "sell_delay_24h", OBS, {}, delayed) == [
        ["SELL", "MILK", 3]
    ]
