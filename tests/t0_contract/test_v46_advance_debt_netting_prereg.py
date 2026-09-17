import difflib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/v46_advance_debt_netting.json"
PARENT = ROOT / "src/agent/experiments/candidates/v46_advance_debt_netting/parent_v46.py"
CANDIDATE = ROOT / "src/agent/experiments/candidates/v46_advance_debt_netting/candidate.py"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_single_self_developed_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_STAGE_S_WILSON"
    assert data["submission_capable"] is True
    assert "_ADV_SUBTRACT_DEBTS" in data["unique_behavioral_change"]
    assert "uploaded as ART-AHMED-V46-ISOLATED" in data["hypothesis"]["observation"]


def test_candidate_diff_is_exactly_the_preregistered_switch():
    parent = PARENT.read_text(encoding="utf-8").splitlines()
    candidate = CANDIDATE.read_text(encoding="utf-8").splitlines()
    diff = list(difflib.unified_diff(parent, candidate, lineterm=""))
    body = [line for line in diff if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
    assert body == ["-_ADV_SUBTRACT_DEBTS=False", "+_ADV_SUBTRACT_DEBTS=True"]


def test_seed_blocks_are_fresh_progressive_and_disjoint():
    data = card()["data"]
    names = ("instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds", "stage_s_holdout_seeds", "promotion_control_seeds")
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(6108, 6152))
    assert len(flat) == len(set(flat))
    assert "stay unread" in data["data" if False else "split_rules"]


def test_gates_keep_v46_and_pipe7_controls():
    gates = card()["gates"]
    assert "paired score >=0.5 versus V46 parent" in gates["stage_p_train"]
    assert "Wilson95 lower bound >0.5 versus V46 parent" in gates["stage_s_holdout"]
    assert "versus frozen V46" in gates["v46_promotion_h2h"]
    assert "versus frozen Pipe7 repaired" in gates["pipe7_promotion_h2h"]
    assert "Pipe7 remains mandatory" in gates["pipe7_promotion_h2h"]
