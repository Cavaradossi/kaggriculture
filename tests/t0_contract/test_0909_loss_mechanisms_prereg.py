"""Contract tests for CARD-0909-LOSS-MECHANISMS preregistration."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "0909_loss_mechanisms.json"
SEEDS = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"


def test_loss_mechanisms_prereg_is_diagnostic_not_search():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    assert doc["card"] == "CARD-0909-LOSS-MECHANISMS"
    assert doc["class"] == "DIAGNOSTIC"
    assert doc["submission_capable"] is False
    assert doc["search_authorized_on_this_card"] is False
    assert doc["adoption_threshold"] is None
    assert doc["closed_loop_replay"]["new_wilson_seeds"] is False
    assert doc["closed_loop_replay"]["seeds"] == "4412-4603"
    assert doc["option_draft_rule"]["max_options"] == 8
    assert doc["option_draft_rule"]["must_include_production_continuation"] is True
    assert doc["option_draft_rule"]["king_losses_annotation_only"] is True
    assert "seed_identity" in doc["forbidden_knobs"]
    assert "fill_49_plan0_worlds" in doc["forbidden_knobs"]


def test_loss_mechanisms_does_not_consume_unread_wilson():
    registry = json.loads(SEEDS.read_text(encoding="utf-8"))
    row = registry["consumed_allocations"]["loss_mechanisms"]
    assert row["replay_consumed_losses_only"]["new_wilson_seeds"] is False
    assert row["replay_consumed_losses_only"]["lo"] == 4412
    assert row["replay_consumed_losses_only"]["hi"] == 4603
    status = registry["consumed_allocations"]["reservation_status"]
    assert "4612-4803 unread" in status
    assert "4964-4971" in registry["do_not_reuse"]


def test_loss_mechanisms_module_does_not_import_root_main():
    tree = ast.parse((ROOT / "tools" / "loss_mechanisms.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "main" and not alias.name.startswith("main.")
                       for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert node.module != "main"
            assert not (node.module or "").startswith("main.")


def test_extract_closed_loop_losses_matches_prereg_counts():
    from tools.loss_mechanisms import extract_closed_loop_losses
    losses, counts = extract_closed_loop_losses()
    assert counts == {"tschinkel_losses": 2, "king_losses": 26}
    assert len(losses) == 28
    assert all(4412 <= row["seed"] <= 4603 for row in losses)
    assert {row["opponent_id"] for row in losses} <= {"tschinkel-router", "king-buy30"}


def test_option_draft_requires_public_losses_or_overlay():
    from tools.loss_mechanisms import build_option_draft
    ranked, draft, status = build_option_draft([], [], [])
    assert draft[0]["id"] == "production_continuation"
    assert status == "DECIDED_INCONCLUSIVE"
    assert len(draft) == 1


def test_loss_mechanisms_does_not_use_display_name_as_team():
    from tools.loss_mechanisms import _guess_team
    from tools.operator_identity import team_name_aliases

    replay = {"info": {"TeamNames": ["CavaradØssi", "OnlyFarms"]}}
    assert _guess_team(replay) == "OnlyFarms"
    assert "CavaradØssi" not in team_name_aliases()


def test_public_0909_filter_excludes_live_slots():
    from tools.loss_mechanisms import public_0909_games
    games = [
        {"submission_id": 56146840, "0909_lineage": True},
        {"submission_id": 56178485, "0909_lineage": False},
        {"submission_id": 56176853},
    ]
    kept = public_0909_games(games)
    assert [row["submission_id"] for row in kept] == [56146840]
