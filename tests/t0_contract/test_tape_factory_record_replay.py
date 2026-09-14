"""Stage 0 tape factory: stateless replay plumbing, no root main import, no search."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tools.tape_factory import (
    TapePlayer,
    compare_record_replay,
    fork_events_from_recording,
    run_stage_1,
)
from tools.tape_ood import classify_route

ROOT = Path(__file__).resolve().parents[2]


def test_stateless_player_indexes_recorded_step():
    tape = [
        {"farmer": ["PASS"], "hands": [], "market": []},
        {"farmer": ["NORTH"], "hands": [["PASS"]], "market": [["SELL", "WHEAT", 1]]},
    ]
    player = TapePlayer(tape)
    first = player({"step": 0, "player": 0, "farms": [{}]}, None)
    second = player({"step": 1, "player": 0, "farms": [{}]}, None)
    assert first["farmer"] == ["PASS"]
    assert second["farmer"] == ["NORTH"]
    assert second["market"] == [["SELL", "WHEAT", 1]]
    second["farmer"] = ["EAST"]
    again = player({"step": 1, "player": 0, "farms": [{}]}, None)
    assert again["farmer"] == ["NORTH"]


def test_stateless_player_out_of_range_is_schema_pass():
    player = TapePlayer([])
    action = player({"step": 0, "player": 0, "farms": [{"hands": [0, 1]}]}, None)
    assert action["farmer"] == ["PASS"]
    assert action["hands"] == [["PASS"], ["PASS"]]
    assert action["market"] == []


def test_factory_module_does_not_import_root_main():
    tree = ast.parse((ROOT / "tools" / "tape_factory.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "main" and not alias.name.startswith("main.")
                       for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.module != "main"
            assert not (node.module or "").startswith("main.")


def test_stage_1_beam_is_not_callable_on_this_card():
    with pytest.raises(RuntimeError, match="not authorized"):
        run_stage_1()


def test_fork_events_record_plan_zero_as_in_support():
    shops = {0: [], 144: ["BAKERY", "PIZZA_SHOP"], 216: ["BAKERY", "PIZZA_SHOP", "YARN_STORE"]}
    events = fork_events_from_recording(shops)
    route = classify_route(["BAKERY", "PIZZA_SHOP"])
    assert route["route_kind"] == "default_plan_0"
    assert route["plan_id"] == 0
    assert route["in_support"] is True
    assert events["F2_yarn_in_first_two"]["shop_key_ood"] is False
    assert events["F2_yarn_in_first_two"]["plan_id"] == 0
    assert len(events["F4_later_shop_unlocks"]) == 1


def test_compare_detects_cash_and_action_mismatch():
    recorded = {
        "submitted_actions": [{"farmer": ["PASS"], "hands": [], "market": []}],
        "n_actions": 1,
        "our_reward": 10.0,
        "status": ["DONE", "DONE"],
        "crash": None,
        "illegal": False,
        "route": {"plan_id": 0, "route_kind": "default_plan_0", "shop_key_ood": False},
        "examiner_class": "builtin_not_eval01",
    }
    replayed = dict(recorded)
    replayed["our_reward"] = 9.0
    replayed["submitted_actions"] = [{"farmer": ["NORTH"], "hands": [], "market": []}]
    report = compare_record_replay(recorded, replayed)
    assert report["ok"] is False
    assert "cash_mismatch" in report["reasons"]
    assert "action_mismatch" in report["reasons"]
