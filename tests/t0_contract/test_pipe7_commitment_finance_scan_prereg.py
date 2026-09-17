import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_commitment_finance_scan.json"
REGISTRY = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def test_card_is_production_candidate_with_pipe7_hard_gate():
    card = json.loads(PREREG.read_text())
    assert card["card_id"] == "CARD-PIPE7-COMMITMENT-FINANCE-SCAN"
    assert card["class"] == "PRODUCTION_CANDIDATE"
    assert card["submission_capable"] is True
    assert card["status"] == "PLAN_READY"
    assert card["controls"]["promotion_control"]["submission_id_at_preregistration"] == 56280528
    assert "pipe7_promotion_h2h" in card["gates"]
    assert "Unmodified Pipe7 is never the candidate" in card["gates"]["upload"]


def test_unique_change_is_bounded_and_does_not_reuse_failed_knobs():
    card = json.loads(PREREG.read_text())
    unique = card["unique_behavioral_change"]
    forbidden = ("R95", "R97", "terminal planner", "opening transaction")
    assert "already-planned parent SELL orders due within the next 24 turns" in unique
    assert "Unknown states return byte-equivalent Pipe7" in unique
    for token in forbidden:
        assert token in unique
    assert card["candidate_space"]["fixed_sale_lookahead_turns"] == 24
    assert card["candidate_space"]["max_options"] == 4


def test_seed_blocks_are_fresh_and_registered():
    card = json.loads(PREREG.read_text())
    registry = json.loads(REGISTRY.read_text())
    reserved = registry["reserved_future_blocks"]["pipe7_commitment_finance_scan"]
    assert reserved["card"] == card["card_id"]
    all_seeds = []
    for key in (
        "instrumentation_seeds",
        "stage_p_train_seeds",
        "stage_p_validation_seeds",
        "stage_s_holdout_seeds",
        "pipe7_promotion_seeds",
    ):
        all_seeds.extend(card["data"][key])
    assert all_seeds == list(range(6064, 6108))
    assert "6064-6107" in registry["do_not_reuse"]
