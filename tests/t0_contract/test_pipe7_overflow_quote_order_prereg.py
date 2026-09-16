import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_overflow_quote_order.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_decided_single_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_MULTI_PRODUCT_TRIGGER"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1
    assert data["algorithm"]["production_continuation_always_present"] is True


def test_change_is_order_only_and_not_grid():
    data = card()
    change = data["unique_behavioral_change"]
    for required in ("Original market orders", "quantities", "field commands"):
        assert required in change
    assert data["algorithm"]["not_a_grid"].startswith("No product subset")
    assert "No claim to simulate shared prices" in data["algorithm"]["certificate"]


def test_seed_blocks_are_fresh_and_progressive():
    data = card()["data"]
    names = ("instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds",
             "stage_s_holdout_seeds", "pipe7_promotion_seeds")
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(5844, 5888))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]


def test_release_requires_pipe7_and_current_slot_audit():
    gates = card()["gates"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
    assert "latest-two" in gates["additional_current_control"]
    assert "submission_guard" in gates["release"]
