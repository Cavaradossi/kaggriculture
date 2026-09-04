import math

import pytest

from src.agent.contracts import empty_action
from src.agent.policy import agent, reset_sessions
from src.agent.state_parser import GameState


def _obs(overage=60.0, include=True):
    obs = {
        "player": 0,
        "day": 0,
        "hour": 0,
        "step": 0,
        "farms": [{"money": 3000, "tiles": [], "farmer": [4, 4],
                   "hands": [], "unlocked_quadrants": ["NW"]}],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
        "market": {"prices": {}, "inventory": {}},
        "town": {"unlocked_shops": []},
    }
    if include:
        obs["remainingOverageTime"] = overage
    return obs


def test_act014_positive_remaining_overage_is_preserved():
    assert GameState(_obs(12.5)).remaining_overage == 12.5


@pytest.mark.parametrize("bad", [None, -1, float("nan"), float("inf"), "bad"])
def test_act014_bad_remaining_overage_maps_to_safe_default(bad):
    value = GameState(_obs(bad)).remaining_overage
    assert value == 60.0
    assert math.isfinite(value)


def test_act014_missing_remaining_overage_maps_to_safe_default():
    assert GameState(_obs(include=False)).remaining_overage == 60.0


def test_act014_real_zero_remaining_overage_is_preserved():
    assert GameState(_obs(0.0)).remaining_overage == 0.0


@pytest.mark.parametrize("bad_obs", [None, object(), 7])
def test_act010_non_mapping_observation_is_safe_fallback(bad_obs):
    state = GameState(bad_obs)

    assert state.parse_valid is False
    assert state.farm == {}
    assert state.shed() == {}
    assert state.tile(0, 0) == "LOCKED"
    reset_sessions()
    assert agent(bad_obs, None) == empty_action()


def test_act010_missing_core_fields_fallback_but_unknown_fields_are_ignored():
    with_unknown = _obs()
    with_unknown["future_field"] = {"new": "shape"}
    assert GameState(with_unknown).parse_valid is True

    missing_private = _obs()
    del missing_private["private"]
    state = GameState(missing_private)

    assert state.parse_valid is False
    assert state.shed() == {}
    reset_sessions()
    assert agent(missing_private, None) == empty_action()


@pytest.mark.parametrize("player", [-1, 2, "bad", float("nan")])
def test_act011_invalid_player_never_indexes_farms(player):
    obs = _obs()
    obs["player"] = player
    obs["farms"] = [
        {"money": 111, "tiles": [[None]], "farmer": [0, 0], "hands": []},
        {"money": 222, "tiles": [[{"kind": "WEED"}]], "farmer": [0, 0], "hands": []},
    ]

    state = GameState(obs)

    assert state.parse_valid is False
    assert state.farm == {}
    assert state.money() == 0.0
    assert state.tile(0, 0) == "LOCKED"
    reset_sessions()
    assert agent(obs, None) == empty_action()


def test_act011_non_list_farms_is_safe_fallback():
    obs = _obs()
    obs["farms"] = {"0": {"money": 999}}

    state = GameState(obs)

    assert state.parse_valid is False
    assert state.farm == {}
    reset_sessions()
    assert agent(obs, None) == empty_action()


@pytest.mark.parametrize(
    ("day", "hour", "step", "expected_day", "expected_hour"),
    [
        (99, 23, 25, 1, 1),
        ("bad", 0, 0, 0, 0),
        (0, "bad", 0, 0, 0),
        (0, 0, "bad", 0, 0),
    ],
)
def test_act012_bad_or_inconsistent_time_marks_state_invalid(
    day, hour, step, expected_day, expected_hour
):
    obs = _obs()
    obs.update({"day": day, "hour": hour, "step": step})

    state = GameState(obs)

    assert state.parse_valid is False
    assert (state.day, state.hour) == (expected_day, expected_hour)
    reset_sessions()
    assert agent(obs, None) == empty_action()


def test_missing_step_derives_from_valid_day_and_hour():
    obs = _obs()
    obs.pop("step")
    obs.update({"day": 7, "hour": 13})

    state = GameState(obs)

    assert state.parse_valid is True
    assert state.day == 7
    assert state.hour == 13
    assert state.step == 7 * 24 + 13
    assert "missing_step" not in state.parse_warnings


def test_explicit_invalid_step_is_not_replaced_by_day_and_hour():
    obs = _obs()
    obs.update({"day": 7, "hour": 13, "step": "bad"})

    state = GameState(obs)

    assert state.parse_valid is False
    assert "invalid_step" in state.parse_warnings


def test_act010_malformed_nested_fields_keep_accessors_total():
    obs = _obs()
    obs["farms"][0] = {
        "money": 3000,
        "tiles": ["not-a-row"],
        "farmer": [4, 4],
        "hands": "bad",
        "unlocked_quadrants": "bad",
    }
    obs["private"] = {"shed": "bad", "seeds": "bad", "inventories": "bad"}
    obs["market"] = {"prices": {}, "inventory": {}}
    obs["town"] = {"unlocked_shops": None}

    state = GameState(obs)

    assert state.parse_valid is True
    assert state.money() == 3000.0
    assert state.shed() == {}
    assert state.seeds() == {}
    assert state.unit_inventories() == []
    assert state.crop_count("WHEAT") == 0
    assert state.animal_structures() == []
    assert state.price("WHEAT") == 25.0
    assert state.unlocked_shops() == []


def test_act011_farmer_and_hand_positions_must_be_pairs():
    obs = _obs()
    obs["farms"][0]["farmer"] = [4, 4, 9]
    obs["farms"][0]["hands"] = [[1, 2], [3, 4, 5], "bad"]

    state = GameState(obs)

    assert state.unit_positions() == [(1, 2)]


def test_act011_valid_farmer_keeps_valid_hands_and_drops_bad_ones():
    obs = _obs()
    obs["farms"][0]["farmer"] = [4, 4]
    obs["farms"][0]["hands"] = [[1, 2], [3, 4, 5], [10, 10]]

    state = GameState(obs)

    assert state.unit_positions() == [(4, 4), (1, 2)]


@pytest.mark.parametrize("farmer", [["a", 2], [float("nan"), 2], [float("inf"), 2],
                                    [10, 10]])
def test_act011_invalid_coordinate_elements_do_not_reassign_units(farmer):
    obs = _obs()
    obs["farms"][0]["farmer"] = farmer
    obs["farms"][0]["hands"] = [[1, 2]]

    state = GameState(obs)

    assert state.unit_positions() == [(1, 2)]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("money", -1),
        ("money", float("nan")),
        ("money", float("inf")),
        ("money", 10**13),
    ],
)
def test_act013_bad_money_is_fallback_not_planner_input(field, value):
    obs = _obs()
    obs["farms"][0][field] = value

    state = GameState(obs)

    assert state.parse_valid is False
    assert state.money() == 0.0
    reset_sessions()
    assert agent(obs, None) == empty_action()


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), 10**13, "bad"])
def test_act013_bad_market_price_is_fallback_not_planner_input(value):
    obs = _obs()
    obs["market"]["prices"] = {"WHEAT": value}

    state = GameState(obs)

    assert state.parse_valid is False
    assert state.price("WHEAT") == 25.0
    reset_sessions()
    assert agent(obs, None) == empty_action()


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), 10**13, "bad"])
def test_act013_bad_market_inventory_is_fallback_not_planner_input(value):
    obs = _obs()
    obs["market"]["inventory"] = {"WHEAT": value}

    state = GameState(obs)

    assert state.parse_valid is False
    reset_sessions()
    assert agent(obs, None) == empty_action()
