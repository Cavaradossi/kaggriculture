"""The provenance gate must pass on the shipped catalog and must fail on each way it could rot.

Mirror of the `test_boundary_scan.py` idiom: assert the real tree is clean, then prove the gate is
not vacuous by breaking one property at a time. Everything below runs against a temporary catalog,
so no committed evidence file is ever rewritten.
"""
import json
from pathlib import Path

import pytest

import tools.provenance_gate as gate

COMPLETE = {"captured_at": "2026-09-22T00:00:00+00:00",
            "source": "kaggle competitions submissions kaggriculture --csv",
            "kind": "submission_status_observation", "rows": [1, 2, 3]}


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    """A tiny references/ tree plus the list that describes it."""
    references = tmp_path / "replay_catalog" / "references"
    references.mkdir(parents=True)
    list_path = tmp_path / "replay_catalog" / "external-evidence.json"
    monkeypatch.setattr(gate, "REFERENCES", references)
    monkeypatch.setattr(gate, "LIST_PATH", list_path)
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    return references, list_path


def _write(references, name, payload):
    (references / name).write_text(json.dumps(payload), encoding="utf-8")


def _declare(list_path, rows):
    list_path.write_text(json.dumps({"schema_version": 1, "evidence": rows}), encoding="utf-8")


def _row(name, citable, **extra):
    row = {"path": "replay_catalog/references/%s" % name, "citable": citable}
    row.update(extra)
    return row


def test_shipped_catalog_passes_the_gate():
    """Real bytes: every citable row really carries captured_at + source + kind."""
    assert gate.check() == []


def test_declared_citable_row_whose_file_lost_a_field_is_a_violation(catalog):
    references, list_path = catalog
    _write(references, "leaderboard-x.json", {k: v for k, v in COMPLETE.items() if k != "source"})
    _declare(list_path, [_row("leaderboard-x.json", True)])
    problems = gate.check()
    assert len(problems) == 1
    assert "leaderboard-x.json" in problems[0] and "source" in problems[0]


def test_new_external_capture_missing_from_the_list_is_a_violation(catalog):
    references, list_path = catalog
    _write(references, "top-live-2026-09-30.json", COMPLETE)
    _declare(list_path, [])
    problems = gate.check()
    assert any("not declared" in p for p in problems), problems


def test_uncitable_row_must_explain_itself(catalog):
    references, list_path = catalog
    broken = {k: v for k, v in COMPLETE.items() if k != "kind"}
    _write(references, "frozen-pool.json", broken)
    _declare(list_path, [_row("frozen-pool.json", False)])
    problems = gate.check()
    assert any("why_not_citable" in p for p in problems), problems


def test_disclaimer_is_dropped_once_the_file_is_repaired(catalog):
    """An uncitable label on a now-complete file hides evidence that could be cited properly."""
    references, list_path = catalog
    _write(references, "top-live-2026-09-12.json", COMPLETE)
    _declare(list_path, [_row("top-live-2026-09-12.json", False,
                              missing_fields=["source"], why_not_citable="stale claim")])
    assert any("now satisfies" in p for p in gate.check())


def test_declaration_for_a_deleted_file_is_a_violation(catalog):
    references, list_path = catalog
    _declare(list_path, [_row("oss-captures-gone.json", True)])
    assert any("no longer exists" in p for p in gate.check())


def test_missing_list_fails_closed(catalog):
    references, list_path = catalog
    assert any("is missing" in p for p in gate.check())


def test_internal_splits_are_not_treated_as_external_evidence(catalog):
    references, list_path = catalog
    _write(references, "opponent-supply-pressure-001-train.json", {"rows": []})
    _write(references, "top1-cap2-screen.json", {"rows": []})
    _declare(list_path, [])
    assert gate.check() == [], "our own bands are not rule-1 external evidence"


def test_a_capture_outside_the_prefix_list_is_still_required_to_be_declared(catalog):
    """Naming is not a way to opt out: the file carrying the triple is the signal."""
    references, list_path = catalog
    _write(references, "live_slot_strength_panel_2026-09-30.json", COMPLETE)
    _declare(list_path, [])
    problems = gate.check()
    assert any("live_slot_strength_panel" in p and "not declared" in p for p in problems), problems


def test_a_reviewer_may_declare_a_complete_file_not_evidence_but_must_say_why(catalog):
    references, list_path = catalog
    _write(references, "operator-identity.json", COMPLETE)
    _declare(list_path, [_row("operator-identity.json", False,
                              not_evidence_reason="our own team identity, not an external observation")])
    assert gate.check() == []
    _declare(list_path, [_row("operator-identity.json", False, not_evidence_reason="   ")])
    assert any("empty not_evidence_reason" in p for p in gate.check())


def test_seeding_preserves_a_reviewers_not_evidence_judgement(catalog):
    """--seed runs after adding a capture, so it must not quietly re-declare what a reviewer excluded."""
    references, list_path = catalog
    _write(references, "operator-identity.json", COMPLETE)
    _declare(list_path, [_row("operator-identity.json", False,
                              not_evidence_reason="our own identity, not an external observation")])
    seeded = {Path(r["path"]).name: r for r in gate.build_list()["evidence"]}
    assert seeded["operator-identity.json"]["citable"] is False
    assert "not an external observation" in seeded["operator-identity.json"]["not_evidence_reason"]


def test_seed_output_round_trips_through_the_gate(catalog):
    references, list_path = catalog
    _write(references, "leaderboard-2026-09-30.json", COMPLETE)
    _write(references, "oss-captures-2026-09-30.json", {k: v for k, v in COMPLETE.items()
                                                       if k != "captured_at"})
    seeded = gate.build_list()
    list_path.write_text(json.dumps(seeded), encoding="utf-8")
    assert gate.check() == []
    rows = {Path(r["path"]).name: r for r in seeded["evidence"]}
    assert rows["leaderboard-2026-09-30.json"]["citable"] is True
    assert rows["oss-captures-2026-09-30.json"]["citable"] is False
    assert rows["oss-captures-2026-09-30.json"]["missing_fields"] == ["captured_at"]
