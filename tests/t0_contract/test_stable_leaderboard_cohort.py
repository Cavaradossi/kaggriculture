import json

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
