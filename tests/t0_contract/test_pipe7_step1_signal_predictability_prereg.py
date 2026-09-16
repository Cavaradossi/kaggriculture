import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_step1_signal_predictability.json"


def test_signal_card_records_source_gate_rejection():
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    assert card["class"] == "FOUNDATION"
    assert card["status"] == "DECIDED_REJECT_SOURCE_GATE"
    assert card["submission_capable"] is False
    assert card["model"]["candidate_count"] == 1
    assert card["model"]["max_depth"] == 2
    assert card["model"]["no_hyperparameter_search"] is True


def test_sources_and_seeds_are_disjoint():
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    sources = card["data"]["source_manifest"]
    hashes = [row["source_sha256"] for row in sources]
    assert len(sources) == 21
    assert len(hashes) == len(set(hashes))
    assert {row["split"] for row in sources} == {"train", "validation", "holdout"}
    seeds = [card["data"][key] for key in ("train_seeds", "validation_seeds", "holdout_seeds")]
    flat = [seed for block in seeds for seed in block]
    assert len(flat) == len(set(flat))
    assert min(flat) == 5732 and max(flat) == 5743


def test_features_exclude_identity_and_hidden_state():
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    features = " ".join(card["inputs_outputs"]["features"]).lower()
    for forbidden in ("seed", "source", "hash", "identity", "private", "opponent inventory"):
        assert forbidden not in features
    assert "new PRODUCTION_CANDIDATE" in card["gates"]["consumer_boundary"]
