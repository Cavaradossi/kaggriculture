import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json"
REGISTRY = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_card_is_complete_decided_production_candidate():
    card = _load(PREREG)
    assert card["card_id"] == "CARD-PIPE7-JOINT-TERMINAL-ASSIGNMENT"
    assert card["status"] == "DECIDED_REJECT_INSTRUMENTATION_NO_CERTIFICATE_AND_RUNTIME"
    assert card["class"] == "PRODUCTION_CANDIDATE"
    assert card["submission_capable"] is True
    for field in (
        "distance_to_upload", "problem_ids", "hypothesis", "controls",
        "unique_behavioral_change", "algorithm", "data", "metrics", "gates",
        "budgets", "stop_conditions", "deliverables",
    ):
        assert card[field]


def test_complete_pipe7_parent_is_frozen_and_mandatory():
    card = _load(PREREG)
    parent = card["controls"]["mechanism_control"]
    assert _sha256(ROOT / parent["source"]) == parent["source_sha256"]
    mandatory = card["controls"]["promotion_controls"]["mandatory_pipe7"]
    assert mandatory["source_sha256"] == parent["source_sha256"]
    assert mandatory["submission_id"] == 56280528
    assert "complete wrapper-composed" in parent["role"]


def test_one_structural_joint_assignment_not_a_parameter_grid():
    card = _load(PREREG)
    algorithm = card["algorithm"]
    assert algorithm["candidate_count"] == 1
    assert algorithm["production_continuation_always_present"] is True
    assert algorithm["window"].startswith("planning occurs only at pinned-engine step 712")
    assert "No fixed Q, horizon, threshold" in algorithm["not_a_grid"]
    assert "Candidate zero is the complete Pipe7 terminal schedule" in algorithm["candidate_generation"]
    assert "per-product sold units componentwise >= baseline" in algorithm["certificate"]


def test_registered_blocks_are_fresh_disjoint_and_match_card():
    card = _load(PREREG)
    registry_doc = _load(REGISTRY)
    registry = registry_doc["reserved_future_blocks"]["pipe7_joint_terminal_assignment"]
    names = (
        "instrumentation_seeds", "stage_p_train_seeds", "stage_p_validation_seeds",
        "stage_s_holdout_seeds", "pipe7_promotion_h2h_seeds",
    )
    seen = set()
    for name in names:
        values = card["data"][name]
        assert values == list(range(values[0], values[-1] + 1))
        assert not seen.intersection(values)
        seen.update(values)
    assert min(seen) == 5644
    assert max(seen) == 5687
    assert registry["instrumentation"] == {"lo": 5644, "hi": 5647, "consumed": True}
    assert registry["pipe7_promotion_h2h"] == {
        "lo": 5672, "hi": 5687, "sealed_unread": True, "closed": True}
    assert "5644-5687" in registry_doc["do_not_reuse"]


def test_heterogeneous_fixture_hashes_match():
    card = _load(PREREG)
    for opponent in card["data"]["heterogeneous_opponents"].values():
        assert _sha256(ROOT / opponent["path"]) == opponent["source_sha256"]
