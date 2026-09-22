import hashlib
import json
from pathlib import Path

from tools.h5_release_confirmation import cvar10


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/h5_sale_race_release_confirmation.json"
SEEDS = ROOT / "src/agent/experiments/prereg/seed_registry.json"


def test_h5_release_confirmation_is_frozen_and_upload_is_gated():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    assert doc["class"] == "PRODUCTION_CANDIDATE"
    assert doc["status"] == "DECIDED"
    assert doc["submission_capable"] is True
    assert doc["data"]["confirmation_seeds"] == list(range(5472, 5480))
    assert "Wilson95 lower bound > 0.5" in doc["gates"]["confirmation"]
    assert "submission_guard" in doc["gates"]["release"]
    assert "only after every prior gate passes" in doc["gates"]["upload"]


def test_frozen_candidate_bytes_and_seed_registry_match_preregistration():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    candidate = ROOT / doc["sources"]["candidate"]
    # The registered candidate_sha256 was read from one machine's working copy, whose lines end
    # CRLF. The committed file checked out fresh differs only in carriage returns, so the identity
    # this gate can actually re-establish is the line-ending-free one.
    canonical = candidate.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(canonical).hexdigest() == doc["sources"]["candidate_canonical_sha256"]
    registry = json.loads(SEEDS.read_text(encoding="utf-8"))
    allocation = registry["consumed_allocations"]["h5_sale_race_release_confirmation"]
    assert allocation["status"] == "DECIDED_UPLOADED_FAILED_PROMOTION_CONTROL"
    assert allocation["confirmation"] == {"lo": 5472, "hi": 5479, "consumed": True}


def test_confirmation_tail_metric_uses_worst_decile():
    assert cvar10(list(range(1, 21))) == 1.5
