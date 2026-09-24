"""Contract tests for the town drain and price path census.

The census reads recorded episodes, and the one thing that can silently corrupt every number it
reports is how a recorded action row is paired with a recorded observation row. These tests build a
two-farmer episode by hand, let the town drink on a known tick, sell on the next one, and require
the instrument to attribute both events to the right transition.
"""
import json

import pytest

from tools.sell_price_calibration import load_engine_module
from tools.town_drain_price_census import (
    CENTRE_INTERVAL,
    SHOP_INTERVAL,
    census_episode,
    forecast_inventory,
    median_of,
    order_free,
    shop_rate_per_tick,
    split_of,
    ticks_in,
)

ENGINE, _ = load_engine_module()
SINGLE_SHOP = next(name for name, goods in ENGINE.SHOPS.items() if len(goods) == 1)
MULTI_SHOP = next(name for name, goods in ENGINE.SHOPS.items() if len(goods) > 1)
SINGLE_ITEM = ENGINE.SHOPS[SINGLE_SHOP][0]
# BAKERY is a two-product shop carrying WHEAT, and WHEAT is also a town-centre product, so one
# day-boundary tick drinks two units and an ordinary shop tick drinks one.
SHOP = next(name for name, goods in ENGINE.SHOPS.items()
            if len(goods) == 2 and "WHEAT" in goods)
DRINK_ITEM = "WHEAT"
SHOP_STEP = 1
CENTRE_STEP = 1 if DRINK_ITEM in ENGINE.TOWN_CENTER_PRODUCTS else 0
ROWS = 25


def test_ticks_in_counts_town_withdrawal_steps():
    assert ticks_in(0, 1, SHOP_INTERVAL) == 1
    assert ticks_in(1, 1, SHOP_INTERVAL) == 0
    assert ticks_in(0, 24, SHOP_INTERVAL) == 6
    assert ticks_in(4, 24, SHOP_INTERVAL) == 6
    assert ticks_in(0, 24, CENTRE_INTERVAL) == 1
    assert ticks_in(1, 24, CENTRE_INTERVAL) == 1
    assert ticks_in(1, 23, CENTRE_INTERVAL) == 0


def test_shop_rate_follows_the_engines_own_multiplier():
    assert shop_rate_per_tick([SINGLE_SHOP]) == {SINGLE_ITEM: 2}
    assert shop_rate_per_tick([MULTI_SHOP]) == {item: 1 for item in ENGINE.SHOPS[MULTI_SHOP]}
    assert shop_rate_per_tick([SINGLE_SHOP, SINGLE_SHOP]) == {SINGLE_ITEM: 4}


def test_forecast_inventory_subtracts_shops_and_centre():
    view = {"step": 0, "shops": [SHOP], "inventory": {DRINK_ITEM: 9900}}
    assert forecast_inventory(view, DRINK_ITEM, 24) == 9900 - SHOP_STEP * 6 - CENTRE_STEP
    assert forecast_inventory(view, DRINK_ITEM, 1) == 9900 - SHOP_STEP - CENTRE_STEP
    assert forecast_inventory({"step": 4, "shops": [SHOP],
                               "inventory": {DRINK_ITEM: 9900}}, DRINK_ITEM, 24) == \
        9900 - SHOP_STEP * 6 - CENTRE_STEP


def test_order_free_ignores_empty_land_and_zero_quantity_orders():
    assert order_free([[], []])
    assert order_free([[["PASS"]], [["SELL", DRINK_ITEM, 0]]])
    assert order_free([[["BUY_LAND", "N"]], [None]])
    assert not order_free([[["SELL", DRINK_ITEM, 3]], []])
    assert not order_free([[], [["BUY_SEED", DRINK_ITEM, 1]]])


def test_median_of_handles_signed_histogram_keys():
    assert median_of({"0": 3, "-2": 1}) == 0
    assert median_of({"-1": 5, "4": 1}) == -1
    assert median_of({}) is None


def test_split_is_stable_and_disjoint():
    buckets = [split_of(episode_id) for episode_id in range(400)]
    assert buckets == [split_of(episode_id) for episode_id in range(400)]
    assert set(buckets) == {"train", "validation", "holdout"}


def market_rows(shops, sell_row=None, sell_quantity=5):
    """Inventories per observation, with the tick at processed step p landing in observation p+1."""
    rows, inventory = [], {DRINK_ITEM: 9900}
    for step in range(ROWS):
        if step:
            processed = step - 1
            withdrawn = 0
            if processed % SHOP_INTERVAL == 0:
                withdrawn += shop_rate_per_tick(shops).get(DRINK_ITEM, 0)
            if processed % CENTRE_INTERVAL == 0:
                withdrawn += CENTRE_STEP
            inventory = {**inventory, DRINK_ITEM: inventory[DRINK_ITEM] - withdrawn}
            if step == sell_row:
                inventory = {**inventory,
                             DRINK_ITEM: inventory[DRINK_ITEM] + sell_quantity}
        orders = ([["SELL", DRINK_ITEM, sell_quantity]], []) if step == sell_row else ([], [])
        rows.append((inventory, shops, orders))
    return rows


def build_episode(rows, episode_id=990001):
    steps = []
    for step, (inventory, shops, orders) in enumerate(rows):
        prices = {item: ENGINE.market_price(item, level) for item, level in inventory.items()}
        observation = {"step": step, "day": step // 24, "hour": step % 24,
                       "market": {"inventory": dict(inventory), "prices": prices},
                       "town": {"unlocked_shops": list(shops)},
                       "farms": [{}, {}], "private": {}}
        steps.append([{"action": {"farmer": ["PASS"], "hands": [], "market": orders[seat]},
                       "observation": json.loads(json.dumps(observation)), "reward": 0,
                       "status": "ACTIVE"} for seat in (0, 1)])
    return {"info": {"EpisodeId": episode_id, "TeamNames": ["Alpha", "Beta"]},
            "module_version": "1.32.7", "steps": steps, "rewards": [0, 0],
            "statuses": ["DONE", "DONE"]}


@pytest.fixture
def written(tmp_path):
    def write(rows, name="episode-990001-replay.json"):
        path = tmp_path / name
        path.write_text(json.dumps(build_episode(rows)), encoding="utf-8")
        return str(path)
    return write


def test_quoted_price_is_the_engine_curve_at_the_visible_inventory(written):
    record = census_episode(written(market_rows([SHOP])), "synthetic")
    assert record["residue_same_step"][DRINK_ITEM] == {"0": ROWS}
    assert record["step_index_mismatches"] == 0
    assert record["seat_view_mismatches"] == 0


def test_town_tick_lands_in_the_transition_it_moves(written):
    record = census_episode(written(market_rows([SHOP])), "synthetic")
    ticks = record["drain_order_free"][DRINK_ITEM]
    assert ticks["shop_and_centre"]["units_consumed"] == {str(SHOP_STEP + CENTRE_STEP): 1}
    assert ticks["shop_only"]["units_consumed"] == {str(SHOP_STEP): 5}
    assert ticks["none"]["units_consumed"] == {"0": ROWS - 1 - 6}
    assert record["order_free_steps"] == ROWS
    assert record["market_active_steps"] == 0


def test_a_sale_never_reads_as_town_consumption(written):
    record = census_episode(written(market_rows([SHOP], sell_row=2)), "synthetic")
    ticks = record["drain_order_free"][DRINK_ITEM]
    assert record["order_free_supply_rises"] == 0
    assert record["order_free_steps"] == ROWS - 1
    assert record["market_active_steps"] == 1
    assert ticks["none"]["units_consumed"] == {"0": ROWS - 2 - 6}
    for table in ticks.values():
        assert all(int(units) >= 0 for units in table["units_consumed"])
