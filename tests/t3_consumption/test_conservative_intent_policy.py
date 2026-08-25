import copy
import json
from pathlib import Path

from src.agent import conservative_intent_policy as intent
from src.agent import policy, strategy
from src.agent.state_parser import GameState


FIXTURE = Path("tests/fixtures/server_obs_step0.json")


def _observation():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["observation"]


def _artifact(model):
    return {
        "primary": "test",
        "options": [intent.PRODUCTION, "dump_only"],
        "models": {"test": model},
    }


def test_features_are_symmetric_and_include_visible_crew_and_crops():
    obs = _observation()
    obs["day"] = 6
    obs["hour"] = 0
    obs["step"] = 144
    obs["farms"][0]["hands"] = [[1, 1], [2, 2]]
    obs["farms"][1]["hands"] = [[3, 3]]
    obs["farms"][0]["tiles"][0][0] = {
        "kind": "PLANT", "crop": "WHEAT", "planted_day": 0,
    }
    obs["farms"][1]["tiles"][0][0] = {
        "kind": "PASTURE", "animal": "COW",
    }

    p0 = intent.extract_features(obs)
    mirrored = copy.deepcopy(obs)
    mirrored["player"] = 1
    p1 = intent.extract_features(mirrored)

    assert p0["self_crew"] == 3 and p0["opp_crew"] == 2
    assert p0["self_crop_wheat"] == 1 and p0["opp_animal_cow"] == 1
    assert p1["self_crew"] == p0["opp_crew"]
    assert p1["opp_crew"] == p0["self_crew"]
    assert p1["self_animal_cow"] == p0["opp_animal_cow"]
    assert p1["opp_crop_wheat"] == p0["self_crop_wheat"]


def test_table_and_cart_only_choose_eligible_positive_intent():
    obs = _observation()
    stats = {
        "groups": 4, "min_groups": 3, "positive_rate": 0.75,
        "positive_rate_min": 0.6, "median_advantage": 12,
    }
    table = {
        "kind": "structured_table", "levels": [], "cells": {},
        "default": {"dump_only": stats},
    }
    assert intent.predict(obs, _artifact(table)) == "dump_only"
    tree = {"kind": "pairwise_cart", "trees": {"dump_only": stats}}
    assert intent.predict(obs, _artifact(tree)) == "dump_only"
    stats["median_advantage"] = 0
    assert intent.predict(obs, _artifact(tree)) == intent.PRODUCTION


def test_uncalibrated_intent_fails_closed_to_continuation():
    assert intent.allowed_intent("dump_only", []) == intent.PRODUCTION
    assert intent.allowed_intent("dump_only", ["product_dump"]) == intent.PRODUCTION
    assert intent.allowed_intent("dump_only", ["dump_only"]) == "dump_only"
    assert intent.allowed_intent(intent.PRODUCTION, ["dump_only"]) == intent.PRODUCTION


def test_action_projection_adds_only_available_inventory_and_sanitizes():
    obs = _observation()
    obs["private"]["shed"]["FERTILIZER"] = 3
    state = GameState(obs)
    action = {"farmer": ["PASS"], "hands": [], "market": []}
    projected = intent.apply_action("dump_only", action, state)
    assert projected["market"] == [["SELL", "FERTILIZER", 3]]


def test_missing_step_seat_one_remains_healthy_and_invalid_step_falls_back():
    obs = _observation()
    obs["player"] = 1
    obs["day"] = 4
    obs["hour"] = 3
    obs.pop("step")
    state = GameState(obs)
    assert state.parse_valid and state.step == 99

    broken = copy.deepcopy(obs)
    broken["step"] = "invalid"
    action = policy.agent(broken, {})
    assert action["farmer"] == ["PASS"]


def test_default_off_path_is_behavior_identical(monkeypatch):
    obs = _observation()
    policy.reset_sessions()
    expected = policy.agent(copy.deepcopy(obs), {})
    policy.reset_sessions()
    original = strategy.is_enabled
    monkeypatch.setattr(
        strategy,
        "is_enabled",
        lambda layer: False if layer == strategy.L_CONSERVATIVE_INTENT_POLICY else original(layer),
    )
    actual = policy.agent(copy.deepcopy(obs), {})
    assert actual == expected
