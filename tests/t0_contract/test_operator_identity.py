"""Operator identity: unique IDs vs mutable display/team labels."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IDENTITY = ROOT / "replay_catalog" / "references" / "operator-identity.json"


def test_operator_identity_stable_ids_are_not_labels():
    doc = json.loads(IDENTITY.read_text(encoding="utf-8"))
    assert doc["kind"] == "operator_kaggle_identity"
    assert doc["captured_at"]
    assert doc["source"]
    assert doc["kaggle_username"] == "hoowoo"
    assert doc["team_id"] == 16658365
    assert doc["display_name"] == "CavaradØssi"
    assert doc["team_name"] == "OnlyFarms"
    assert "Hoo Woo" in doc["former_team_names"]
    assert "Hoo Woo" in doc["team_name_aliases"]
    assert doc["display_name"] not in doc["team_name_aliases"]
    assert doc["display_name"] not in doc["former_team_names"]


def test_display_name_is_not_a_team_alias():
    from tools.operator_identity import is_our_display_name, is_our_team_name, team_name_aliases

    assert is_our_team_name("OnlyFarms")
    assert is_our_team_name("Hoo Woo")
    assert not is_our_team_name("CavaradØssi")
    assert is_our_display_name("CavaradØssi")
    assert "CavaradØssi" not in team_name_aliases()
