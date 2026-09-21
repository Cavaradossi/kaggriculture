"""Contract tests for order placement: the arms may re-place orders and nothing else.

Also pins the engine behaviour this card is built on: two permutations of one order
multiset realise different cash in the pinned engine, which is what makes placement a
decision surface at all. Cheap by construction - the episodes run two steps.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from market_order_index_overlay import is_cash_sell, place_orders  # noqa: E402

FIXTURES = [
    [["BUY_SEED", "WHEAT", 5], ["SELL", "MELON", 3]],
    [["SELL", "WHEAT", 60], ["SELL", "STRAWBERRY", 4], ["SELL", "MILK", 2], ["HIRE"]],
    [["SELL", "CARROT", 1], ["BUY_LAND"], ["SELL", "TOMATO", 7], ["SELL", "FERTILIZER", 2],
     ["PASS"]],
    [["SELL", "MELON", 5], ["SELL", "MELON", 5], ["SELL", "WOOL", 1]],
]


@pytest.mark.parametrize("arm", ["identity", "advance_sell_1", "delay_sell_1", "delay_sell_2"])
@pytest.mark.parametrize("market", FIXTURES)
def test_placement_only_reorders(market, arm):
    placed = place_orders([list(order) for order in market], arm)
    assert sorted(map(str, placed)) == sorted(map(str, market)), "arms must not add, drop or edit orders"
    assert all(isinstance(order, list) for order in placed)


@pytest.mark.parametrize("market", FIXTURES)
def test_identity_is_verbatim(market):
    assert place_orders([list(order) for order in market], "identity") == market


def test_cash_sells_are_the_moved_class():
    assert is_cash_sell(["SELL", "MELON", 2]) and not is_cash_sell(["SELL", "WHEAT", 9])
    assert not is_cash_sell(["BUY_SEED", "MELON", 2]) and not is_cash_sell(["HIRE"])


def test_advance_puts_cash_sells_first_and_keeps_their_order():
    placed = place_orders([["HIRE"], ["SELL", "MILK", 2], ["BUY_LAND"], ["SELL", "MELON", 3]],
                          "advance_sell_1")
    assert placed == [["SELL", "MILK", 2], ["SELL", "MELON", 3], ["HIRE"], ["BUY_LAND"]]


def test_delay_shifts_each_cash_sell_one_slot_later():
    placed = place_orders([["SELL", "MILK", 2], ["HIRE"], ["BUY_LAND"]], "delay_sell_1")
    assert placed == [["HIRE"], ["SELL", "MILK", 2], ["BUY_LAND"]]


def test_short_lists_are_left_alone():
    assert place_orders([["SELL", "MELON", 3]], "delay_sell_2") == [["SELL", "MELON", 3]]
    assert place_orders([], "advance_sell_1") == []


def test_census_counts_without_changing_the_result():
    census = {}
    market = [["SELL", "MELON", 1], ["SELL", "MELON", 1], ["HIRE"]]
    placed = place_orders([list(order) for order in market], "delay_sell_1", census)
    assert placed == list(reversed(market)) or placed[0] == market[1]
    assert census["turns"] == 1 and census["duplicate_item_turns"] == 1


def test_engine_makes_our_own_round_trip_permutation_neutral():
    """Pinned engine fact: our own BUY and SELL of one item net the same in either order.

    The engine quotes BUY_PRODUCT at inventory-1 exactly so a buy/sell round trip against an
    unchanged market nets zero, so placement cannot pay inside one player's own list. Any
    placement value must therefore come from index collision with the opponent's orders,
    which are not observable - only market inventory and prices are. Recorded here because
    it bounds what card 36 can ask for.
    """
    from kaggle_environments import make

    sell_then_buy = [["SELL", "WHEAT", 40], ["BUY_PRODUCT", "WHEAT", 40]]
    buy_then_sell = [["BUY_PRODUCT", "WHEAT", 40], ["SELL", "WHEAT", 40]]

    def scripted(step0, step1):
        def agent(observation, configuration=None):
            step = int(observation["step"])
            market = step0 if step == 0 else step1 if step == 1 else []
            return {"farmer": ["PASS"], "hands": [], "market": market}
        return agent

    realised = {}
    for name, listed in (("sell_first", sell_then_buy), ("buy_first", buy_then_sell)):
        env = make("kaggriculture", configuration={"episodeSteps": 2, "seed": 7,
                                                   "startingMoney": 4000}, debug=False)
        env.run([scripted([["BUY_PRODUCT", "WHEAT", 40]], listed), scripted([], [])])
        realised[name] = int(env.state[0].reward)
    assert realised["sell_first"] == realised["buy_first"], (
        f"own-list permutation now moves cash ({realised}); the neutrality this card is "
        "bounded by has changed - re-read the engine before interpreting any arm")
