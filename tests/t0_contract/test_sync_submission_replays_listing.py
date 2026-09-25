"""``--list-only`` must answer the episode-count question without touching disk.

Upload discipline item 9 asks for public episode counts and self-play exclusion after
an upload. ``tools/sync_submission_replays.py`` can read the API's episode window in a
few seconds; pulling the ~22-32 MB raw replays that same check would need for self-play
is not what discipline asks for. This test pins both halves: the numbers the summary
prints, and the fact that the mode reaches no downloader and writes no file.
"""
import json

import pytest

from tools import sync_submission_replays as sync


def episode(episode_id, end_time, kind="PUBLIC", state="COMPLETED"):
    return {
        "createTime": end_time,
        "endTime": end_time,
        "id": str(episode_id),
        "state": f"EpisodeState.{state}",
        "type": f"EpisodeType.EPISODE_TYPE_{kind}",
    }


# Three episodes over exactly one hour, two of them public: the numbers a reader
# needs for "is this converged yet" are fixed points, not approximations.
WINDOW = [
    episode(101, "2026-09-22 17:16:23.000000", "VALIDATION"),
    episode(102, "2026-09-22 18:16:23.000000"),
    episode(103, "2026-09-22 18:16:23.500000"),
]


def test_summary_counts_types_states_and_rate():
    summary = sync.episode_window_summary("56470272", WINDOW)
    assert summary["submission_id"] == 56470272
    assert summary["kind"] == "kaggle_episode_window_listing"
    assert summary["episodes_in_window"] == 3
    assert summary["types"] == {"EPISODE_TYPE_PUBLIC": 2, "EPISODE_TYPE_VALIDATION": 1}
    assert summary["states"] == {"COMPLETED": 3}
    assert summary["first_episode_end_utc"] == "2026-09-22T17:16:23Z"
    assert summary["last_episode_end_utc"] == "2026-09-22T18:16:23.500000Z"
    assert summary["window_hours"] == 1.0
    assert summary["public_episodes_per_hour"] == 2.0


def test_summary_refuses_a_rate_from_a_single_episode():
    """One episode spans zero hours; an infinite or divided-by-zero rate would be a lie."""
    summary = sync.episode_window_summary(1, [episode(7, "2026-09-22 18:00:00.000000")])
    assert summary["window_hours"] == 0.0
    assert summary["public_episodes_per_hour"] is None


def test_summary_of_an_empty_window_says_so_rather_than_crashing():
    summary = sync.episode_window_summary(1, [])
    assert summary["episodes_in_window"] == 0
    assert summary["types"] == {}
    assert summary["first_episode_end_utc"] is None
    assert summary["window_hours"] == 0.0
    assert summary["public_episodes_per_hour"] is None


def test_a_still_running_episode_is_counted_but_not_used_as_the_span_end():
    """``endTime`` is absent until an episode finishes; the raw row is still an episode."""
    running = episode(201, "2026-09-22 19:00:00.000000", state="PROCESSING")
    running["endTime"] = ""
    summary = sync.episode_window_summary(1, [WINDOW[1], running])
    assert summary["episodes_in_window"] == 2
    assert summary["types"] == {"EPISODE_TYPE_PUBLIC": 2}
    assert summary["states"] == {"COMPLETED": 1, "PROCESSING": 1}
    # A single parseable end time spans zero hours, so no rate is claimed.
    assert summary["last_episode_end_utc"] == "2026-09-22T18:16:23Z"
    assert summary["window_hours"] == 0.0
    assert summary["public_episodes_per_hour"] is None


def test_summary_declares_self_play_exclusion_unanswered():
    """The endpoint names no teams. A record that looks like a check would be worse than none."""
    summary = sync.episode_window_summary(1, WINDOW)
    assert summary["self_play_excluded"] is None
    assert "team" in summary["self_play_note"]


def test_list_only_returns_before_the_downloader_and_writes_nothing(
        tmp_path, monkeypatch, capsys):
    replay_root = tmp_path / "replay"
    catalog_root = tmp_path / "catalog"

    def forbidden(*args, **kwargs):
        raise AssertionError("list-only must not reach the download/catalog path")

    monkeypatch.setattr(sync, "run_cli", forbidden)
    monkeypatch.setattr(sync, "manifest", forbidden)
    monkeypatch.setattr(sync, "write_manifest", forbidden)
    monkeypatch.setattr(sync, "episode_listing", lambda submission_id: list(WINDOW))
    monkeypatch.setattr(
        "sys.argv", ["sync_submission_replays.py", "56470272", "--list-only",
                     "--replay-root", str(replay_root),
                     "--catalog-root", str(catalog_root)])

    assert sync.main() == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["public_episodes_per_hour"] == 2.0
    assert not replay_root.exists()
    assert not catalog_root.exists()


def test_the_full_sync_path_still_downloads_and_writes(tmp_path, monkeypatch):
    """Guards against a --list-only early return that swallows the ordinary mode."""
    calls = []
    destination = tmp_path / "replay" / "submissions" / "56470272" / "episodes"

    def fake_run_cli(*args):
        calls.append(tuple(args))
        return ""

    monkeypatch.setattr(sync, "run_cli", fake_run_cli)
    monkeypatch.setattr(sync, "episode_listing", lambda submission_id: list(WINDOW))
    monkeypatch.setattr(sync, "submission_snapshot", lambda submission_id: {})
    monkeypatch.setattr(
        sync, "manifest",
        lambda *args, **kwargs: {"episodes": [], "summary": {}, "snapshot": {}})
    monkeypatch.setattr(sync, "require_listing_coverage", lambda document, listing: None)
    monkeypatch.setattr(sync, "write_manifest", forbidden_write)
    monkeypatch.setattr(
        "sys.argv", ["sync_submission_replays.py", "56470272",
                     "--replay-root", str(tmp_path / "replay"),
                     "--catalog-root", str(tmp_path / "catalog")])

    with pytest.raises(AssertionError, match="before it writes a manifest"):
        sync.main()
    for episode_id in (101, 102, 103):
        assert ("competitions", "replay", episode_id, "-p", str(destination)) in calls
    assert destination.is_dir()


def forbidden_write(document, output):
    raise AssertionError("stop the test before it writes a manifest")


def test_progress_line_is_flushed_so_a_long_sync_is_watchable(tmp_path, monkeypatch):
    """Redirected stdout is block-buffered, so an unflushed progress line means no progress.

    Measured 2026-09-23: 42 of 97 episodes had landed on disk while the sync's own log file was
    still 0 bytes, which makes a half-hour network job indistinguishable from a stall.
    """
    recorded = []
    real_print = print

    def recorder(*args, **kwargs):
        recorded.append((args, kwargs))
        real_print(*args, **kwargs)

    monkeypatch.setattr("builtins.print", recorder)
    monkeypatch.setattr(sync, "run_cli", lambda *args: "")
    monkeypatch.setattr(sync, "episode_listing", lambda submission_id: list(WINDOW))
    monkeypatch.setattr(sync, "submission_snapshot", lambda submission_id: {})
    monkeypatch.setattr(sync, "manifest",
                        lambda *args, **kwargs: {"episodes": [], "summary": {}, "snapshot": {}})
    monkeypatch.setattr(sync, "require_listing_coverage", lambda document, listing: None)
    monkeypatch.setattr(sync, "write_manifest", lambda document, output: None)
    monkeypatch.setattr(
        "sys.argv", ["sync_submission_replays.py", "56470272",
                     "--replay-root", str(tmp_path / "replay"),
                     "--catalog-root", str(tmp_path / "catalog")])

    sync.main()
    progress = [call for call in recorded
                if str(call[0][0]).startswith("download episode")]
    assert len(progress) == 3
    assert all(kwargs.get("flush") is True for _, kwargs in progress)
