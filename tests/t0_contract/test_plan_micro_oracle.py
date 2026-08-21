from tools.plan_micro_oracle import PASS_ACTION, compare_market_turn


def test_micro_oracle_matches_pass_turn_fields():
    result = compare_market_turn([PASS_ACTION, PASS_ACTION], seed=0, sheds=[{}, {}])
    assert result["mismatches"] == []
    assert result["fields"] == [
        "cash",
        "shed",
        "market_inventory",
        "market_prices",
        "reward",
        "status",
    ]
    assert result["provenance"]["claim_limit"].startswith("mechanism alignment")


def test_micro_oracle_matches_buy_hire_prefix_fields():
    actions = [
        {
            "farmer": ["PASS"],
            "hands": [],
            "market": [["BUY_PRODUCT", "WHEAT", 2], ["HIRE"]],
        },
        PASS_ACTION,
    ]
    result = compare_market_turn(actions, seed=0, sheds=[{}, {}])
    assert result["mismatches"] == []
    assert result["official"]["cash"] == result["simulated"]["cash"]
    assert result["official"]["shed"] == result["simulated"]["shed"]
    assert result["official"]["market_prices"] == result["simulated"]["market_prices"]


def test_micro_oracle_matches_two_player_sell_and_town_tick():
    actions = [
        {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 2]]},
        {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 1]]},
    ]
    result = compare_market_turn(actions, seed=0, sheds=[{"WHEAT": 2}, {"WHEAT": 1}])
    assert result["mismatches"] == []
    assert result["official"]["market_inventory"] == result["simulated"]["market_inventory"]
    assert result["official"]["reward"] == [0.0, 0.0]
