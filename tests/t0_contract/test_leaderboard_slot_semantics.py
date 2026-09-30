"""Contract tests for the leaderboard slot-semantics census.

The point of this file is the discriminating pair: tests 1 and 2 feed fixtures that
differ only in which submission the board credits, and demand different verdicts.
Without test 2 the verdict could be a constant and still look like a finding.
"""
from __future__ import annotations

import datetime
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
assert (ROOT / "tools" / "kaggle_cli.py").exists(), "wrong repo root: %s" % ROOT
sys.path.insert(0, str(ROOT / "src" / "agent" / "experiments" / "results" /
                        "leaderboard_slot_semantics_20260930"))

import census  # noqa: E402

NOW = datetime.datetime(2026, 9, 30, 1, 0, 0, tzinfo=datetime.timezone.utc)

HEADER = "Rank,TeamId,TeamName,LastSubmissionDate,Score,SubmissionCount,TeamMemberUserNames"

# Three uploads of ours: the newest two are tracked, the oldest scored higher than both.
SUBMISSIONS = """ref,fileName,date,description,status,publicScore,privateScore
5003,old-strong.tar.gz,2026-09-28 10:00:00.000000,older upload,SubmissionStatus.COMPLETE,1610.0,
5002,newest.tar.gz,2026-09-29 17:40:55.183000,newest upload,SubmissionStatus.COMPLETE,1585.1,
5001,middle.tar.gz,2026-09-29 16:52:44.943000,middle upload,SubmissionStatus.COMPLETE,1492.7,
"""


def write_board(tmp_path: Path, shown_score: str) -> Path:
    rows = [HEADER]
    rows.append("1,777,Other Team,2026-09-29 15:42:32,3072.5,2,someone")
    rows.append("2,16658365,OnlyFarms,2026-09-29 17:40:55,%s,2,hoowoo" % shown_score)
    for rank in range(3, 5003):
        rows.append("%d,%d,Filler,2026-09-20 12:00:00,1000.0,2,filler" % (rank, 10000 + rank))
    bundle = tmp_path / "board.zip"
    with zipfile.ZipFile(bundle, "w") as archive:
        archive.writestr("kaggriculture-publicleaderboard-2026-09-30T010000.csv",
                         "\n".join(rows) + "\n")
    return bundle


def write_submissions(tmp_path: Path) -> Path:
    path = tmp_path / "subs.csv"
    path.write_bytes(SUBMISSIONS.encode("utf-8"))
    return path


def build(tmp_path: Path, shown_score: str):
    return census.build(write_board(tmp_path, shown_score), write_submissions(tmp_path), NOW)


def test_the_board_crediting_the_latest_two_reads_as_max_of_latest_two(tmp_path):
    report = build(tmp_path, "1585.1")
    assert report["verdict"] == "SHOWN_SCORE_IS_MAX_OF_LATEST_TWO"
    assert report["latest_two_max_score"] == 1585.1
    assert report["all_time_max_score"] == 1610.0
    excluded = report["submissions_scoring_higher_than_the_window"]
    assert [row["submission_id"] for row in excluded] == ["5003"]


def test_the_board_crediting_an_out_of_window_upload_is_reported_ambiguous(tmp_path):
    report = build(tmp_path, "1610.0")
    assert not report["verdict"].startswith("SHOWN_SCORE_IS_MAX_OF_LATEST_TWO")
    assert "1610.0" in report["verdict"]


def test_the_tracked_two_are_the_two_newest_by_their_own_date_field(tmp_path):
    report = build(tmp_path, "1585.1")
    assert [row["submission_id"] for row in report["tracked_latest_two"]] == ["5002", "5001"]


def test_an_unparseable_submissions_dump_refuses_instead_of_reading_empty(tmp_path):
    broken = tmp_path / "subs.csv"
    broken.write_bytes(b"submissionId,file\n5003,x\n", )
    try:
        census.read_submissions(broken)
    except ValueError as exc:
        assert "no submission rows parsed" in str(exc)
    else:
        raise AssertionError("a header we do not know must not parse as zero submissions")


def test_a_truncated_leaderboard_is_refused(tmp_path):
    short = tmp_path / "board.zip"
    with zipfile.ZipFile(short, "w") as archive:
        archive.writestr("leaderboard.csv", "\n".join([HEADER, "1,16658365,OnlyFarms,"
                                                       "2026-09-29 17:40:55,1585.1,2,hoowoo"]) + "\n")
    try:
        census.build(short, write_submissions(tmp_path), NOW)
    except ValueError as exc:
        assert "leaderboard parsed 1 rows" in str(exc)
    else:
        raise AssertionError("a one-row parse must not be reported as the whole field")


def test_age_bands_take_their_bounds_from_the_data(tmp_path):
    report = build(tmp_path, "1585.1")
    bands = {row["hours_since_last_submission"]: row for row in report["upload_age_bands"]}
    # The 4001 filler rows were uploaded 2026-09-20 12:00 -> about 229 h before NOW.
    assert bands["168-inf"]["teams"] >= 4000
    assert bands["0-24"]["best_rank"] == 1


def test_the_census_declares_its_own_uncertainty(tmp_path):
    report = build(tmp_path, "1585.1")
    text = " ".join(report["caveats"])
    assert "Bradley-Terry" in text
    assert "cross-individual" in text


def test_reading_the_file_as_a_string_would_iterate_characters(tmp_path):
    """The bug this file exists to keep dead: DictReader(str) walks characters, not lines."""
    path = write_submissions(tmp_path)
    assert len(census.read_submissions(path)) == 3
    assert len(census.read_submissions(path)) != len(path.read_text(encoding="utf-8"))
