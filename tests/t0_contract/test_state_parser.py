import math

import pytest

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
def test_act014_bad_remaining_overage_maps_to_conservative_zero(bad):
    value = GameState(_obs(bad)).remaining_overage
    assert value == 0.0
    assert math.isfinite(value)


def test_act014_missing_remaining_overage_maps_to_conservative_zero():
    assert GameState(_obs(include=False)).remaining_overage == 0.0
