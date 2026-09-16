import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_ablation.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_decided_single_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_STAGE_S_WILSON"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1
    assert data["unique_behavioral_change"].startswith("Only the R95")


def test_ablation_is_not_a_quantity_grid_and_ledger_cannot_rank():
    data = card()
    assert data["algorithm"]["not_a_grid"].startswith("No partial disable")
    assert "cannot select" in data["algorithm"]["ledger_role"]
    assert "No claim to simulate shared prices" in data["algorithm"]["ledger_role"]


def test_seed_blocks_are_fresh_disjoint_and_progressive():
    data = card()["data"]
    names = ("instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds",
             "stage_s_holdout_seeds", "pipe7_promotion_seeds")
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(5888, 5932))
    assert len(flat) == len(set(flat))
    assert "remains unread" in data["split_rules"]


def test_gates_require_behavior_stage_p_stage_s_and_pipe7():
    gates = card()["gates"]
    assert "same-observation action difference" in gates["instrumentation"]
    assert "score >=0.5" in gates["stage_p_train"]
    assert "Wilson95 lower bound >0.5" in gates["stage_s_holdout"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
    assert "latest-two" in gates["additional_current_control"]
