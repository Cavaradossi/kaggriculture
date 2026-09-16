import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json"

def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))

def test_card_is_decided_single_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_STAGE_S_WILSON"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1

def test_certificate_is_own_state_only_and_not_a_grid():
    algorithm = card()["algorithm"]
    assert "exact equality" in algorithm["certificate"]
    assert "No claim to simulate shared prices" in algorithm["certificate"]
    assert "cash is diagnostic" in algorithm["certificate"]
    assert algorithm["not_a_grid"].startswith("No quantity")

def test_seed_blocks_are_fresh_and_progressive():
    data = card()["data"]
    names = ("instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds",
             "stage_s_holdout_seeds", "pipe7_promotion_seeds")
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(5932, 5976))
    assert len(flat) == len(set(flat))
    assert "stay unread" in data["split_rules"]

def test_gates_are_progressive_and_direct_pipe7_is_mandatory():
    gates = card()["gates"]
    assert "before any seed" in gates["microcertificate"]
    assert "next-step" in gates["instrumentation"]
    assert "Wilson95 lower bound >0.5" in gates["stage_s_holdout"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]
