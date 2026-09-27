"""Contract tests for tools/live_slot_panel_drift.py.

The point of this instrument is to be falsifiable about its own favourite story: "a stopped package's
public reading freezes". So the idle-movement detector is tested with a case that must trigger it.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools import live_slot_panel_drift as drift_tool  # noqa: E402


def reading(submission_id, score, games, held, playing=False):
    return {"submission_id": str(submission_id), "label": f"sub-{submission_id}",
            "public_score_now": score, "public_games": games, "win_rate_held": held,
            "playing_now": playing}


def panel(*rows, kind="live_slot_strength_panel", captured_at="2026-09-25T12:02:00+00:00", source="python x"):
    return {"kind": kind, "captured_at": captured_at, "source": source, "ranked": [dict(row) for row in rows]}


def test_differences_are_taken_per_package_and_both_ways():
    early = drift_tool.index(panel(reading(1, 2500.0, 100, 0.5), reading(2, 2100.0, 200, 0.3)))
    late = drift_tool.index(panel(reading(1, 2500.0, 100, 0.5),
                                  reading(2, 2061.9, 208, 0.2375, playing=True)))
    report = drift_tool.drift(early, late)
    rows = {row["submission_id"]: row for row in report["rows"]}
    assert rows[2]["score_change"] == -38.1 and rows[2]["games_added"] == 8
    assert rows[2]["win_rate_held_change"] == pytest.approx(-0.0625)
    assert rows[1]["score_change"] == 0.0 and rows[1]["still_earning_games"] is False
    assert report["packages_still_earning_games"] == 1
    assert report["idle_packages_that_moved"] == []
    assert "hours_between_readings" not in report, \
        "the gap belongs to the caller; a placeholder here silently overwrites the real value"


def test_a_stopped_package_that_still_moves_is_reported_instead_of_blamed_on_play():
    early = drift_tool.index(panel(reading(7, 2500.0, 140, 0.4)))
    late = drift_tool.index(panel(reading(7, 2525.0, 140, 0.4)))
    report = drift_tool.drift(early, late)
    assert [row["submission_id"] for row in report["idle_packages_that_moved"]] == [7]
    assert report["packages_with_a_score_change"] == 1


def test_readings_that_share_no_package_have_no_series_to_offer():
    early = drift_tool.index(panel(reading(1, 100.0, 10, 0.5)))
    late = drift_tool.index(panel(reading(2, 100.0, 10, 0.5)))
    with pytest.raises(SystemExit, match="share no submissions"):
        drift_tool.drift(early, late)


def test_an_input_that_is_not_a_dated_panel_artifact_is_refused(tmp_path):
    good = tmp_path / "good.json"
    good.write_text(json.dumps(panel(reading(1, 1.0, 1, 0.5))), encoding="utf-8")
    assert drift_tool.read_panel(good)["kind"] == "live_slot_strength_panel"

    other = tmp_path / "other.json"
    other.write_text(json.dumps(panel(reading(1, 1.0, 1, 0.5), kind="something_else")), encoding="utf-8")
    with pytest.raises(ValueError, match="not a live_slot_strength_panel"):
        drift_tool.read_panel(other)

    undated = tmp_path / "undated.json"
    undated.write_text(json.dumps(panel(reading(1, 1.0, 1, 0.5), captured_at="")), encoding="utf-8")
    with pytest.raises(ValueError, match="captured_at"):
        drift_tool.read_panel(undated)

