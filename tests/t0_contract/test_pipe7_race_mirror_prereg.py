import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_race_mirror.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_decided_single_production_candidate():
    data = card()
    assert data["card_id"] == "CARD-PIPE7-RACE-MIRROR"
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_MIRROR_OR_BEHAVIOR"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1


def test_unique_change_is_mirror_only():
    data = card()
    change = data["unique_behavioral_change"]
    assert "step 1 only" in change
    assert "abs(own_money-rival_money)<0.5" in change
    assert "_race_lost" in change
    assert "No opening" in change
    assert data["algorithm"]["reservation_boundary"].startswith("The parent Pipe7 clone gate remains")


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
    assert flat == list(range(6160, 6204))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]
    assert "6064-6159 are excluded" in data["split_rules"]


def test_gates_keep_pipe7_hard_gate_and_strict_stage_s():
    gates = card()["gates"]
    assert "explicit non-inferiority" in gates["stage_p_train"]
    assert "Wilson95 lower bound >0.5" in gates["stage_s_holdout"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
    assert "Saturated or inconclusive fails" in gates["pipe7_promotion_h2h"]


def test_portfolio_judgment_names_bottleneck_and_alternatives():
    portfolio = card()["portfolio_judgment"]
    assert "mandatory current hard gate" in portfolio["maximum_bottleneck"]
    assert "stricter lost-race trigger" in portfolio["priority_over_alternatives"]


def test_decision_stops_before_outcome_blocks():
    decision = card()["decision"]
    assert decision["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_MIRROR_OR_BEHAVIOR"
    assert "no mirror-positive seed cluster" in decision["summary"]
    assert decision["next"] == "STOP_AND_REPORT_NO_PLAN_READY"
