import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_critical_bundle_swap.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_upload_near_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_DOMINANCE"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1
    assert data["algorithm"]["production_continuation_always_present"] is True
    assert data["decision"]["next"] == "STOP_AND_REPORT_NO_PLAN_READY"


def test_blocks_are_fresh_disjoint_and_progressively_gated():
    data = card()["data"]
    names = (
        "instrumentation_seeds", "stage_p_train_seeds",
        "stage_p_validation_seeds", "stage_s_holdout_seeds",
        "pipe7_promotion_seeds",
    )
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(5756, 5800))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]


def test_search_is_structurally_bounded_before_simulation():
    algorithm = card()["algorithm"]
    text = " ".join(str(value) for value in algorithm.values())
    assert "C(n,2)" in text
    assert "never materializes a bundle cross-product" in text
    assert "No claim to simulate shared prices" in algorithm["certificate"]
    assert "no K" in algorithm["not_a_grid"]


def test_release_requires_direct_pipe7_and_current_control():
    gates = card()["gates"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
    assert "latest-two" in gates["additional_current_control"]
    assert "submission_guard" in gates["release"]
    assert gates["upload"].startswith("Authorized only for the exact frozen candidate")
