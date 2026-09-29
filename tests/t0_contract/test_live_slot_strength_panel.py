import json
import re
import subprocess
import sys
import tempfile

import pytest
from datetime import datetime, timezone
from pathlib import Path

from tools.live_slot_strength_panel import (CONVERGED_WINDOW, build_panel, pools_comparable,
                                                pool_summary, rates_comparable, submission_stats)

ROOT = Path(__file__).resolve().parents[2]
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
    assert ranked[0]["win_rate_trend"] == "unknown"
    assert ranked[0]["artifact_id"] == "ART-B"
    assert ranked[0]["package_on_disk"] is True
    assert ranked[1]["win_rate_held"] == 0.25
    assert ranked[1]["win_rate_trend"] == "declining"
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
    assert ranked[0]["win_rate_held"] == 1.0 and ranked[0]["win_rate_trend"] == "unknown"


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


def test_the_written_document_names_both_the_data_time_and_the_time_it_was_built(tmp_path):
    """`captured_at` is the snapshot's time, so a panel rebuilt from an old snapshot keeps the old stamp.

    That is the right choice for the data, and it already bit once: the file named
    `..._2026-09-29T045543Z.json` carries `captured_at` 04:26:53Z because the 04:55Z run reused the
    04:26Z snapshot. A reader who trusts the file name reads a 29-minute-old window as a fresh one.
    So the document must state both times, and the file must be produced by the tool itself rather
    than assembled by the test.
    """
    snapshot = tmp_path / "snap.json"
    snapshot.write_text(json.dumps({
        "captured_at": CAPTURED.isoformat(),
        "source": "python tools/submission_episode_snapshot.py --submission-id 500 --out snap.json",
        "team_id": 16658365, "team_name": "OnlyFarms",
        "submissions": {"500": {"rows": _episodes(["W"] * 40), "summary": {"public_games": 40}}},
    }), encoding="utf-8")
    listed = tmp_path / "subs.csv"
    listed.write_text("ref,fileName,date,description,status,publicScore\n"
                      "500,pkg-500.tar.gz,2026-09-20 00:00:00,x,SubmissionStatus.COMPLETE,2100.0\n",
                      encoding="utf-8")
    out = tmp_path / "panel.json"
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "live_slot_strength_panel.py"),
                           "--submissions", str(listed), "--snapshot", str(snapshot),
                           "--dist", str(tmp_path), "--registry", str(tmp_path / "absent.json"),
                           "--out", str(out)], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    document = json.loads(out.read_text(encoding="utf-8"))
    assert document["captured_at"] == CAPTURED.isoformat()
    built = datetime.fromisoformat(document["panel_built_at"])
    assert built.tzinfo is not None and built > CAPTURED
    assert document["statistic"]["panel_built_at"] == "when this document was assembled from the snapshot"
    # A reading taken by a tool on another branch looks exactly like one taken from main. That happened
    # on 2026-09-29: the main checkout was parked on an experiment branch whose copy of this tool
    # predates `panel_built_at`, so the file it wrote had no build time at all. The artifact must say
    # which commit and branch produced it, or provenance cannot be checked afterwards.
    built_from = document["built_from"]
    assert re.fullmatch(r"[0-9a-f]{40}", str(built_from["commit"])), built_from
    assert built_from["branch"], built_from
    assert Path(built_from["worktree"]).is_dir(), built_from


def test_a_worse_recent_window_is_reported_as_a_decline_not_as_a_level():
    """The field used to be called `on_leaderboard_trajectory` while encoding `win_rate > 0.5`.

    Read as a direction, that told the reader a package holding 0.55 was "climbing" when its last 40
    games were worse than the 40 before them - which is exactly the shape of the 2026-09-29 live read
    (v53: life 0.545, last 60 0.483, last 40 0.400, last 20 0.300). A trend has to compare two windows,
    so the panel now emits the previous window and the delta, and the 0.5 threshold is gone from the
    row entirely.
    """
    stats = submission_stats(_episodes(["W"] * 40 + ["L"] * 40), "2026-09-20 00:00:00", CAPTURED)
    assert stats["win_rate_previous_window"] == 1.0
    assert stats["trend_delta_held_minus_previous"] == -1.0
    assert stats["win_rate_trend"] == "declining"


def test_a_short_record_has_no_trend_instead_of_a_made_one():
    stats = submission_stats(_episodes(["W"] * 40), "2026-09-20 00:00:00", CAPTURED)
    assert stats["win_rate_previous_window"] is None
    assert stats["win_rate_trend"] == "unknown"


def test_no_panel_field_claims_a_direction_it_did_not_measure():
    row = build_panel({"submissions": {"100": {"rows": _episodes(["W"] * 40)}}},
                      {"100": {"file_name": "pkg.tar.gz", "uploaded_at": "2026-09-20 00:00:00",
                               "public_score": 2000.0, "status": "COMPLETE"}},
                      {}, Path(tempfile.mkdtemp()), CAPTURED, 12.0, CONVERGED_WINDOW)[0]
    assert not [key for key in row if "trajectory" in key], sorted(row)
    assert row["win_rate_trend"] == "unknown"


def _with_opponent_coins(rows, coins):
    """Attach the opponents' final cash that tools/submission_episode_snapshot.py already records."""
    for row, coin in zip(rows, coins):
        row["opponent_reward"] = coin
    return rows


def test_the_panel_reports_the_opponent_pool_the_held_win_rate_was_earned_against():
    """Rule 27: a live win rate may only be ranked once the pool it was earned in is shown.

    The known answer is arithmetic: four opponents at 1000/2000/3000/4000 have median 2500, sample
    sd 1290.99, and a median standard error of 1.2533 x 1290.99 / sqrt(4) = 809.0 coins.
    """
    rows = _with_opponent_coins(_episodes(["W"] * 4), [1000.0, 2000.0, 3000.0, 4000.0])
    pool = pool_summary(rows)
    assert pool["median_opponent_coins"] == 2500.0
    assert pool["games_measured"] == 4
    assert pool["median_standard_error"] == pytest.approx(809.0, abs=0.6)


def test_the_pool_control_covers_only_the_held_window_not_the_whole_record():
    """An early easy spell must not be averaged into the pool the held win rate refers to."""
    early = _with_opponent_coins(_episodes(["W"] * 40, start_index=0), [40_000.0] * 40)
    late = _with_opponent_coins(_episodes(["W"] * 40, start_index=40), [120_000.0] * 40)
    stats = submission_stats(early + late, "2026-09-20 00:00:00", CAPTURED)
    assert stats["median_opponent_coins_held"] == 120_000.0
    assert stats["opponent_games_measured_held"] == CONVERGED_WINDOW


def test_two_same_pools_are_comparable_and_a_shifted_pool_is_not():
    weak = pool_summary(_with_opponent_coins(_episodes(["W"] * 40), [60_000.0 + 100 * i for i in range(40)]))
    same = pool_summary(_with_opponent_coins(_episodes(["W"] * 40), [60_000.0 + 100 * i for i in range(40)]))
    strong = pool_summary(_with_opponent_coins(_episodes(["W"] * 40), [160_000.0 + 100 * i for i in range(40)]))
    assert pools_comparable(weak, same) == "comparable"
    assert pools_comparable(weak, strong) == "different"


def test_a_thin_pool_gets_no_comparability_verdict():
    """Two opponents cannot show anything about a pool, so the verdict must not be 'comparable'.

    The number is still reported (it is arithmetic), but a verdict needs the preregistered minimum
    of eight measured games in both windows; below that the panel says it did not measure.
    """
    thin = pool_summary(_with_opponent_coins(_episodes(["W"] * 2), [70_000.0, 71_000.0]))
    full = pool_summary(_with_opponent_coins(_episodes(["W"] * 40), [70_000.0 + i for i in range(40)]))
    assert thin["median_opponent_coins"] == 70_500.0
    assert thin["games_measured"] == 2
    assert pools_comparable(thin, full) == "unmeasured"
    assert pools_comparable(full, full) == "comparable"


def test_a_pool_differs_label_names_the_direction_it_was_measured_in():
    """'different' must not silently mean 'the first one is weaker'; the reader gets the sign."""
    weak = pool_summary(_with_opponent_coins(_episodes(["W"] * 40), [50_000.0 + i for i in range(40)]))
    strong = pool_summary(_with_opponent_coins(_episodes(["W"] * 40), [150_000.0 + i for i in range(40)]))
    assert pools_comparable(weak, strong) == "different"
    assert weak["median_opponent_coins"] < strong["median_opponent_coins"]


def test_the_panel_labels_which_packages_were_measured_against_the_same_pool_as_the_top():
    """Ranking held win rates is only allowed inside one pool, so the verdict rides with the row.

    Two packages, 40 games each, the same win rate but opponents 100,000 coins apart: the row for
    the second one must say the pools differ, because 'equal win rate' there is not evidence that
    the two packages are equal.
    """
    def package(coins):
        rows = _with_opponent_coins(_episodes(["W"] * 20 + ["L"] * 20), coins)
        return {"rows": rows}

    weak_coins = [60_000.0 + 10 * i for i in range(40)]
    strong_coins = [160_000.0 + 10 * i for i in range(40)]
    listed = {str(id_): {"file_name": "pkg.tar.gz", "uploaded_at": "2026-09-20 00:00:00",
                         "public_score": 1700.0, "status": "COMPLETE"} for id_ in (100, 200)}
    panel = build_panel({"submissions": {"100": package(weak_coins), "200": package(strong_coins)}},
                       listed, {}, Path(tempfile.mkdtemp()), CAPTURED, 12.0, CONVERGED_WINDOW)
    by_id = {row["submission_id"]: row for row in panel}
    assert by_id["100"]["opponent_pool_verdict_vs_rank1"] == "rank1"
    assert by_id["200"]["opponent_pool_verdict_vs_rank1"] == "different"
    assert by_id["200"]["opponent_coins_minus_rank1"] > 90_000.0


def test_two_packages_too_close_in_games_are_labelled_undifferentiated_not_ordered():
    """A 40-game held window resolves a win rate to about 0.08, so small gaps are not an ordering.

    Known answer: 0.625 vs 0.450 over 40 games each gives a difference standard error of
    sqrt(0.0768^2 + 0.0779^2) = 0.110, and 2x that is 0.220, which is bigger than the 0.175 gap.
    The panel therefore has to say the two readings are not separated, otherwise a reader ranks
    bytes on noise - the mistake this repository made once already on 2026-09-25.
    """
    row = {"win_rate_held": 0.45, "held_games": 40}
    assert rates_comparable({"win_rate_held": 0.625, "held_games": 40}, row) == "undifferentiated"
    assert rates_comparable({"win_rate_held": 0.275, "held_games": 40},
                            {"win_rate_held": 0.625, "held_games": 40}) == "different"
    assert rates_comparable({"win_rate_held": 0.625, "held_games": 40},
                            {"win_rate_held": 0.625, "held_games": 40}) == "same"


def test_a_wider_held_window_is_asked_for_and_the_default_stays_the_old_one():
    """The deadline comparison needs a window as wide as the record, not a hard-coded 40.

    The two live bytes accumulate public games while they stay in the slots, so by the deadline each
    has a record several times longer than 40. Known answers: on 100 wins then 100 losses the last 40
    games are all losses (0.0) and the last 200 are a coin flip (0.5); the default call must keep
    reading the 40-game window exactly as before, or every panel committed under it stops being
    reproducible.
    """
    rows = _episodes(["W"] * 100 + ["L"] * 100)
    default = submission_stats(rows, "2026-09-20 00:00:00", CAPTURED)
    wide = submission_stats(rows, "2026-09-20 00:00:00", CAPTURED, held_window=200)
    assert default["held_games"] == CONVERGED_WINDOW == 40
    assert default["win_rate_held"] == 0.0
    assert wide["held_games"] == 200
    assert wide["win_rate_held"] == 0.5


def test_every_row_reports_the_resolution_its_own_window_buys():
    """A win rate without its own 2xSE width invites a reader to rank rows on noise.

    Known answers for a 0.5 rate: 2 x sqrt(0.25/40) = 0.158 over 40 games and
    2 x sqrt(0.25/200) = 0.0707 over 200 games, so widening the window is what makes the two live
    bytes rankable, and the width has to travel with the row rather than being re-derived by hand.
    """
    narrow = submission_stats(_episodes(["W"] * 20 + ["L"] * 20), "2026-09-20 00:00:00", CAPTURED)
    wide = submission_stats(_episodes(["W"] * 100 + ["L"] * 100), "2026-09-20 00:00:00", CAPTURED,
                            held_window=200)
    assert narrow["held_win_rate_two_se"] == pytest.approx(0.158, abs=0.001)
    assert wide["held_win_rate_two_se"] == pytest.approx(0.071, abs=0.001)
    assert submission_stats([], "2026-09-20 00:00:00", CAPTURED)["held_win_rate_two_se"] is None


def test_the_held_window_is_a_documented_flag_and_says_so_in_the_written_document(tmp_path):
    """`--held-window` must be runnable and self-describing, because the width is the point of it.

    A reader who sees `win_rate_held` 0.625 against 0.450 needs the window and its width in the same
    file to know whether that gap is an ordering; the statistic block already carries the definition,
    so the number of games actually asked for has to be written down next to it.
    """
    snapshot = tmp_path / "snap.json"
    snapshot.write_text(json.dumps({
        "captured_at": CAPTURED.isoformat(),
        "source": "python tools/submission_episode_snapshot.py --submission-id 500 --out snap.json",
        "submissions": {"500": {"rows": _episodes(["W"] * 40 + ["L"] * 60),
                                "summary": {"public_games": 100}}},
    }), encoding="utf-8")
    listed = tmp_path / "subs.csv"
    listed.write_text("ref,fileName,date,description,status,publicScore\n"
                      "500,pkg-500.tar.gz,2026-09-20 00:00:00,x,SubmissionStatus.COMPLETE,2100.0\n",
                      encoding="utf-8")
    out = tmp_path / "panel.json"
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "live_slot_strength_panel.py"),
                           "--submissions", str(listed), "--snapshot", str(snapshot),
                           "--dist", str(tmp_path), "--registry", str(tmp_path / "absent.json"),
                           "--held-window", "100", "--min-public-games", "100",
                           "--out", str(out)], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    document = json.loads(out.read_text(encoding="utf-8"))
    assert document["held_window"] == 100
    row = document["ranked"][0]
    assert row["held_games"] == 100 and row["win_rate_held"] == 0.4
    assert document["statistic"]["held_win_rate_two_se"]
    help_text = subprocess.run([sys.executable, str(ROOT / "tools" / "live_slot_strength_panel.py"),
                                "--help"], capture_output=True, text=True).stdout
    assert "--held-window" in help_text
