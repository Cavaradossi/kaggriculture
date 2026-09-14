from pathlib import Path

import pytest

from tools.oss_round_robin import (
    build_summary,
    effective_worker_count,
    load_candidate_manifest,
    pair_jobs,
    run_pair_jobs,
)


def _candidate(tmp_path, name, content):
    path = tmp_path / f"{name}.py"
    path.write_text(content, encoding="utf-8")
    import hashlib

    return {
        "name": name,
        "path": path,
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "capture_ref": "test-capture",
        "family_id": f"family-{name}",
        "behavior_digest": f"digest-{name}",
        "notes": None,
    }


def test_pair_jobs_are_unordered_and_never_self_play(tmp_path):
    candidates = [
        _candidate(tmp_path, "alpha", "alpha"),
        _candidate(tmp_path, "beta", "beta"),
        _candidate(tmp_path, "gamma", "gamma"),
    ]
    pairs = pair_jobs(candidates)
    assert [(left["name"], right["name"]) for left, right in pairs] == [
        ("alpha", "beta"),
        ("alpha", "gamma"),
        ("beta", "gamma"),
    ]
    assert all(left["name"] != right["name"] for left, right in pairs)


def test_worker_count_is_clamped_to_pair_count():
    assert effective_worker_count(16, 6) == 6
    assert effective_worker_count(4, 6) == 4


def test_manifest_requires_exact_source_hash_and_rejects_duplicate_bytes(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"
    first.write_text("same", encoding="utf-8")
    second.write_text("same", encoding="utf-8")
    import hashlib

    digest = hashlib.sha256(b"same").hexdigest()
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        __import__("json").dumps(
            {
                "schema": "test",
                "candidates": [
                    {"name": "first", "path": str(first), "source_sha256": digest},
                    {"name": "second", "path": str(second), "source_sha256": digest},
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate source bytes"):
        load_candidate_manifest(manifest)


def test_run_pair_jobs_preserves_both_seats_and_summary(monkeypatch, tmp_path):
    candidates = [
        _candidate(tmp_path, "alpha", "alpha"),
        _candidate(tmp_path, "beta", "beta"),
    ]

    def fake_run_file_games(opponent_path, candidate_path, seeds, seats):
        return [
            (seed, 10.0 if candidate_path.endswith("alpha.py") else 5.0, 5.0, "DONE")
            for seed in seeds
            for _seat in seats
        ]

    monkeypatch.setattr("tools.oss_round_robin.run_file_games", fake_run_file_games)
    rows, actual_workers = run_pair_jobs(candidates, [7, 8], 16)
    assert actual_workers == 1
    assert len(rows) == 4
    assert {row["left_first"] for row in rows} == {True, False}
    summary = build_summary(
        tmp_path / "manifest.json",
        {"schema": "test"},
        candidates,
        [7, 8],
        16,
        actual_workers,
        rows,
    )
    assert summary["candidates_summary"]["alpha"]["seed_clusters"]["n"] == 2
    assert summary["candidates_summary"]["alpha"]["seed_clusters"]["wins"] == 2
    assert summary["candidates_summary"]["beta"]["seed_clusters"]["losses"] == 2
