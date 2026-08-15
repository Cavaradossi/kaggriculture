from tools.top_tier_diagnostics import (
    _future_sells, _land_delta, _mature_reachable, _sequence_labels, _sell_volumes,
)


def test_sell_volumes_read_only_sell_commands_for_requested_products():
    action = {
        "farmer": ["HARVEST"],
        "hands": [["SELL", "MELON", 99]],
        "market": [["SELL", "MELON", 3], ["SELL", "WHEAT", 2], ["BUY_SEED", "MELON", 1]],
    }
    assert _sell_volumes(action, ("MELON", "WHEAT")) == {"MELON": 3, "WHEAT": 2}


def test_future_sells_excludes_current_turn_and_respects_window():
    series = [
        {"MELON": 5},
        {"MELON": 3},
        {"WHEAT": 2},
        {"MELON": 1},
    ]
    assert _future_sells(series, 0, 2, ("MELON", "WHEAT")) == {"MELON": 3, "WHEAT": 2}


def test_land_delta_uses_window_endpoint():
    assert _land_delta([1, 1, 2, 2, 3], 1, 3) == 2


def test_mature_reachable_counts_units_by_transport_window():
    farm = {"tiles": [[None] * 10 for _ in range(10)]}
    farm["tiles"][4][4] = {
        "kind": "PLANT", "crop": "MELON", "yield_units": 6,
    }
    farm["tiles"][9][9] = {
        "kind": "PLANT", "crop": "STRAWBERRY", "yield_units": 4,
    }
    reachable = _mature_reachable(farm, (3, 12))
    assert reachable["3"]["MELON"] == 6
    assert reachable["3"]["STRAWBERRY"] == 0
    assert reachable["12"]["STRAWBERRY"] == 4


def test_sequence_labels_include_both_sides_mature_reachability():
    replay = {
        "steps": [[
            {
                "observation": {
                    "day": 0,
                    "hour": 0,
                    "farms": [
                        {"money": 3000, "unlocked_quadrants": ["NW"], "tiles": [[None] * 10 for _ in range(10)]},
                        {"money": 3000, "unlocked_quadrants": ["NW"], "tiles": [[None] * 10 for _ in range(10)]},
                    ],
                    "market": {"prices": {}, "inventory": {}},
                },
                "action": {"market": []},
            },
            {"action": {"market": []}},
        ]]
    }
    replay["steps"][0][0]["observation"]["farms"][0]["tiles"][4][4] = {
        "kind": "PLANT", "crop": "MELON", "yield_units": 6,
    }
    replay["steps"][0][0]["observation"]["farms"][1]["tiles"][4][4] = {
        "kind": "PLANT", "crop": "WHEAT", "yield_units": 3,
    }

    labels = _sequence_labels(replay, {"seat": 0}, ("MELON", "WHEAT"), max_day=0)
    reachable = labels[0]["mature_reachable_units"]

    assert reachable["self"]["6"]["MELON"] == 6
    assert reachable["opponent"]["6"]["WHEAT"] == 3
