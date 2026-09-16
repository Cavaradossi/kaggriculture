from pathlib import Path

import pytest

from tools import stage_p_sale_race as sale_race


ROOT = Path(__file__).resolve().parents[2]


def _require_v43_source():
    if not sale_race.SOURCE_V43.exists():
        pytest.skip("gitignored V43 source is unavailable")


def test_stage_p_source_hash_matches_registered_capture():
    _require_v43_source()
    assert sale_race.sha256(sale_race.SOURCE_V43) == sale_race.EXPECTED_V43_SHA256


def test_stage_p_wrapper_uses_clear_names_and_compiles():
    _require_v43_source()
    source = sale_race.SOURCE_V43.read_text(encoding="utf-8")
    candidate = sale_race.build_stage_p_source(source)
    assert "_SALE_RACE_PARENT" in candidate
    assert "_EXP283" not in sale_race.SALE_RACE_WRAPPER
    assert "\n_RACE_PARENT =" not in sale_race.SALE_RACE_WRAPPER
    compile(candidate, "stage_p_sale_race.py", "exec")


def test_stage_p_wrapper_rejects_wrong_or_duplicate_source():
    with pytest.raises(ValueError, match="missing required sale-race anchors"):
        sale_race.build_stage_p_source("def agent(observation, configuration=None):\n    return {}\n")

    source = (
        "class FarmView:\n    pass\n"
        "def _r36_reserve(observation, action):\n    return action\n"
        "def _r37_similarity(observation):\n    return 1.0\n"
        "_R37_HORIZONS = {}\n"
        "def agent(observation, configuration=None):\n    return {}\n"
    )
    first = sale_race.build_stage_p_source(source)
    with pytest.raises(ValueError, match="already contains"):
        sale_race.build_stage_p_source(first)


def test_town_consumption_model_counts_shop_and_center_ticks():
    namespace = {}
    exec(
        "def _r36_reserve(observation, action):\n    return action\n"
        "def _r37_similarity(observation):\n    return 1.0\n"
        "class FarmView:\n    def __init__(self, observation):\n        self.shed = observation['private']['shed']\n"
        "_R37_HORIZONS = {}\n"
        "def agent(observation, configuration=None):\n    return {'market': []}\n"
        + sale_race.SALE_RACE_WRAPPER,
        namespace,
    )
    town = namespace["_sale_race_town_consumption"]
    assert town(4, ["YARN_STORE"])["WOOL"] == 2
    assert town(24, ["PET_CAFE"])["CARROT"] == 3
    assert town(24, ["BAKERY"])["EGG"] == 2


def test_lost_race_requires_own_new_stock_and_no_own_sell():
    namespace = {}
    exec(
        "def _r36_reserve(observation, action):\n    return action\n"
        "def _r37_similarity(observation):\n    return 1.0\n"
        "class FarmView:\n    def __init__(self, observation):\n        self.shed = observation['private']['shed']\n"
        "_R37_HORIZONS = {}\n"
        "def agent(observation, configuration=None):\n    return {'market': []}\n"
        + sale_race.SALE_RACE_WRAPPER,
        namespace,
    )
    previous_view = type("View", (), {"shed": {"CARROT": 0}})()
    state = {
        "previous": {
            "step": 220,
            "market_inventory": {"CARROT": 100},
            "prices": {"CARROT": 35},
            "shops": [],
            "view": previous_view,
        },
        "previous_action": {"market": []},
    }
    observation = {
        "step": 221,
        "private": {"shed": {"CARROT": 1}},
        "market": {"inventory": {"CARROT": 101}, "prices": {"CARROT": 35}},
    }
    assert namespace["_sale_race_was_lost"](observation, state) is True

    state["previous_action"] = {"market": [["SELL", "CARROT", 1]]}
    assert namespace["_sale_race_was_lost"](observation, state) is False
