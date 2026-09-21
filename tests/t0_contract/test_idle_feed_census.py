"""Check the feed census classification before it spends engine time.

The census separates a shed that is short from a worker that is simply not carrying wheat, and the
difference decides whether a market order can help at all. Each case below is the engine's own rule
read from a synthetic game state, so a mis-wired branch shows up here rather than after 16 paired
games.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.idle_feed_census import census_arm, purchase_cost  # noqa: E402

CONFIGURATION = {"boardSize": 10, "shedCapacity": 100, "maxMarketOrdersPerTurn": 10}
EMPTY_ROWS = [[None] * 10 for _ in range(10)]


def _game(tiles=None, money=5000.0, shed=None, carried=None, hands=(), farmer=(4, 4),
          market_orders=()):
    observation = {
        "farms": [{"money": money, "tiles": tiles or EMPTY_ROWS, "farmer": list(farmer),
                   "hands": [list(position) for position in hands],
                   "unlocked_quadrants": ["NW"], "hires_today": 0}],
        "private": {"shed": shed or {}, "inventories": [{}] if carried is None else [carried]},
        "market": {"inventory": {"WHEAT": 10000, "FERTILIZER": 10000}},
    }
    return [[{"observation": observation, "action": None}],
            [{"observation": observation, "action": None}],
            [{"observation": observation, "action": None}]]


def _with_action(steps, action):
    steps[2][0] = dict(steps[2][0])
    steps[2][0]["action"] = action
    return steps


def census(steps):
    return census_arm(steps, 0, CONFIGURATION)


def test_a_shed_short_pickup_with_cash_room_and_a_free_slot_is_purchasable():
    steps = _with_action(_game(shed={"WHEAT": 0}, money=5000.0),
                         {"farmer": ["PICKUP", "WHEAT", 12], "hands": [], "market": []})
    counts = census(steps)
    assert counts["wheat_pickup_attempt_units"] == 12
    assert counts["wheat_pickup_short_units"] == 12
    assert counts["wheat_pickup_short_units_purchasable"] == 12


def test_a_shed_short_pickup_without_enough_cash_is_not_counted_as_purchasable():
    steps = _with_action(_game(shed={"WHEAT": 0}, money=40.0),
                         {"farmer": ["PICKUP", "WHEAT", 12], "hands": [], "market": []})
    counts = census(steps)
    assert counts["wheat_pickup_short_units"] == 12
    assert counts["wheat_pickup_short_units_purchasable"] == 0


def test_a_pickup_attempted_away_from_the_shed_is_a_routing_fact_not_a_shortfall():
    steps = _with_action(_game(shed={"WHEAT": 0}, farmer=(0, 0)),
                         {"farmer": ["PICKUP", "WHEAT", 12], "hands": [], "market": []})
    counts = census(steps)
    assert counts["wheat_pickup_off_shed_units"] == 12
    assert counts["wheat_pickup_short_units"] == 0


def test_a_feed_on_an_animal_with_empty_hands_is_blocked_by_carrying_not_by_buying():
    rows = [row[:] for row in EMPTY_ROWS]
    rows[4][4] = {"kind": "PASTURE", "animal": "SHEEP", "fed_today": False}
    steps = _with_action(_game(tiles=rows, shed={"WHEAT": 3}, carried={}),
                         {"farmer": ["FEED"], "hands": [], "market": []})
    counts = census(steps)
    assert counts["feed_blocked_no_carried_wheat"] == 1
    assert counts["feed_ok"] == 0


def test_a_feed_with_carried_wheat_on_an_unfed_animal_counts_as_work_done():
    rows = [row[:] for row in EMPTY_ROWS]
    rows[4][4] = {"kind": "PASTURE", "animal": "SHEEP", "fed_today": False}
    steps = _with_action(_game(tiles=rows, carried={"WHEAT": 2}),
                         {"farmer": ["FEED"], "hands": [], "market": []})
    counts = census(steps)
    assert counts["feed_ok"] == 1


def test_a_taped_hand_verb_after_the_daily_despawn_is_counted_as_absent():
    steps = _with_action(_game(hands=()),
                         {"farmer": ["PASS"], "hands": [["FEED"]], "market": []})
    counts = census(steps)
    assert counts["verb_on_absent_unit"] == 1
    assert counts["feed_no_animal"] == 0


def test_the_purchase_cost_follows_the_engine_quote_path():
    """Each bought unit lowers the shared inventory, so later units cost more than the first.

    Pricing a whole purchase at the first quote would understate the cash needed and over-report
    how much of the shed shortfall the farm could actually have bought.
    """
    from tools.idle_feed_census import ENGINE
    assert purchase_cost("WHEAT", 10000, 1) == max(ENGINE.PRICE_FLOOR,
                                                    ENGINE.market_price("WHEAT", 9999, None))
    four = purchase_cost("WHEAT", 10000, 4)
    assert four == sum(max(ENGINE.PRICE_FLOOR, ENGINE.market_price("WHEAT", 9999 - offset, None))
                       for offset in range(4))
    assert four > 4 * max(ENGINE.PRICE_FLOOR, ENGINE.market_price("WHEAT", 9999, None))


def _plant_tile(**overrides):
    tile = {"kind": "PLANT", "crop": "STRAWBERRY", "planted_day": 0, "watered_today": True,
            "consecutive_unwatered": 0, "yield_units": 2, "fertilized_until_day": -1}
    tile.update(overrides)
    rows = [row[:] for row in EMPTY_ROWS]
    rows[4][4] = tile
    return rows


def test_a_fertilize_on_a_plant_with_carried_fertilizer_counts_as_work_done():
    steps = _with_action(_game(tiles=_plant_tile(), carried={"FERTILIZER": 2}),
                         {"farmer": ["FERTILIZE"], "hands": [], "market": []})
    assert census(steps)["fertilize_ok"] == 1


def test_a_fertilize_blocked_while_the_shed_still_holds_fertilizer_is_a_routing_fact():
    steps = _with_action(_game(tiles=_plant_tile(), shed={"FERTILIZER": 7}, carried={}),
                         {"farmer": ["FERTILIZE"], "hands": [], "market": []})
    counts = census(steps)
    assert counts["fertilize_blocked_no_carried"] == 1
    assert counts["fertilize_blocked_while_shed_held"] == 1


def test_a_fertilize_already_covering_the_window_wastes_the_unit():
    rows = _plant_tile(fertilized_until_day=2)
    steps = _with_action(_game(tiles=rows, carried={"FERTILIZER": 1}),
                         {"farmer": ["FERTILIZE"], "hands": [], "market": []})
    counts = census(steps)
    assert counts["fertilize_already_active"] == 1
    assert counts["fertilize_ok"] == 0


def test_a_fertilize_on_a_tile_that_is_not_a_plant_is_not_a_supply_failure():
    steps = _with_action(_game(tiles=_plant_tile(), carried={"FERTILIZER": 1}, farmer=(0, 0)),
                         {"farmer": ["FERTILIZE"], "hands": [], "market": []})
    counts = census(steps)
    assert counts["fertilize_not_plant"] == 1
    assert counts["fertilize_blocked_no_carried"] == 0


def test_a_shed_short_fertilizer_pickup_is_counted_separately_from_wheat():
    steps = _with_action(_game(shed={"WHEAT": 4}, money=9000.0),
                         {"farmer": ["PICKUP", "FERTILIZER", 3], "hands": [], "market": []})
    counts = census(steps)
    assert counts["fert_pickup_short_units"] == 3
    assert counts["wheat_pickup_short_units"] == 0
    assert counts["fert_pickup_short_units_purchasable"] == 3
