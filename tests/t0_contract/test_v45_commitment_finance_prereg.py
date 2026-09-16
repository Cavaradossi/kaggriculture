import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/v45_commitment_finance_macro.json"
SEEDS = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_card_is_a_bounded_production_candidate_with_separate_controls():
    card = _load(PREREG)

    assert card["status"] == "DECIDED"
    assert card["class"] == "PRODUCTION_CANDIDATE"
    assert card["submission_capable"] is True
    assert card["controls"]["mechanism_control"]["artifact_id"] == "ART-AHMED-V45-ISOLATED"
    assert card["controls"]["promotion_control"]["artifact_id"] == "ART-AHMED-V45-ISOLATED"
    assert len(card["candidate_space"]["options"]) == 5
    assert card["candidate_space"]["production_continuation_always_present"] is True
    assert card["candidate_space"]["fixed_sale_lookahead_turns"] == 24
    assert card["candidate_space"]["fixed_feed_protection_turns"] == 5


def test_splits_are_disjoint_ordered_and_registered():
    card = _load(PREREG)
    blocks = [
        card["data"]["instrumentation_seeds"],
        card["data"]["stage_p_train_seeds"],
        card["data"]["stage_p_validation_seeds"],
        card["data"]["stage_s_holdout_seeds"],
        card["data"]["promotion_h2h_seeds"],
    ]

    flat = [seed for block in blocks for seed in block]
    assert flat == list(range(5510, 5554))
    assert len(flat) == len(set(flat))

    registry = _load(SEEDS)
    allocation = registry["consumed_allocations"]["v45_commitment_finance_macro"]
    assert allocation["status"] == "DECIDED_REJECT_STAGE_P_NO_TRIGGER"
    assert allocation["instrumentation"] == {"lo": 5510, "hi": 5513}
    assert allocation["promotion_h2h"] == {
        "lo": 5538,
        "hi": 5553,
        "sealed_unread": True,
    }
    assert "5510-5553" in registry["do_not_reuse"]


def test_release_requires_direct_current_promotion_control_h2h():
    card = _load(PREREG)
    gate = card["gates"]["promotion_h2h"]
    upload = card["gates"]["upload"]

    assert "current in-slot strongest recoverable promotion control" in gate
    assert "Wilson 95% lower bound is > 0.5" in gate
    assert "contemporaneous direct promotion-control H2H" in upload
    assert "saturated" in upload
