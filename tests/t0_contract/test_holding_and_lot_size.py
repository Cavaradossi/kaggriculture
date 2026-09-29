"""Tests for the holding-and-lot-size read (CARD-ACTION-DIVERGENCE-IN-THIN-LOSSES-20260929).

Why this exists: among 67 decisive third-party games the eventual winner posts about a third FEWER sell
orders than the loser in the two windows where the money separates (season days 15-21 and 25-30), while
farm work, movement and hiring are identical to within 2%. Two readings are possible and they demand
opposite programmes: the winner sells the same goods in fewer, bigger lots, or the winner holds stock and
releases it later. Both are visible in a replay - each seat's own private view carries its shed and what
its workers carry, and every sell order carries its unit count - so this measures which one it is.

Shape read off the files, not guessed: `observation.private.shed` is an `item -> count` dict, and
`observation.private.inventories` is one `item -> count` dict per worker unit.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import holding_and_lot_size as hold


def _record(shed, carried, orders, day=0, hour=0):
    """carried is a list of per-worker dicts, matching `private.inventories`."""
    return {"action": {"farmer": ["PASS"], "market": [list(order) for order in orders], "hands": []},
            "observation": {"day": day, "hour": hour, "remaining": 0,
                            "private": {"shed": dict(shed), "inventories": [dict(c) for c in carried],
                                        "seeds": {"WHEAT": 3}}}}


def test_units_held_are_shed_plus_what_the_workers_carry_and_exclude_seeds():
    record = _record({"MILK": 40, "WHEAT": 10}, [{"EGG": 3}, {}], [])
    assert hold.units_held(record) == 53


def test_an_empty_view_holds_nothing():
    assert hold.units_held(_record({}, [{}], [])) == 0


def test_sell_orders_are_measured_in_units_per_order_and_ignore_other_ops():
    record = _record({}, [], [["SELL", "MILK", 30], ["SELL", "WHEAT", 5], ["HIRE"],
                              ["BUY_SEED", "WHEAT", 2], ["BUY_PRODUCT", "WHEAT"]])
    assert hold.sell_order_sizes(record) == [30, 5]


def test_a_window_pools_holdings_lots_and_order_counts_per_game():
    """Two games, two sampled boundaries each: holdings 10/20 and 12/18, lots of 10/40 and 8/30."""
    def game(holdings, lots):
        return {"boundaries": [{"units_held": holdings[0], "sell_order_sizes": lots[0]},
                               {"units_held": holdings[1], "sell_order_sizes": lots[1]}]}

    games = [game((10, 20), ([10], [40])), game((12, 18), ([8], [30]))]
    out = hold.summarise(games)
    assert out["games"] == 2
    assert out["mean_units_held"] == 15.0
    assert out["median_lot_units"] == 20.0
    assert out["sell_orders_per_game"] == 2.0
    assert out["units_posted_per_game"] == 44.0


def test_a_game_with_no_sell_orders_reports_zero_lots_instead_of_crashing():
    out = hold.summarise([{"boundaries": [{"units_held": 5, "sell_order_sizes": [], "sold_items": {}}]}])
    assert out["games"] == 1 and out["median_lot_units"] is None
    assert out["sell_orders_per_game"] == 0.0


def test_the_commodity_behind_each_lot_is_kept_because_activity_alone_cannot_price_a_window():
    """Two games post the same 40 units; one sells strawberries, the other wheat. Only the mix differs."""
    def game(items):
        return {"boundaries": [{"units_held": 5, "sell_order_sizes": [sum(items.values())],
                                "sold_items": dict(items)}]}

    out = hold.summarise([game({"STRAWBERRY": 20, "WHEAT": 20}), game({"STRAWBERRY": 30, "MILK": 10})])
    assert out["units_posted_per_item_per_game"] == {"STRAWBERRY": 25.0, "WHEAT": 10.0, "MILK": 5.0}


def test_sold_items_are_read_from_the_order_itself():
    record = _record({}, [], [["SELL", "MILK", 30], ["SELL", "WHEAT", 5], ["HIRE"], ["SELL", "EGG"]])
    assert hold.sold_items(record) == {"MILK": 30, "WHEAT": 5}
