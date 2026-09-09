from pathlib import Path

from tools.audit_open_source import assert_external_evidence
import json

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ROOT / "replay_catalog" / "references" / "oss-families.json"
CENSUS = ROOT / "replay_catalog" / "references" / "top-tape-census-2026-09-08.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_oss_families_has_required_provenance_and_shopforge_members():
    doc = assert_external_evidence(_load(FAMILIES), FAMILIES)
    assert doc["kind"] == "oss_family_fingerprint"
    shopforge = next(f for f in doc["families"] if f["family_id"] == "tape-shopforge-yarn144-egg648")
    assert shopforge["land2"] == {"day": 6, "hour": 6, "step": 150}
    overlays = {m["source"]: m["overlay"] for m in shopforge["members"]}
    assert overlays["flexonafft/kaggriculture-farm-signal-engine"] == "none"
    assert overlays["aurax7/kaggriculture-reactive-router"] == "repair"
    assert len(shopforge["tape_sha256"]) == 4


def test_top_tape_census_keys_rows_by_submission_not_as_current_board():
    doc = assert_external_evidence(_load(CENSUS), CENSUS)
    assert doc["kind"] == "public_tape_census"
    assert doc["captured_at"].startswith("2026-09-08T23:14:26")
    assert doc["n_rows"] == 100
    assert len(doc["rows"]) == 100
    spataro = next(r for r in doc["rows"] if r["submission_id"] == 56089825)
    assert spataro["family_id"] == "not_walk_tape"
    assert spataro["rank_score_role"] == "magnitude_only_not_current_board"
    assert all(r.get("submission_id") for r in doc["rows"])
