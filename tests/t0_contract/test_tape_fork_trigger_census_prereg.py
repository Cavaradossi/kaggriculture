import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/tape_fork_trigger_census.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_decided_diagnostic_not_submission_capable():
    data = card()
    assert data["card_id"] == "CARD-TAPE-FORK-TRIGGER-CENSUS"
    assert data["class"] == "DIAGNOSTIC"
    assert data["status"] == "DECIDED_ACCEPT_DIAGNOSTIC_NO_STAGE1_ENTRY"
    assert data["submission_capable"] is False
    assert data["distance_to_upload"] == "none"


def test_no_behavior_change_or_stage1_search():
    data = card()
    assert data["unique_behavioral_change"].startswith("None")
    assert "does not create a candidate" in data["unique_behavioral_change"]
    assert "No Stage 1 search" in data["gates"]["forbidden"]


def test_seed_block_is_fresh_small_census():
    data = card()["data"]
    assert data["survey_seeds"] == [6248, 6249, 6250, 6251]
    assert len(set(data["survey_seeds"])) == 4
    assert "diagnostic census only" in data["split_rules"]


def test_decision_requires_coverage_and_dispersion():
    gates = card()["gates"]
    assert "coverage >=4 seed clusters" in gates["decision"]
    assert "non-zero margin dispersion" in gates["decision"]
    assert "STOP_AND_REPORT" in gates["decision"]


def test_decision_does_not_open_stage1():
    decision = card()["decision"]
    assert decision["status"] == "DECIDED_ACCEPT_DIAGNOSTIC_NO_STAGE1_ENTRY"
    assert "do not identify a deployable fork choice" in decision["summary"]
    assert decision["next"] == "STOP_AND_REPORT_NO_PLAN_READY"
