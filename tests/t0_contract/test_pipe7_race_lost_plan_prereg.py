import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_race_lost_plan.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_decided_single_production_candidate():
    data = card()
    assert data["card_id"] == "CARD-PIPE7-RACE-LOST-PLAN"
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_LOST_RACE_OR_BEHAVIOR"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1


def test_unique_change_is_race_lost_only():
    data = card()
    change = data["unique_behavioral_change"]
    assert "Only _race_lost is replaced" in change
    assert "No mirror gate" in change
    assert "sale advance" in change
    assert "clone predicate" in change
    assert data["algorithm"]["planned_window"].startswith("Using _IMPL.chassis.players")


def test_seed_blocks_are_fresh_disjoint_and_progressive():
    data = card()["data"]
    names = (
        "instrumentation_seeds",
        "stage_p_train_seeds",
        "stage_p_validation_seeds",
        "stage_s_holdout_seeds",
        "pipe7_promotion_seeds",
    )
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(6204, 6248))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]
    assert "6064-6203 are excluded" in data["split_rules"]


def test_gates_keep_pipe7_hard_gate_and_strict_stage_s():
    gates = card()["gates"]
    assert "explicit non-inferiority" in gates["stage_p_train"]
    assert "Wilson95 lower bound >0.5" in gates["stage_s_holdout"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
    assert "Saturated or inconclusive fails" in gates["pipe7_promotion_h2h"]


def test_portfolio_uses_mirror_negative_evidence():
    portfolio = card()["portfolio_judgment"]
    assert "mirror-gate candidate never triggered" in portfolio["maximum_bottleneck"]
    assert "smallest remaining single-variable" in portfolio["priority_over_alternatives"]


def test_decision_stops_before_outcome_blocks():
    decision = card()["decision"]
    assert decision["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_LOST_RACE_OR_BEHAVIOR"
    assert "zero same-protocol action differences" in decision["summary"]
    assert decision["next"] == "STOP_AND_REPORT_NO_PLAN_READY"
