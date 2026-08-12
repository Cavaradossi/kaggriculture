from tools.phase_profile import commands, pearson, phase_for_day, tile_profile


def test_phase_boundaries_are_explicit_and_total_for_the_season():
    assert phase_for_day(0) == "opening"
    assert phase_for_day(5) == "expansion"
    assert phase_for_day(12) == "production"
    assert phase_for_day(27) == "liquidation"
    assert phase_for_day(30) is None


def test_commands_preserve_unit_and_market_operations():
    action = {"farmer": ["WATER"], "hands": [["PASS"], ["PLANT", "WHEAT"]],
              "market": [["SELL", "WHEAT", 3]]}
    assert commands(action) == [["WATER"], ["PASS"], ["PLANT", "WHEAT"],
                                ["SELL", "WHEAT", 3]]


def test_tile_profile_splits_crops_animals_and_weeds():
    farm = {"tiles": [[{"kind": "PLANT", "crop": "WHEAT"},
                        {"kind": "ANIMAL", "animal": "COW"},
                        {"kind": "WEED"}]]}
    crops, animals, weeds = tile_profile(farm)
    assert crops == {"WHEAT": 1}
    assert animals == {"COW": 1}
    assert weeds == 1


def test_pearson_reports_direction_but_not_for_constant_series():
    assert pearson([1, 2, 3], [10, 20, 30]) == 1.0
    assert pearson([1, 1, 1], [10, 20, 30]) is None
