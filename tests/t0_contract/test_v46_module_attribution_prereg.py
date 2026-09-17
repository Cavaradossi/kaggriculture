import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/v46_module_attribution.json"


def card():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_card_is_diagnostic_not_upload_authorization():
    data = card()
    assert data["class"] == "DIAGNOSTIC"
    assert data["status"] == "DECIDED_ACCEPT_DIAGNOSTIC_RACE_FAMILY_SIGNAL"
    assert data["submission_capable"] is False
    assert data["distance_to_upload"].startswith("none")
    assert "cannot authorize upload" in data["data"]["split_rules"]


def test_variants_are_single_declared_module_bypasses():
    variants = card()["variants"]
    assert set(variants) == {"v46_full", "v46_no_open", "v46_no_race", "v46_no_advance", "pipe7"}
    assert "_ADV_PARENT=_OPEN_PARENT" in variants["v46_no_open"]
    assert "_OPEN_PARENT=_RACE_PARENT" in variants["v46_no_race"]
    assert "_ADV_FROM=9999" in variants["v46_no_advance"]


def test_seed_block_is_fresh_and_excludes_prior_v46_blocks():
    data = card()["data"]
    assert data["diagnostic_seeds"] == list(range(6152, 6160))
    assert "6068-6083" in data["split_rules"]
    assert "6108-6151" in data["split_rules"]


def test_controls_include_pipe7_and_v46_public_caveat():
    data = card()
    assert data["controls"]["v46_full"]["source_sha256"] == "735c370383b70d3bf3aac792f2c147e0afc99166fc9f253ede10e8a030acedb6"
    assert data["controls"]["pipe7_repaired"]["artifact_id"] == "ART-OSS-PIPE7-REPAIRED-ISOLATED"
    assert "publicScore 1675.5" in data["hypothesis"]["observation"]
