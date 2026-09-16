import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/v45_robust_opening_transaction.json"
SEEDS = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_card_is_bounded_production_candidate_with_current_direct_control():
    card = load(PREREG)
    assert card["status"] == "DECIDED_REJECT_TEACHER_GATE"
    assert card["class"] == "PRODUCTION_CANDIDATE"
    assert card["submission_capable"] is True
    assert card["controls"]["mechanism_control"]["artifact_id"] == "ART-AHMED-V45-ISOLATED"
    assert card["controls"]["promotion_control"]["artifact_id_at_preregistration"] == "ART-AHMED-V45-ISOLATED"
    assert card["transaction_grammar"]["max_compiled_non_parent_candidates"] == 4
    assert card["transaction_grammar"]["production_continuation_always_present"] is True
    assert card["transaction_grammar"]["no_posthoc_expansion"] is True


def test_teacher_is_hash_locked_seen_replay_stress_only():
    card = load(PREREG)
    teacher = card["teacher_inputs"]
    assert teacher["catalog_sha256"] == "c3038ac0413fa209dbdbe56dae884863d46aceb2f8e4a318a04e1bea73781632"
    assert "already seen" in teacher["selection"]
    assert "cannot support a promotion or win-rate claim" in teacher["boundary"]
    assert card["teacher_oracle"]["ranking"].startswith("retain candidates with worst-scenario own-money delta > 0")
    hard_filter = card["teacher_oracle"]["hard_filter"]
    assert "both players remain ACTIVE" in hard_filter
    assert "_commit_unit return value" in hard_filter
    assert "next unexecuted parent action is identical" in hard_filter


def test_splits_are_disjoint_sequential_and_registered():
    card = load(PREREG)
    blocks = [
        card["data"]["stage_p_train_seeds"],
        card["data"]["stage_p_validation_seeds"],
        card["data"]["stage_s_holdout_seeds"],
        card["data"]["promotion_h2h_seeds"],
    ]
    flat = [seed for block in blocks for seed in block]
    assert flat == list(range(5560, 5600))
    assert len(flat) == len(set(flat))
    registry = load(SEEDS)
    allocation = registry["consumed_allocations"]["v45_robust_opening_transaction"]
    assert allocation["status"] == "DECIDED_REJECT_TEACHER_GATE"
    assert allocation["promotion_h2h"] == {"lo": 5584, "hi": 5599, "sealed_unread": True}
    assert "5554-5599" in registry["do_not_reuse"]


def test_stage_and_upload_gates_cannot_skip_current_promotion_control():
    card = load(PREREG)
    assert "Wilson 95% lower bound" in card["gates"]["stage_s_holdout"]
    assert "current strongest recoverable latest-two artifact" in card["gates"]["promotion_h2h"]
    assert "Saturated or inconclusive is not a pass" in card["gates"]["promotion_h2h"]
    assert "contemporaneous direct promotion-control gate" in card["gates"]["upload"]
