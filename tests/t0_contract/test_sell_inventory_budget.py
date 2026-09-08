"""Legacy safety must reserve inventory across the actual order prefix."""
from copy import deepcopy

import pytest

from src.agent.safety_layer import sanitize


class State:
    def __init__(self):
        self.inventory = {"WHEAT": 5, "MILK": 3}

    def shed(self):
        return self.inventory

    def unit_positions(self):
        return [(0, 0)]


@pytest.mark.parametrize("orders, expected", [
    ([["SELL", "WHEAT", 5], ["SELL", "WHEAT", 5]], [["SELL", "WHEAT", 5]]),
    ([["SELL", "WHEAT", 3], ["SELL", "WHEAT", 4]],
     [["SELL", "WHEAT", 3], ["SELL", "WHEAT", 2]]),
    ([["SELL", "WHEAT", 5], ["SELL", "MILK", 4]],
     [["SELL", "WHEAT", 5], ["SELL", "MILK", 3]]),
    ([["SELL", "WHEAT", -1], ["SELL", "WHEAT", float("inf")], ["SELL", "WHEAT", 5]],
     [["SELL", "WHEAT", 5]]),
    ([["HIRE"]] * 10 + [["SELL", "WHEAT", 5]], [["HIRE"]] * 10),
])
def test_cumulative_sell_budget(orders, expected):
    state = State()
    action = {"farmer": ["PASS"], "hands": [], "market": orders}
    before = deepcopy(action)
    result = sanitize(action, state)
    assert result["market"] == expected
    assert sanitize(result, state) == result
    assert state.inventory == {"WHEAT": 5, "MILK": 3}
    assert action == before
