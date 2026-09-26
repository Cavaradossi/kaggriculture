"""Contract tests for the label and feature capture of the large-label tape value model card.

None of these touch the engine: they pin the bookkeeping that decides whether a long run can be
trusted, because a 2,880-episode stage that silently loses or duplicates a cell is worse than no
measurement at all.
"""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "tape_value_label_capture", ROOT / "tools" / "tape_value_label_capture.py")
capture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture)


def write_ledger(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def test_the_grid_is_fourteen_arms_over_every_seed_and_both_seats():
    jobs = capture.plan_jobs(capture.ARM_NAMES, [960048, 960049], both_seats=True)
    assert len(capture.ARM_NAMES) == 14
    assert len(jobs) == 14 * 2 * 2
    assert {(job["seed"], job["seat"], job["arm"]) for job in jobs} == \
        {(seed, seat, arm) for seed in (960048, 960049)
         for seat in (0, 1) for arm in capture.ARM_NAMES}


def test_a_resume_replays_only_the_missing_cells(tmp_path):
    jobs = capture.plan_jobs(capture.ARM_NAMES, [960048, 960049], both_seats=True)
    ledger = write_ledger(tmp_path / "labels.jsonl", [
        {"arm": job["arm"], "seed": job["seed"], "seat": job["seat"], "cash": 1.0}
        for job in jobs[:5]])
    remaining = capture.pending_jobs(jobs, ledger)
    assert len(remaining) == len(jobs) - 5
    assert all(job not in remaining for job in jobs[:5])


def test_a_second_run_replacing_a_row_does_not_double_count(tmp_path):
    """A killed stage can re-run a cell; the ledger must keep one row per cell, not two."""
    rows = [{"arm": "base", "seed": 1, "seat": 0, "cash": 100.0},
            {"arm": "base", "seed": 1, "seat": 0, "cash": 100.0},
            {"arm": "plan0", "seed": 1, "seat": 0, "cash": 90.0}]
    ledger = write_ledger(tmp_path / "labels.jsonl", rows)
    table = capture.read_ledger(ledger)
    assert len(table) == 2
    assert table[("base", 1, 0)]["cash"] == 100.0


def test_a_cluster_without_both_seats_is_refused_not_averaged(tmp_path):
    ledger = write_ledger(tmp_path / "labels.jsonl", [
        {"arm": "base", "seed": 7, "seat": 0, "cash": 10.0},
        {"arm": "plan0", "seed": 7, "seat": 0, "cash": 12.0}])
    with pytest.raises(ValueError, match="seat"):
        capture.cluster_table(capture.read_ledger(ledger))


def test_a_row_that_crashed_cannot_enter_the_labels(tmp_path):
    ledger = write_ledger(tmp_path / "labels.jsonl", [
        {"arm": "base", "seed": 7, "seat": 0, "cash": 0.0, "crash": "ZeroDivisionError: boom"},
        {"arm": "base", "seed": 7, "seat": 1, "cash": 0.0, "crash": "ZeroDivisionError: boom"},
        {"arm": "plan0", "seed": 7, "seat": 0, "cash": 5.0},
        {"arm": "plan0", "seed": 7, "seat": 1, "cash": 5.0}])
    with pytest.raises(ValueError, match="crash"):
        capture.cluster_table(capture.read_ledger(ledger))


def test_a_status_that_is_not_DONE_cannot_enter_the_labels(tmp_path):
    """The engine turns a raising agent into an idle DONE-looking row; the statuses are strings."""
    ledger = write_ledger(tmp_path / "labels.jsonl", [
        {"arm": "base", "seed": 7, "seat": 0, "cash": 10.0, "statuses": ["TRUNCATED", "DONE"]},
        {"arm": "base", "seed": 7, "seat": 1, "cash": 10.0, "statuses": ["DONE", "DONE"]},
        {"arm": "plan0", "seed": 7, "seat": 0, "cash": 5.0},
        {"arm": "plan0", "seed": 7, "seat": 1, "cash": 5.0}])
    with pytest.raises(ValueError, match="non-DONE"):
        capture.cluster_table(capture.read_ledger(ledger))


def test_two_runs_agree_only_cell_by_cell():
    good = {("base", 1, 0): 10.0, ("base", 1, 1): 12.0}
    assert capture.two_run_determinism(good, dict(good))["pass"] is True
    moved = {("base", 1, 0): 10.0, ("base", 1, 1): 11.0}
    report = capture.two_run_determinism(good, moved)
    assert report["pass"] is False
    assert report["differing_cells"][0][0] == ["base", 1, 1]
    assert capture.two_run_determinism(good, {})["pass"] is False


def test_identity_against_stored_labels_must_be_to_the_cent():
    stored = {("base", 960000, 0): 134963.0, ("base", 960000, 1): 134963.0}
    replayed = {("base", 960000, 0): 134963.0, ("base", 960000, 1): 134962.999}
    report = capture.identity_report(stored, replayed)
    assert report["cells"] == 2
    assert report["exact_cells"] == 1
    assert report["pass"] is False
    assert capture.identity_report(stored, stored)["pass"] is True


def test_both_cut_points_are_required_and_a_missing_one_fails_closed():
    row = {"seed": 1, "seat": 0, "features": {"69": {"own_money": 1.0}}}
    with pytest.raises(ValueError, match="143"):
        capture.validate_feature_row(row)
    row["features"]["143"] = {"own_money": 2.0}
    assert capture.validate_feature_row(row)["seed"] == 1


def test_a_worker_can_report_its_own_peak_resident_size():
    """A known answer: this process certainly has one, so None means the call is broken, not small.

    Stage 0(d) of the card asks for peak memory per worker at the chosen worker count. Reporting
    None is honest but it is not measured, and the budget rule that raises the worker count only
    under 400 MB cannot be read from an unknown.
    """
    rss = capture.worker_peak_rss()
    assert rss is not None, "the platform call never answered"
    assert 1_000_000 < rss < 4_000_000_000, "a peak of %s bytes is not this interpreter" % rss
