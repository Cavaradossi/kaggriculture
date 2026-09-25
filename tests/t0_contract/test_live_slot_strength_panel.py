import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from tools.live_slot_strength_panel import CONVERGED_WINDOW, build_panel, submission_stats

CAPTURED = datetime(2026, 9, 25, 12, 0, tzinfo=timezone.utc)


def _episodes(outcomes, start_index=0):
    """Episode rows in the shape tools/submission_episode_snapshot.py writes them."""
    rows = []
    for offset, outcome in enumerate(outcomes):
        index = start_index + offset
        own, opponent = (1000, 900) if outcome == "W" else (1000, 1100) if outcome == "L" else (1000, 1000)
        rows.append({"episode_id": index, "episode_type": "public", "outcome": outcome,
                     "create_time": f"2026-09-{20 + index // 24:02d}T{index % 24:02d}:00:00+00:00",
                     "margin": own - opponent})
    return rows


def test_held_window_is_the_last_games_and_life_rate_is_the_whole_record():
    stats = submission_stats(_episodes(["W"] * 40 + ["L"] * 40), "2026-09-20 00:00:00", CAPTURED)
    assert stats["public_games"] == 80
    assert stats["win_rate_life"] == 0.5
    assert stats["held_games"] == CONVERGED_WINDOW
    assert stats["win_rate_held"] == 0.0
    assert stats["median_margin_held"] == -100


def test_draw_counts_half_and_unknown_outcomes_are_not_games():
    rows = _episodes(["W", "L", "D", "UNKNOWN"])
    stats = submission_stats(rows, "2026-09-20 00:00:00", CAPTURED)
    assert stats["public_games"] == 3
    assert stats["win_rate_held"] == (1.0 + 0.0 + 0.5) / 3


def test_panel_orders_by_held_rate_and_drops_records_without_enough_games():
    snapshot = {"submissions": {
        "100": {"rows": _episodes(["W"] * 30 + ["L"] * 30)},
        "200": {"rows": _episodes(["W"] * 40)},
        "300": {"rows": _episodes(["W"] * 4)},
    }}
    listed = {key: {"file_name": f"pkg-{key}.tar.gz", "uploaded_at": "2026-09-20 00:00:00",
                   "public_score": 2000.0 + int(key), "status": "COMPLETE"}
              for key in ("100", "200", "300")}
    registry = {"200": {"artifact_id": "ART-B", "package_source": "dist/pkg-200.tar.gz",
                        "restore_eligible": False, "artifact_status": "PENDING"}}
    dist = Path(tempfile.mkdtemp())
    (dist / "pkg-200.tar.gz").write_bytes(b"x")

    ranked = build_panel(snapshot, listed, registry, dist, CAPTURED, 12.0, CONVERGED_WINDOW)

    assert [row["submission_id"] for row in ranked] == ["200", "100"]
    assert ranked[0]["win_rate_held"] == 1.0
    assert ranked[0]["on_leaderboard_trajectory"] == "climbing"
    assert ranked[0]["artifact_id"] == "ART-B"
    assert ranked[0]["package_on_disk"] is True
    assert ranked[1]["win_rate_held"] == 0.25
    assert ranked[1]["on_leaderboard_trajectory"] == "falling"
    assert ranked[1]["package_on_disk"] is False
    assert ranked[1]["playing_now"] is False


def test_a_submission_that_just_played_reads_as_live_and_a_validation_game_is_not_counted():
    fresh = [{"episode_type": "public", "outcome": "W", "margin": 10,
              "create_time": "2026-09-25T11:30:00+00:00"}] * CONVERGED_WINDOW
    snapshot = {"submissions": {"400": {"rows": fresh + [{"episode_type": "validation", "outcome": "W",
                                                          "margin": 10,
                                                          "create_time": "2026-09-25T11:40:00+00:00"}]}}}
    listed = {"400": {"file_name": "pkg-400.tar.gz", "uploaded_at": "2026-09-25 09:00:00",
                      "public_score": None, "status": "COMPLETE"}}
    ranked = build_panel(snapshot, listed, {}, Path(tempfile.mkdtemp()), CAPTURED, 12.0, CONVERGED_WINDOW)
    assert ranked[0]["playing_now"] is True
    assert ranked[0]["hours_since_last_episode"] == 0.5
    assert ranked[0]["public_games"] == CONVERGED_WINDOW
    assert ranked[0]["on_leaderboard_trajectory"] == "climbing"


def test_the_held_flag_follows_a_tarball_stored_below_the_dist_directory(tmp_path):
    (tmp_path / "dist" / "refresh").mkdir(parents=True)
    (tmp_path / "dist" / "refresh" / "pkg.tar.gz").write_bytes(b"x")
    snapshot = {"submissions": {"600": {"rows": _episodes(["W"] * 40)}}}
    listed = {"600": {"file_name": "pkg.tar.gz", "uploaded_at": "2026-09-20 00:00:00",
                      "public_score": 2200.0, "status": "COMPLETE"}}
    registry = {"600": {"artifact_id": "ART-P", "package_source": "dist/refresh/pkg.tar.gz"}}
    ranked = build_panel(snapshot, listed, registry, tmp_path / "dist", CAPTURED, 12.0, CONVERGED_WINDOW)
    assert ranked[0]["package_on_disk"] is True


def test_document_written_by_the_tool_keeps_the_capture_time_of_its_snapshot(tmp_path):
    out = tmp_path / "panel.json"
    snapshot = {"captured_at": CAPTURED.isoformat(), "submissions": {"500": {"rows": _episodes(["W"] * 40)}}}
    listed = {"500": {"file_name": "pkg-500.tar.gz", "uploaded_at": "2026-09-20 00:00:00",
                      "public_score": 2100.0, "status": "COMPLETE"}}
    ranked = build_panel(snapshot, listed, {}, tmp_path, CAPTURED, 12.0, CONVERGED_WINDOW)
    out.write_text(json.dumps({"captured_at": snapshot["captured_at"], "ranked": ranked}), encoding="utf-8")
    assert json.loads(out.read_text(encoding="utf-8"))["captured_at"] == CAPTURED.isoformat()
