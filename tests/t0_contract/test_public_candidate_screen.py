from tools.public_candidate_screen import (
    classify_panel_resolution,
    paired_shifts_vs_control,
    parse_named_path,
    parse_named_sha256,
    run_pair_jobs,
    verify_candidate_sources,
    worker_count,
    summarize_games,
)
from pathlib import Path


def test_parse_named_path_requires_explicit_name():
    assert parse_named_path("v41=some/path.py") == ("v41", "some/path.py")


def test_parse_named_sha256_requires_a_full_hex_digest():
    digest = "a" * 64
    assert parse_named_sha256(f"v41={digest}") == ("v41", digest)


def test_candidate_source_hash_guard_accepts_exact_bytes(tmp_path):
    path = tmp_path / "agent.py"
    path.write_bytes(b"agent")
    digest = "d4f0bc5a29de06b510f9aa428f1eedba926012b591fef7a518e776a7c9bd1824"
    actual = verify_candidate_sources(
        [("candidate", path)],
        [("candidate", digest)],
    )
    assert actual["candidate"] == digest


def test_candidate_source_hash_guard_rejects_wrong_bytes(tmp_path):
    path = tmp_path / "agent.py"
    path.write_bytes(b"agent")
    try:
        verify_candidate_sources(
            [("candidate", path)],
            [("candidate", "0" * 64)],
        )
    except ValueError as exc:
        assert "SHA256 mismatch" in str(exc)
    else:
        raise AssertionError("source hash mismatch was not rejected")


def test_worker_count_rejects_non_positive_values():
    assert worker_count("2") == 2
    try:
        worker_count("0")
    except Exception as exc:
        assert "positive" in str(exc)
    else:
        raise AssertionError("zero workers should be rejected")


def test_pair_jobs_preserve_candidate_opponent_order(monkeypatch, tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"
    opponent = tmp_path / "opponent.py"
    first.write_text("", encoding="utf-8")
    second.write_text("", encoding="utf-8")
    opponent.write_text("", encoding="utf-8")

    def fake_run_file_games(opponent_path, candidate_path, seeds, seats):
        value = 2.0 if Path(candidate_path).name == "second.py" else 1.0
        return [(seed, value, 0.0, "DONE") for seed in seeds for _seat in seats]

    monkeypatch.setattr(
        "tools.public_candidate_screen.run_file_games",
        fake_run_file_games,
    )
    rows = run_pair_jobs(
        [("first", first), ("second", second)],
        [("opponent", opponent)],
        [7],
        {},
        1,
    )
    assert [row["candidate"] for row in rows] == ["first", "first", "second", "second"]
    assert [row["candidate_reward"] for row in rows] == [1.0, 1.0, 2.0, 2.0]


def test_summarize_games_uses_seed_clusters():
    games = [
        {
            "seed": 1,
            "candidate_reward": 10.0,
            "opponent_reward": 5.0,
            "status": "DONE",
        },
        {
            "seed": 1,
            "candidate_reward": 5.0,
            "opponent_reward": 10.0,
            "status": "DONE",
        },
        {
            "seed": 2,
            "candidate_reward": 11.0,
            "opponent_reward": 5.0,
            "status": "DONE",
        },
        {
            "seed": 2,
            "candidate_reward": 12.0,
            "opponent_reward": 5.0,
            "status": "DONE",
        },
    ]
    summary = summarize_games(games)
    assert summary["game_wdl"] == {"W": 3, "D": 0, "L": 1}
    assert summary["seed_clusters"]["n"] == 2
    assert summary["seed_clusters"]["wins"] == 1
    assert summary["seed_clusters"]["draws"] == 1


def _pair_summary(game_losses, cluster_losses=0, paired_score=1.0, ci_low=0.6756):
    return {
        "game_wdl": {"W": 0, "D": 0, "L": game_losses},
        "seed_clusters": {
            "losses": cluster_losses,
            "paired_score": paired_score,
            "ci_low": ci_low,
        },
    }


def test_panel_is_saturated_when_every_opponent_has_no_losing_game():
    pairs = {
        "tschinkel": _pair_summary(0),
        "herd_safe": _pair_summary(0),
    }
    assert (
        classify_panel_resolution(pairs, ["tschinkel", "herd_safe"])
        == "SATURATED_NO_RESOLUTION"
    )


def test_panel_remains_resolved_when_one_opponent_has_a_losing_game():
    pairs = {
        "tschinkel": _pair_summary(0),
        "herd_safe": _pair_summary(2, paired_score=0.875, ci_low=0.5),
    }
    assert classify_panel_resolution(pairs, ["tschinkel", "herd_safe"]) == "RESOLVED"


def test_panel_saturation_keys_on_game_losses_not_cluster_losses():
    """One win and one loss on the same seed cluster to a draw.

    The cluster-loss test used to call this panel saturated even though losses
    had been observed, which hid the only evidence that could reject a
    candidate. The corrected test keys on game losses.
    """
    pairs = {
        "tschinkel": _pair_summary(
            2, cluster_losses=0, paired_score=0.5, ci_low=0.315
        ),
    }
    assert classify_panel_resolution(pairs, ["tschinkel"]) == "RESOLVED"


def test_paired_shift_reports_discrete_improvement_under_saturation():
    rows = [
        {
            "candidate": "source",
            "opponent": "v42",
            "seed": 1,
            "candidate_first": True,
            "candidate_reward": 100.0,
            "opponent_reward": 100.0,
            "outcome": "D",
        },
        {
            "candidate": "source",
            "opponent": "v42",
            "seed": 2,
            "candidate_first": True,
            "candidate_reward": 90.0,
            "opponent_reward": 80.0,
            "outcome": "W",
        },
        {
            "candidate": "without_r95",
            "opponent": "v42",
            "seed": 1,
            "candidate_first": True,
            "candidate_reward": 101.0,
            "opponent_reward": 100.0,
            "outcome": "W",
        },
        {
            "candidate": "without_r95",
            "opponent": "v42",
            "seed": 2,
            "candidate_first": True,
            "candidate_reward": 90.0,
            "opponent_reward": 80.0,
            "outcome": "W",
        },
    ]
    shifts = paired_shifts_vs_control(rows, ["source", "without_r95"], ["v42"])
    overall = shifts["candidates"]["without_r95"]["overall"]
    assert overall["outcome_shifts"] == {"D->W": 1, "W->W": 1}
    assert overall["outcome_better"] == 1
    assert overall["outcome_worse"] == 0
    assert overall["strictly_non_regressing_outcome"] is True
    assert shifts["candidates"]["without_r95"]["by_opponent"]["v42"]["reward_worse"] == 0


def test_paired_shift_sign_test_uses_seed_clusters_as_the_unit():
    """Three seeds x two seats all move D->W: six cells but three seed clusters.

    Cells inside one seed are not independent observations, so the sign test
    must run on seed clusters (p=0.25); the cell-level view stays available as a
    diagnostic (p=0.03125). Effect size is the win-margin delta per seed, and our
    own reward delta is reported separately because it overstates the shift.
    """
    control, candidate = [], []
    for seed in (5335, 5336, 5338):
        for candidate_first in (True, False):
            control.append({
                "candidate": "source",
                "opponent": "v42",
                "seed": seed,
                "candidate_first": candidate_first,
                "candidate_reward": 100.0,
                "opponent_reward": 100.0,
                "outcome": "D",
            })
            candidate.append({
                "candidate": "without_r95",
                "opponent": "v42",
                "seed": seed,
                "candidate_first": candidate_first,
                "candidate_reward": 113.0,
                "opponent_reward": 100.0,
                "outcome": "W",
            })
    shifts = paired_shifts_vs_control(
        control + candidate, ["source", "without_r95"], ["v42"]
    )
    overall = shifts["candidates"]["without_r95"]["overall"]
    assert overall["cells"] == 6
    assert overall["seeds"] == 3
    assert overall["outcome_better"] == 6
    assert overall["seed_outcome_better"] == 3
    assert overall["seed_outcome_same"] == 0
    assert overall["seed_outcome_worse"] == 0
    assert overall["sign_test_two_sided_p"] == 0.25
    assert overall["cell_sign_test_two_sided_p"] == 0.03125
    # Effect sizes are per game: one cell moves by +13, so the per-seed mean is
    # +13 while the per-seed sum over both seats is +26.
    assert overall["mean_margin_delta_per_seed"] == 13.0
    assert overall["margin_delta_per_seed"] == {
        "v42:5335": 13.0,
        "v42:5336": 13.0,
        "v42:5338": 13.0,
    }
    assert overall["margin_delta_sum_by_seed"] == {
        "v42:5335": 26.0,
        "v42:5336": 26.0,
        "v42:5338": 26.0,
    }
    assert overall["own_reward_delta_per_seed"] == {
        "v42:5335": 13.0,
        "v42:5336": 13.0,
        "v42:5338": 13.0,
    }
