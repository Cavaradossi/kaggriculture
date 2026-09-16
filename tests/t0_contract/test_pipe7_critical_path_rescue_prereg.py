import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_critical_path_rescue.json"
REGISTRY = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    # Git may materialize tracked text with CRLF on Windows. Repository source
    # identities are computed from the canonical LF form.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_card_is_complete_decided_production_candidate():
    card = _load(PREREG)
    assert card["card_id"] == "CARD-PIPE7-CRITICAL-PATH-RESCUE"
    assert card["status"] == "DECIDED_REJECT_INVALID_PARENT_SHADOW_AND_STAGE_P_WORSE"
    assert card["class"] == "PRODUCTION_CANDIDATE"
    assert card["submission_capable"] is True
    for field in (
        "distance_to_upload",
        "problem_ids",
        "hypothesis",
        "controls",
        "unique_behavioral_change",
        "algorithm",
        "data",
        "metrics",
        "gates",
        "budgets",
        "stop_conditions",
        "deliverables",
    ):
        assert card[field]


def test_pipe7_parent_identity_is_frozen_and_mandatory_for_promotion():
    card = _load(PREREG)
    parent = card["controls"]["mechanism_control"]
    parent_path = ROOT / parent["source"]
    assert parent_path.is_file()
    assert _sha256(parent_path) == parent["source_sha256"]
    mandatory = card["controls"]["promotion_controls"]["mandatory_pipe7"]
    assert mandatory["source_sha256"] == parent["source_sha256"]
    assert mandatory["submission_id"] == 56280528
    assert "additional mandatory direct control" in card["controls"]["promotion_controls"]["contemporaneous_rule"]


def test_candidate_is_one_structural_rule_not_a_parameter_grid():
    card = _load(PREREG)
    algorithm = card["algorithm"]
    assert algorithm["candidate_count"] == 1
    assert algorithm["production_continuation_always_present"] is True
    assert algorithm["window"].startswith("steps 696..711")
    text = json.dumps(card, sort_keys=True)
    assert "opponent identity" in text
    assert "future shops" in text
    assert "zero_slack" in algorithm
    assert "horizon" not in algorithm.get("selection", "").lower()


def test_registered_blocks_are_disjoint_and_match_card():
    card = _load(PREREG)
    registry_doc = _load(REGISTRY)
    registry = registry_doc["consumed_allocations"]["pipe7_critical_path_rescue"]
    names = (
        "instrumentation_seeds",
        "stage_p_train_seeds",
        "stage_p_validation_seeds",
        "stage_s_holdout_seeds",
        "pipe7_promotion_h2h_seeds",
    )
    seen = set()
    for name in names:
        values = card["data"][name]
        assert values == list(range(values[0], values[-1] + 1))
        assert not seen.intersection(values)
        seen.update(values)
    assert min(seen) == 5600
    assert max(seen) == 5643
    assert registry["instrumentation"] == {"lo": 5600, "hi": 5603, "consumed": True}
    assert registry["pipe7_promotion_h2h"]["lo"] == 5628
    assert registry["pipe7_promotion_h2h"]["hi"] == 5643
    assert "5600-5643" in registry_doc["do_not_reuse"]
    assert "pipe7_critical_path_rescue" not in registry_doc["reserved_future_blocks"]


def test_heterogeneous_fixture_hashes_match():
    card = _load(PREREG)
    for opponent in card["data"]["heterogeneous_opponents"].values():
        path = ROOT / opponent["path"]
        assert path.is_file()
        assert _sha256(path) == opponent["source_sha256"]
