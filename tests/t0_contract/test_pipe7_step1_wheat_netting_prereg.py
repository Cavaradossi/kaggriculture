import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_step1_wheat_netting.json"
REGISTRY = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def test_pipe7_step1_wheat_netting_records_instrumentation_rejection():
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    assert prereg["card_id"] == "CARD-PIPE7-STEP1-WHEAT-NETTING"
    assert prereg["class"] == "PRODUCTION_CANDIDATE"
    assert prereg["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_PROVABLE_TRANSFORM"
    assert prereg["submission_capable"] is True
    assert prereg["algorithm"]["candidate_count"] == 1
    assert prereg["algorithm"]["production_continuation_always_present"] is True
    assert "SELL WHEAT 8" in prereg["unique_behavioral_change"]
    assert "zero quantity sweep" in prereg["budgets"]["candidate_search"]


def test_seed_blocks_are_disjoint_and_registered():
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    keys = (
        "instrumentation_seeds",
        "stage_p_train_seeds",
        "stage_p_validation_seeds",
        "stage_s_holdout_seeds",
        "pipe7_promotion_h2h_seeds",
    )
    blocks = [prereg["data"][key] for key in keys]
    flattened = [seed for block in blocks for seed in block]
    assert len(flattened) == len(set(flattened))
    assert min(flattened) == 5688
    assert max(flattened) == 5731
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    row = registry["reserved_future_blocks"]["pipe7_step1_wheat_netting"]
    assert row["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_PROVABLE_TRANSFORM"
    assert row["instrumentation"] == {"lo": 5688, "hi": 5691, "consumed": True}
    assert row["stage_p_train"]["sealed_unread"] is True
    assert row["stage_p_train"]["closed"] is True
    assert "5688-5731" in registry["do_not_reuse"]


def test_pipe7_is_mandatory_promotion_control():
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    control = prereg["controls"]["promotion_controls"]["mandatory_pipe7"]
    assert control["submission_id"] == 56280528
    assert control["source_sha256"] == "5f558cd39f30a4ef3425a7bc0baf97e4787e1a26248edc554cbafb2fde8b95d0"
    assert "Saturated or inconclusive does not pass" in prereg["gates"]["pipe7_promotion_h2h"]
