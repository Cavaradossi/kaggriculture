import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_r97_event_attribution.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_diagnostic_and_not_submission_capable():
    data = card()
    assert data["class"] == "DIAGNOSTIC"
    assert data["status"] == "DECIDED_ACCEPT_DIAGNOSTIC_EVENT_LINK"
    assert data["submission_capable"] is False
    assert data["distance_to_upload"].startswith("diagnostic_then_fresh_production_candidate")


def test_seen_blocks_are_explicit_and_not_relabelled_fresh():
    data = card()["data"]
    flat = [seed for seeds in data["reused_seen_blocks"].values() for seed in seeds]
    assert flat == list(range(5888, 5916))
    assert "not fresh" in data["independence"]
    assert "cannot authorize" in data["independence"]


def test_output_excludes_rewards_and_shared_price_claims():
    data = card()
    assert "No reward" in data["inputs_outputs"]["outputs"]
    assert "No claim to simulate shared prices" in data["inputs_outputs"]["ledger_role"]
    assert data["budgets"]["games"].startswith("336 total lineage games")


def test_decision_requires_all_outcome_blocks_and_identity():
    rule = card()["decision_rule"]
    assert "zero wrapper/shadow action difference" in rule["identity_gate"]
    for block in ("stage_p_train", "stage_p_validation", "stage_s_holdout"):
        assert block in rule["supports_link"]
    assert "at least two opponent families" in rule["supports_link"]


def test_registry_declares_reuse_without_new_reservation():
    registry = json.loads((ROOT / "src/agent/experiments/prereg/seed_registry.json").read_text(encoding="utf-8"))
    item = registry["reserved_future_blocks"]["pipe7_r95_r97_event_attribution"]
    assert item["new_seed_reservation"] is False
    assert item["reward_retention"] is False
    assert item["status"] == "DECIDED_ACCEPT_DIAGNOSTIC_EVENT_LINK"


def test_recorded_result_is_behavior_neutral_and_supports_link():
    result = json.loads((ROOT / "src/agent/experiments/results/pipe7_r95_r97_event_attribution/event_attribution.json").read_text(encoding="utf-8"))
    summary = result["summary"]
    assert result["reward_retained"] is False
    assert result["independent_evidence"] is False
    assert summary["lineage_games"] == 336
    assert summary["hard_failures"] == 0
    assert summary["identity_action_differences"] == 0
    assert summary["block_r97_unit_deltas"] == {
        "instrumentation": 12,
        "stage_p_train": 46,
        "stage_p_validation": 70,
        "stage_s_holdout": 30,
    }
    assert summary["decision"] == "SUPPORTS_EVENT_LINK"
