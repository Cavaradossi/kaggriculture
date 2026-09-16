import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json"

def card(): return json.loads(PREREG.read_text(encoding="utf-8"))

def test_card_is_decided_production_candidate():
    data = card()
    assert data["class"] == "PRODUCTION_CANDIDATE"
    assert data["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE"
    assert data["submission_capable"] is True
    assert data["algorithm"]["candidate_count"] == 1

def test_boundary_is_semantic_and_parent_buy_remains_cap():
    data = card()
    assert "First future" in data["algorithm"]["cycle_boundary"]
    assert "no numeric horizon" in data["algorithm"]["cycle_boundary"]
    assert "original parent BUY" in data["unique_behavioral_change"]
    assert data["algorithm"]["not_a_grid"].startswith("No day count")

def test_seed_blocks_are_fresh_and_progressive():
    data = card()["data"]
    names = ("instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds", "stage_s_holdout_seeds", "pipe7_promotion_seeds")
    flat = [seed for name in names for seed in data[name]]
    assert flat == list(range(5976, 6020))
    assert len(flat) == len(set(flat))
    assert "remain unread" in data["split_rules"]

def test_release_requires_strict_stage_s_and_pipe7():
    gates = card()["gates"]
    assert "supply_buy_units does not exceed" in gates["instrumentation"]
    assert "Wilson95 lower bound >0.5" in gates["stage_s_holdout"]
    assert "Wilson95 lower bound >0.5" in gates["pipe7_promotion_h2h"]

def test_failed_instrumentation_closes_every_outcome_block():
    registry = json.loads((ROOT / "src/agent/experiments/prereg/seed_registry.json").read_text(encoding="utf-8"))
    allocation = registry["reserved_future_blocks"]["pipe7_r95_replenishment_cycle"]
    assert allocation["instrumentation"]["consumed"] is True
    assert allocation["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE"
    for name in ("stage_p_train", "stage_p_validation", "stage_s_holdout", "pipe7_promotion_h2h"):
        assert allocation[name]["sealed_unread"] is True
        assert allocation[name]["closed"] is True
