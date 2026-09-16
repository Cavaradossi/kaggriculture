import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_step1_signal_lineage.json"
RESULT = ROOT / "src/agent/experiments/results/pipe7_step1_signal_lineage/decision.json"


def load_card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_complete_second_foundation_slot():
    card = load_card()
    assert card["class"] == "FOUNDATION"
    assert card["status"] == "DECIDED_REJECT_VALIDATION_NO_CLASS_SUPPORT"
    assert card["submission_capable"] is False
    assert card["model"]["candidate_count"] == 1
    assert card["model"]["no_hyperparameter_search"] is True
    assert "second consecutive" in card["portfolio_constraint"]
    assert card["decision"]["next"] == "STOP_AND_REPORT_FORMAL_PORTFOLIO_SYNTHESIS_REQUIRED"


def test_sources_are_hash_unique_and_lineages_do_not_cross_splits():
    sources = load_card()["data"]["source_manifest"]
    assert len(sources) == 19
    assert len({row["source_sha256"] for row in sources}) == len(sources)
    lineage_splits = {}
    for row in sources:
        lineage_splits.setdefault(row["lineage"], set()).add(row["split"])
    assert all(len(splits) == 1 for splits in lineage_splits.values())
    assert {row["split"] for row in sources} == {"train", "validation", "holdout"}


def test_seed_blocks_are_fresh_disjoint_and_holdout_is_gated():
    card = load_card()
    blocks = [card["data"][key] for key in ("train_seeds", "validation_seeds", "holdout_seeds")]
    flat = [seed for block in blocks for seed in block]
    assert flat == list(range(5744, 5756))
    assert len(flat) == len(set(flat))
    assert "unchanged tree" in card["gates"]["holdout"]


def test_features_exclude_identity_hidden_state_and_reward():
    card = load_card()
    features = " ".join(card["inputs_outputs"]["features"]).lower()
    for forbidden in ("seed", "source", "hash", "lineage", "private", "reward", "terminal"):
        assert forbidden not in features
    assert "Pipe7" in card["gates"]["consumer_boundary"]


def test_validation_rejection_keeps_holdout_unread():
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    assert result["decision"] == "DECIDED_REJECT_VALIDATION"
    assert {row["label"] for row in result["train_rows"]} == {"SELL"}
    assert {row["label"] for row in result["validation_rows"]} == {"SELL"}
    assert result["validation_metrics"]["per_class"]["BUY"]["support"] == 0
    assert result["validation_pass"] is False
    assert result["holdout_rows"] == []
    assert result["holdout_metrics"] is None
