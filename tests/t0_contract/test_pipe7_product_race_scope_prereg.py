import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_product_race_scope.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_single_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1
    assert data["algorithm"]["production_continuation_always_present"] is True
    assert data["decision"]["next"] == "STOP_AND_REPORT_NO_PLAN_READY"


def test_only_product_scope_changes_not_horizon_values():
    data = card()
    change = data["unique_behavioral_change"]
    assert "only to P" in change
    assert "horizon value" in change
    assert "inherited 8 and 24 horizons are not searched" in data["algorithm"]["not_a_grid"]


def test_fresh_blocks_are_disjoint_and_progressive():
    data = card()["data"]
    names = (
        "instrumentation_seeds", "stage_p_train_seeds",
        "stage_p_validation_seeds", "stage_s_holdout_seeds",
        "pipe7_promotion_seeds",
    )
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(5800, 5844))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]


def test_instrumentation_and_release_fail_closed():
    gates = card()["gates"]
    assert "parent's lost-race escalation" in gates["instrumentation"]
    assert "evidenced-product market order equals parent" in gates["instrumentation"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
    assert "latest-two" in gates["additional_current_control"]
    assert "submission_guard" in gates["release"]
