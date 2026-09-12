import json
from pathlib import Path

from tools.audit_open_source import assert_external_evidence
from tools.operator_identity import (
    IDENTITY_PATH,
    current_team_name,
    is_our_team_name,
    load_operator_identity,
    team_name_aliases,
)
from tools.replay_io import team_seats


ROOT = Path(__file__).resolve().parents[2]


def test_operator_identity_has_provenance_and_stable_handles():
    doc = assert_external_evidence(
        json.loads(IDENTITY_PATH.read_text(encoding="utf-8")), IDENTITY_PATH
    )
    assert doc["kind"] == "operator_kaggle_identity"
    loaded = load_operator_identity()
    assert loaded["kaggle_username"] == "hoowoo"
    assert loaded["team_id"] == 16658365
    assert loaded["display_name"] == "CavaradØssi"
    assert current_team_name() == "OnlyFarms"
    aliases = team_name_aliases()
    assert aliases[0] == "OnlyFarms"
    assert "Hoo Woo" in aliases
    assert is_our_team_name("OnlyFarms")
    assert is_our_team_name("Hoo Woo")
    assert not is_our_team_name("kaggricodex")


def test_replay_seats_treat_former_team_name_as_ours():
    replay = {"info": {"TeamNames": ["Hoo Woo", "Opponent"]}}
    assert team_seats(replay, "OnlyFarms") == [0]
    replay2 = {"info": {"TeamNames": ["OnlyFarms", "Opponent"]}}
    assert team_seats(replay2, "Hoo Woo") == [0]


def test_governance_and_blueprint_point_at_identity_not_changelog():
    gov = (ROOT / "docs" / "REPLAY_GOVERNANCE.md").read_text(encoding="utf-8")
    blue = (ROOT / "docs" / "BLUEPRINT.md").read_text(encoding="utf-8")
    assert "operator-identity.json" in gov
    assert "OnlyFarms" in gov
    assert "operator-identity.json" in blue
    assert "CHANGELOG.md" in blue
    assert not (ROOT / "CHANGELOG.md").exists()
    assert not (ROOT / "docs" / "CHANGELOG.md").exists()
