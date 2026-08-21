from src.agent.safety_layer import sanitize


class _State:
    def shed(self):
        return {"WHEAT": 5, "MELON": 2}

    def unit_positions(self):
        return [(0, 0)]


def test_repeated_sell_is_cumulative_resource_feasible():
    action = {
        "farmer": ["PASS"],
        "hands": [],
        "market": [["SELL", "WHEAT", 4], ["SELL", "WHEAT", 4]],
    }
    assert sanitize(action, _State())["market"] == [
        ["SELL", "WHEAT", 4], ["SELL", "WHEAT", 1]
    ]


def test_sell_balances_are_independent_by_product():
    action = {
        "farmer": ["PASS"],
        "hands": [],
        "market": [
            ["SELL", "WHEAT", 5], ["SELL", "MELON", 3],
            ["SELL", "WHEAT", 1],
        ],
    }
    assert sanitize(action, _State())["market"] == [
        ["SELL", "WHEAT", 5], ["SELL", "MELON", 2]
    ]
