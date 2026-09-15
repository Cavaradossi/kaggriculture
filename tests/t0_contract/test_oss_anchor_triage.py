from pathlib import Path

from tools.oss_anchor_triage import (
    build_bt_ready_records,
    build_kaggle_search_command,
    build_summary,
    classify_candidate,
    effective_worker_count,
    parse_anchor,
    parse_named_sha256,
    parse_seed_list,
    run_anchor_jobs,
    main,
    validate_anchors,
    validate_candidates,
    validate_kaggle_search_command,
)


def test_search_command_requires_competition_search_filter():
    command = build_kaggle_search_command("kaggle")
    validate_kaggle_search_command(command)
    assert command[command.index("--search") + 1] == "kaggriculture"

    try:
        validate_kaggle_search_command(["kaggle", "kernels", "list"])
    except ValueError as exc:
        assert "--search kaggriculture" in str(exc)
    else:
        raise AssertionError("unfiltered Kaggle search should be rejected")


def test_print_search_command_does_not_require_candidate_args(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["oss_anchor_triage.py", "--print-search-command"])
    assert main() == 0
    assert "--search kaggriculture" in capsys.readouterr().out


def test_anchor_parser_and_validator_require_three_roles(tmp_path):
    high = tmp_path / "high.py"
    middle = tmp_path / "middle.py"
    weak = tmp_path / "weak.py"
    high.write_text("agent = 'high'\n", encoding="utf-8")
    middle.write_text("agent = 'middle'\n", encoding="utf-8")
    weak.write_text("agent = 'weak'\n", encoding="utf-8")

    anchors = validate_anchors(
        [
            parse_anchor(f"weak=weak={weak}"),
            parse_anchor(f"high=high={high}"),
            parse_anchor(f"middle=middle={middle}"),
        ]
    )
    assert [anchor["role"] for anchor in anchors] == ["high", "middle", "weak"]

    try:
        validate_anchors([parse_anchor(f"high=high={high}")])
    except ValueError as exc:
        assert "exactly high, middle, and weak" in str(exc)
    else:
        raise AssertionError("incomplete anchor set should be rejected")


def test_candidate_dedup_rejects_same_source_bytes(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"
    first.write_bytes(b"same")
    second.write_bytes(b"same")
    digest = "0967115f2813a3541eaef77de9d9d5773f1c0c04314b0bbfe4ff3b3b1c55b5d5"

    try:
        validate_candidates(
            [{"name": "first", "path": first}, {"name": "second", "path": second}],
            [("first", digest), ("second", digest)],
        )
    except ValueError as exc:
        assert "duplicate candidate source bytes" in str(exc)
    else:
        raise AssertionError("duplicate source bytes should be rejected before testing")


def test_seed_parser_rejects_duplicates_and_hash_parser_checks_hex():
    assert parse_seed_list("5208,5209") == [5208, 5209]
    assert parse_named_sha256("candidate=" + "a" * 64) == ("candidate", "a" * 64)
    try:
        parse_seed_list("5208,5208")
    except Exception as exc:
        assert "unique" in str(exc)
    else:
        raise AssertionError("duplicate seeds should be rejected")


def test_worker_count_is_clamped_to_pair_count():
    assert effective_worker_count(16, 3) == 3
    assert effective_worker_count(2, 3) == 2


def _summary(score, losses):
    return {
        "seed_clusters": {
            "paired_score": score,
            "losses": losses,
            "ci_low": 0.4 if losses else 0.7,
        }
    }


def test_candidate_placement_uses_three_anchor_roles():
    assert classify_candidate(
        {
            "high": _summary(0.4, 2),
            "middle": _summary(0.75, 1),
            "weak": _summary(1.0, 0),
        }
    ) == "BETWEEN_HIGH_AND_MIDDLE_ANCHORS"
    assert classify_candidate(
        {
            "high": _summary(1.0, 0),
            "middle": _summary(1.0, 0),
            "weak": _summary(1.0, 0),
        }
    ) == "SATURATED_NO_RESOLUTION"


def test_run_anchor_jobs_preserves_both_seats_and_builds_bt_records(monkeypatch, tmp_path):
    candidate = tmp_path / "candidate.py"
    high = tmp_path / "high.py"
    middle = tmp_path / "middle.py"
    weak = tmp_path / "weak.py"
    candidate.write_text("agent = 'candidate'\n", encoding="utf-8")
    high.write_text("agent = 'high'\n", encoding="utf-8")
    middle.write_text("agent = 'middle'\n", encoding="utf-8")
    weak.write_text("agent = 'weak'\n", encoding="utf-8")

    def fake_run_file_games(anchor_path, candidate_path, seeds, seats):
        values = []
        for seed in seeds:
            for seat_index, _seat in enumerate(seats):
                anchor_name = Path(anchor_path).stem
                candidate_reward = {
                    "high": 0.0,
                    "middle": 3.0,
                    "weak": 5.0,
                }[anchor_name]
                values.append((seed, candidate_reward + seat_index, 2.0, "DONE"))
        return values

    monkeypatch.setattr("tools.oss_anchor_triage.run_file_games", fake_run_file_games)
    candidates = [
        {
            "name": "candidate",
            "path": candidate,
            "source_sha256": "c" * 64,
        }
    ]
    anchors = [
        {"role": "high", "name": "high", "path": high, "source_sha256": "1" * 64},
        {"role": "middle", "name": "middle", "path": middle, "source_sha256": "2" * 64},
        {"role": "weak", "name": "weak", "path": weak, "source_sha256": "3" * 64},
    ]
    rows, workers = run_anchor_jobs(candidates, anchors, [5208], workers=1)
    summary = build_summary(candidates, anchors, [5208], 1, workers, rows)

    assert workers == 1
    assert len(rows) == 6
    assert {row["candidate_first"] for row in rows} == {True, False}
    assert len(build_bt_ready_records(rows)) == 6
    assert summary["placements"]["candidate"]["placement"] == "BETWEEN_HIGH_AND_MIDDLE_ANCHORS"
