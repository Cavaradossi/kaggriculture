import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/v45_short_window_teacher_search.json"
CATALOG = ROOT / "replay_catalog/submissions/56266203.json"


def test_v45_short_window_teacher_card_is_bounded_and_non_uploading():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    assert doc["status"] == "DECIDED_REJECT_TEACHER_GATE_WITH_IMPLEMENTATION_LIMIT"
    assert doc["class"] == "DIAGNOSTIC"
    assert doc["submission_capable"] is False
    assert doc["scope"]["mechanism_control"]
    assert doc["scope"]["promotion_control"] is None
    assert doc["execution_contract"]["parent_always_retained"] is True
    assert doc["budget"]["maximum_games"] == 35
    assert len(doc["option_set"]) == 7
    assert doc["option_set"][0]["id"] == "source"
    assert doc["outcome"]["passing_options"] == []


def test_teacher_episode_raw_hashes_match_catalog():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    expected = doc["inputs"]["teacher_raw_sha256"]
    rows = {str(row["episode_id"]): row for row in catalog["episodes"]}
    assert set(expected) == {str(value) for value in doc["inputs"]["teacher_episode_ids"]}
    for episode_id, digest in expected.items():
        assert rows[episode_id]["sha256"] == digest
        raw = ROOT / "replay/submissions/56266203/episodes" / rows[episode_id]["raw_path"]
        if raw.exists():
            assert hashlib.sha256(raw.read_bytes()).hexdigest() == digest


def test_teacher_acceptance_is_not_a_promotion_claim():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    assert "mean delta >= 500" in doc["falsifiable_prediction"]
    assert "4 of 5" in doc["falsifiable_prediction"]
    assert "class=DIAGNOSTIC" in doc["gates"]["next"]
    assert "promotion-control H2H" in doc["gates"]["next"]
