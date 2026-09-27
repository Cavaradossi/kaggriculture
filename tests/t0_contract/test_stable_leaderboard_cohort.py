import json

import pytest

from tools.stable_leaderboard_cohort import stable_cohort


def _snapshot(path, captured_at, rows):
    path.write_text(json.dumps({
        "schema_version": 1,
        "kind": "public_leaderboard_snapshot",
        "captured_at": captured_at,
        "leaderboard": rows,
    }), encoding="utf-8")
    return path


def test_stable_cohort_requires_top_rank_span(tmp_path):
    first = _snapshot(tmp_path / "a.json", "2026-09-15T00:00:00+00:00", [
        {"rank": 1, "team_id": "1", "team_name": "Stable", "score": 3100},
        {"rank": 51, "team_id": "2", "team_name": "Outside", "score": 2500},
    ])
    last = _snapshot(tmp_path / "b.json", "2026-09-17T01:00:00+00:00", [
        {"rank": 3, "team_id": "1", "team_name": "Stable", "score": 3080},
        {"rank": 2, "team_id": "3", "team_name": "New", "score": 3090},
    ])

    result = stable_cohort([first, last], top=50, min_days=2.0)

    assert [row["team_id"] for row in result["cohort"]] == ["1"]
    assert result["cohort"][0]["best_rank"] == 1
    assert result["cohort"][0]["worst_rank"] == 3


def test_stable_cohort_rejects_short_span(tmp_path):
    first = _snapshot(tmp_path / "a.json", "2026-09-15T00:00:00+00:00", [
        {"rank": 1, "team_id": "1", "team_name": "Stable", "score": 3100},
    ])
    last = _snapshot(tmp_path / "b.json", "2026-09-16T00:00:00+00:00", [
        {"rank": 2, "team_id": "1", "team_name": "Stable", "score": 3090},
    ])

    result = stable_cohort([first, last], top=50, min_days=2.0)

    assert result["cohort"] == []


CSV_HEADER = ("Rank,TeamId,TeamName,LastSubmissionDate,Score,SubmissionCount,"
              "TeamMemberUserNames\n")


def test_an_official_csv_export_reads_as_a_dated_snapshot(tmp_path):
    """The board we actually download is a CSV whose only timestamp is its file name."""
    first = tmp_path / "kaggriculture-publicleaderboard-2026-09-21T04_37_12.csv"
    last = tmp_path / "kaggriculture-publicleaderboard-2026-09-27T08_54_38.csv"
    first.write_text(CSV_HEADER + "1,16732748,DSM,2026-09-21 00:49:05,3131.0,2,a,b\n"
                                  "45,16658365,OnlyFarms,2026-09-20 09:23:24,1872.6,1,h\n",
                     encoding="utf-8")
    last.write_text("\ufeff" + CSV_HEADER + "1,16732748,DSM,2026-09-26 15:21:43,3109.8,2,a,b\n"
                                           "4,16658365,OnlyFarms,2026-09-26 09:23:24,1750.4,2,h\n",
                    encoding="utf-8")

    result = stable_cohort([first, last], top=50, min_days=2.0)

    assert [row["team_id"] for row in result["cohort"]] == ["16732748", "16658365"]
    ours = [row for row in result["cohort"] if row["team_id"] == "16658365"][0]
    assert ours["best_rank"] == 4 and ours["worst_rank"] == 45
    assert ours["rows"][0]["captured_at"] == "2026-09-21T04:37:12+00:00"


def test_a_board_export_without_a_dated_name_is_refused(tmp_path):
    loose = tmp_path / "board.csv"
    loose.write_text(CSV_HEADER + "1,1,Top,2026-09-27 08:00:00,3100.0,2,a\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no capture time"):
        stable_cohort([loose], top=50, min_days=2.0)
