import pytest

from tools.option_consumer_trajectory import _market_action_counts

pytestmark = pytest.mark.archive


def test_market_action_counts_sums_quantities_by_op_and_item():
    action = {
        "farmer": ["PASS"],
        "hands": [],
        "market": [
            ["SELL", "MELON", 3],
            ["SELL", "MELON", 2],
            ["HIRE"],
            ["BUY_SEED", "WHEAT", "4"],
        ],
    }

    assert _market_action_counts(action) == {
        "SELL:MELON": 5,
        "HIRE": 1,
        "BUY_SEED:WHEAT": 4,
    }
