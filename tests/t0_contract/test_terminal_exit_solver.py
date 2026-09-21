"""Checks the terminal-exit solver against the installed engine, not against itself."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from tools.terminal_exit_solver import (
    ENGINE, FLOOR, PriceTable, exit_ceiling, summarise, town_consumption,
)

make_env = pytest.importorskip("kaggle_environments").make

WINDOW = [(step, {"WHEAT": 9000 + step}) for step in range(0, 6)]


def play_with_orders(market_orders, horizon):
    """Run a short real episode and return per-step inventory plus our seat's money."""
    def ours(observation):
        step = int(observation["step"])
        return {"farmer": ["PASS"], "hands": [], "market": market_orders.get(step, [])}

    def idle(observation):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    env = make_env("kaggriculture", configuration={"episodeSteps": horizon})
    env.run([ours, idle])
    steps = env.steps
    inventories = [steps[step][0].observation["market"]["inventory"] for step in range(len(steps))]
    money = [steps[step][0].observation["farms"][0]["money"] for step in range(len(steps))]
    shed = [steps[step][0].observation.get("private", {}).get("shed", {}) for step in range(len(steps))]
    return inventories, money, shed


def table_for(item, lowest, highest):
    return PriceTable(item, lowest, highest)


def test_price_table_quotes_exactly_like_the_engine():
    for item in ("WHEAT", "CARROT", "MELON", "WOOL"):
        table = table_for(item, ENGINE.MARKET_PARAMS[item]["I0"] - 50,
                          ENGINE.MARKET_PARAMS[item]["I0"] + 120)
        for offset in range(0, 170, 7):
            inventory = ENGINE.MARKET_PARAMS[item]["I0"] - 50 + offset
            assert table.quote(inventory) == max(FLOOR, ENGINE.market_price(item, inventory))


def test_selling_into_a_real_episode_matches_the_model():
    """The differential the preregistration demands before any state is priced.

    Wheat is bought into the shed, then sold in chunks over several real turns. The model
    is handed the inventory path the engine actually showed and must predict the cash the
    engine actually paid, including the buy leg quoted at post-buy inventory.
    """
    orders = {
        1: [["BUY_PRODUCT", "WHEAT", 12]],
        2: [["SELL", "WHEAT", 3]],
        3: [["SELL", "WHEAT", 5]],
        5: [["SELL", "WHEAT", 4]],
    }
    inventories, money, shed = play_with_orders(orders, max(orders) + 3)
    item = "WHEAT"
    start = int(inventories[0][item])
    table = table_for(item, start - 200, start + 200)
    predicted = 0
    for step in sorted(orders):
        operation, _, quantity = orders[step][0]
        inventory = int(inventories[step][item])
        if operation == "SELL":
            assert int(shed[step].get(item, 0)) >= quantity, "the turn must not abort"
            predicted += table.revenue(inventory, quantity)
        else:
            predicted -= table.purchase_cost(inventory, quantity)
    last = max(orders) + 1
    realized = money[last] - money[0]
    assert predicted == pytest.approx(realized, abs=1e-6), (predicted, realized)
    assert int(shed[last].get("WHEAT", 0)) == 0


def test_buy_then_sell_against_an_unchanged_market_nets_nothing():
    """The engine's own round-trip guarantee, checked through the same table."""
    item = "CARROT"
    start = ENGINE.MARKET_PARAMS[item]["I0"]
    table = table_for(item, start - 200, start + 200)
    bought = table.purchase_cost(start, 6)
    sold = table.revenue(start - 6, 6)
    assert bought == sold, (bought, sold)
    direct = [max(FLOOR, ENGINE.market_price(item, start - 1 - k)) for k in range(6)]
    assert bought == sum(direct), (bought, direct)


def test_sale_at_the_floor_adds_no_supply_like_the_engine():
    item = "MELON"
    deep = ENGINE.MARKET_PARAMS[item]["I0"] + 4000
    table = table_for(item, deep - 10, deep + 60)
    assert table.quote(deep) == FLOOR
    assert table.supply_added(deep, 30) == 0
    assert table.revenue(deep, 30) == 30 * FLOOR


def test_ceiling_beats_a_dump_and_never_invents_units():
    item = "WHEAT"
    series = [(step, ENGINE.MARKET_PARAMS[item]["I0"] + 400 - 60 * step) for step in range(6)]
    table = table_for(item, ENGINE.MARKET_PARAMS[item]["I0"] - 600,
                      ENGINE.MARKET_PARAMS[item]["I0"] + 900)
    quantity = 18
    ceiling, plan = exit_ceiling(table, quantity, series)
    dump = table.revenue(series[0][1], quantity)
    assert sum(plan) == quantity
    assert ceiling >= dump
    assert exit_ceiling(table, 0, series)[0] == 0


def test_town_consumption_follows_shop_multisets_and_single_product_shops():
    """A shop tick and the daily centre tick land together on step 24, not on step 4."""
    shop_only = town_consumption(4, ["BAKERY"])
    assert shop_only == {"EGG": 1, "WHEAT": 1}
    both_ticks = town_consumption(24, ["BAKERY"])
    assert both_ticks["WHEAT"] == 2 and both_ticks["EGG"] == 2
    assert both_ticks["TOMATO"] == 1
    doubled = town_consumption(4, ["YARN_STORE", "YARN_STORE"])
    assert doubled == {"WOOL": 4}
    assert town_consumption(2, ["BAKERY"]) == {}


@pytest.mark.parametrize("payload", [
    [{"terminal_exit_headroom": 900}] * 120,
    [{"terminal_exit_headroom": 12}] * 120,
    [{"terminal_exit_headroom": value} for value in [500] * 40 + [0] * 80],
])
def test_stage_zero_summary_serialises_and_decides(payload):
    summary = summarise(payload, funding_mean=300, funding_share_threshold=150,
                        funding_share_count=30)
    assert json.dumps(summary)
    assert summary["states"] == len(payload)
    expected = "S0_CEILING_FUNDS_BUILD" if (
        summary["mean_headroom"] >= 300 and summary["threshold_count_at_least"] >= 30
    ) else "S0_CEILING_BELOW_FLOOR"
    assert summary["verdict"] == expected


def test_summarise_reports_the_dispersion_the_next_gate_needs():
    spread = [{"terminal_exit_headroom": value} for value in
              [40, 4000, 900, 120, 2500, 60, 800, 30, 5000, 300]]
    summary = summarise(spread, funding_mean=300, funding_share_threshold=150,
                        funding_share_count=3)
    assert summary["standard_deviation_headroom"] > 1000
    assert summary["median_headroom"] < summary["mean_headroom"]
    assert summary["min_headroom"] == 30 and summary["max_headroom"] == 5000
