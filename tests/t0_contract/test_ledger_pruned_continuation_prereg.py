import json
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "ledger_pruned_sale_race_continuation.json"
SEEDS = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"


def test_ledger_pruned_card_is_stage_p_and_fail_closed():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    assert doc["class"] == "PRODUCTION_CANDIDATE"
    assert doc["status"] == "DECIDED"
    assert doc["stage"] == "P"
    assert doc["candidate_space"]["production_continuation_always_present"] is True
    assert doc["candidate_space"]["max_options_per_event"] == 16
    assert "zero false-prunes" in doc["gates"]["ledger_filter"]
    assert "non-inferiority" in doc["gates"]["stage_p_validation"]
    assert doc["gates"]["upload"] == "not authorized by this preregistration"
    assert any("engine-best" in item for item in doc["stop_conditions"])


def test_seed_registry_reserves_the_exact_card_splits():
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    registry = json.loads(SEEDS.read_text(encoding="utf-8"))
    allocation = registry["consumed_allocations"]["ledger_pruned_sale_race_continuation"]
    assert allocation["status"] == "DECIDED_ACCEPT_INTERNAL_NO_UPLOAD_AUTHORIZATION"
    assert prereg["data"]["instrumentation_seeds"] == list(range(5444, 5448))
    assert prereg["data"]["stage_p_train_seeds"] == list(range(5448, 5456))
    assert prereg["data"]["stage_p_validation_seeds"] == list(range(5456, 5464))
    assert prereg["data"]["stage_s_holdout_seeds"] == list(range(5464, 5472))
    assert allocation["stage_s_holdout"]["consumed"] is True


def test_source_identities_match_registered_captures_when_present():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    for path_key, hash_key in (("parent", "parent_sha256"), ("parity_target", "parity_target_sha256")):
        path = ROOT / doc["sources"][path_key]
        if path.is_file():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == doc["sources"][hash_key]


def test_problem_map_limits_ledger_to_filtering_not_ranking():
    text = (ROOT / "docs" / "PROBLEM_MAP.md").read_text(encoding="utf-8")
    section = text.split("### LEDGER-FEAS", 1)[1].split("### ECON-01", 1)[0]
    assert "unknown` 不得被剪枝" in section
    assert "不得作 plan 择优" in section
    assert "根 production 不得 import 账本" in section
