import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_r97_carry.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_single_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_STAGE_S_WILSON"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1


def test_change_is_semantic_bounded_carry_not_grid():
    algorithm = card()["algorithm"]
    assert algorithm["search_start"].startswith("step+49")
    assert "first future pickup with positive certified actor demand" in algorithm["commitment"]
    assert "never exceed" in algorithm["commitment"]
    assert "main farmer remains exact" in algorithm["own_position_continuation"]
    assert "not treated as proof" in algorithm["planned_buy_boundary"]
    assert algorithm["not_a_grid"].startswith("No fixed extra unit")
    assert "No claim to simulate shared prices" in algorithm["ledger_role"]


def test_seed_blocks_are_fresh_disjoint_and_progressive():
    data = card()["data"]
    names = ("instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds", "stage_s_holdout_seeds", "pipe7_promotion_seeds")
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(6020, 6064))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]


def test_instrumentation_and_release_keep_pipe7_hard_gate():
    gates = card()["gates"]
    assert "restored units never exceed" in gates["instrumentation"]
    assert "supply_buy_units does not exceed" in gates["instrumentation"]
    assert "Wilson95 lower bound >0.5" in gates["stage_s_holdout"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]


def test_diagnostic_basis_is_explicitly_non_independent():
    basis = card()["controls"]["diagnostic_basis"]
    assert basis["status"] == "DECIDED_ACCEPT_DIAGNOSTIC_EVENT_LINK"
    assert basis["independent_evidence"] is False
