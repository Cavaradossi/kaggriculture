"""Contract tests for the offline tape-factory Stage 0 preregistration."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "offline_tape_factory.json"
SEEDS = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DECISION = ROOT / "src" / "agent" / "experiments" / "results" / "offline_tape_factory" / "decision.json"
IDENTITY = ROOT / "src" / "agent" / "experiments" / "results" / "offline_tape_factory" / "identity.json"


def test_tape_factory_prereg_locks_record_replay_not_search():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    assert doc["card"] == "CARD-OFFLINE-TAPE-FACTORY"
    assert doc["status"] == "DECIDED_ACCEPT_FOUNDATION"
    assert doc["class"] == "FOUNDATION"
    assert doc["submission_capable"] is False
    assert doc["generator"]["name"] == "connected_schedule_factory"
    assert doc["generator"]["search_authorized_on_this_card"] is False
    assert doc["generator"]["adoption_threshold"] is None
    assert doc["stage_0"]["authorized"] is True
    assert doc["stage_1"]["authorized"] is False
    block = doc["stage_0"]["replay_block"]
    assert block["lo"] == 4964
    assert block["hi"] == 4971
    assert block["n_episodes"] == 32
    assert "fill_49_plan0_worlds" in doc["fork_events"]["forbidden_knobs"]
    assert "assume_tape_never_buys_land4" in doc["fork_events"]["forbidden_knobs"]
    identity = doc["stage_0"]["identity"]
    assert identity["expected_reward"] == 195736.0
    assert identity["expected_behavior_fingerprint"].startswith("f86af8b5")


def test_tape_factory_stage_0_seeds_are_reserved():
    registry = json.loads(SEEDS.read_text(encoding="utf-8"))
    assert "4964-4971" in registry["do_not_reuse"]
    row = registry["consumed_allocations"]["offline_tape_factory"]
    assert row["stage_0_record_replay"] == {"lo": 4964, "hi": 4971}
    assert row["status"] == "DECIDED_ACCEPT_FOUNDATION"
    assert row["skipped_not_consumed"]["lo"] == 4604
    assert row["skipped_not_consumed"]["hi"] == 4963


def test_tape_factory_stage_0_decision_accepts_record_replay():
    decision = json.loads(DECISION.read_text(encoding="utf-8"))
    identity = json.loads(IDENTITY.read_text(encoding="utf-8"))
    assert decision["status"] == "DECIDED_ACCEPT_FOUNDATION"
    assert decision["n_ok"] == 16
    assert decision["n_expected"] == 16
    assert decision["mismatches"] == []
    assert decision["stage_1_ran"] is False
    assert decision["root_main_py_changed"] is False
    assert decision["upload"] is False
    assert identity["ok"] is True
    assert identity["digest"] == identity["expected_digest"]
    assert identity["reward"] == 195736.0
