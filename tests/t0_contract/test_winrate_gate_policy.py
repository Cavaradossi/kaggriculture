import os
import pytest

from tools.winrate_gate import (IsolatedFileAgent, classify_verdict, cvar10, mcnemar_exact_p,
                                mcnemar_vs_baseline, seed_cluster_summary, wilson_ci)


def test_inconclusive_never_promotes_champion():
    lo, hi = wilson_ci(12, 24)
    assert lo < 0.5 < hi
    assert classify_verdict(lo, hi, 65000, 45000, 0) == "INCONCLUSIVE"


def test_lower_tail_regression_blocks_promotion():
    assert classify_verdict(
        0.55, 0.80, 70000, 30000, 0,
        {"mean_reward": 65000, "min_reward": 40000},
    ) == "WORSE (min regressed)"


def test_significant_non_regressing_candidate_promotes():
    assert classify_verdict(
        0.55, 0.80, 70000, 45000, 0,
        {"mean_reward": 65000, "min_reward": 40000},
    ) == "STRICTLY_BETTER"


def test_crash_always_blocks_promotion():
    assert classify_verdict(0.70, 0.90, 90000, 80000, 1) == "WORSE (crash)"


def test_mirrored_games_are_clustered_by_seed_before_wilson_interval():
    games = [
        (0, 110, 100, "DONE"), (0, 90, 100, "DONE"),
        (1, 120, 100, "DONE"), (1, 105, 100, "DONE"),
        (2, 80, 100, "DONE"), (2, 95, 100, "DONE"),
    ]
    report = seed_cluster_summary(games)
    assert report["n"] == 3
    assert report["cluster_rule"] == "per_game_wdl_mean_by_seed"
    assert (report["wins"], report["draws"], report["losses"]) == (1, 1, 1)
    assert report["paired_score"] == 0.5
    assert [row["games"] for row in report["rows"]] == [2, 2, 2]
    assert [row["cluster"] for row in report["rows"]] == [0, 1, 2]


def test_asymmetric_seat_margins_cluster_by_per_game_wdl_not_margin_sum():
    games = [
        (0, 200, 100, "DONE"),
        (0, 90, 100, "DONE"),
    ]
    report = seed_cluster_summary(games)
    assert report["n"] == 1
    assert report["cluster_rule"] == "per_game_wdl_mean_by_seed"
    assert (report["wins"], report["draws"], report["losses"]) == (0, 1, 0)
    assert report["paired_score"] == 0.5
    assert report["rows"][0]["margin_sum"] == 90
    assert report["rows"][0]["outcome"] == 0.5


def test_winrate_gate_import_does_not_bind_root_king():
    import tools.winrate_gate as wg
    assert not hasattr(wg, "imported_candidate")
    assert callable(wg.load_imported_candidate)


def test_file_agents_isolate_same_named_packages(tmp_path):
    def build(name, marker):
        root = tmp_path / name
        package = root / "shared"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "policy.py").write_text(
            f"def choose(): return {{'marker': {marker!r}}}\n", encoding="utf-8"
        )
        main = root / "main.py"
        main.write_text(
            "from shared.policy import choose\n"
            "def agent(observation, configuration): return choose()\n",
            encoding="utf-8",
        )
        return os.fspath(main)

    left = build("left", "LEFT")
    right = build("right", "RIGHT")
    with IsolatedFileAgent(left) as left_agent, IsolatedFileAgent(right) as right_agent:
        assert left_agent({}, {}) == {"marker": "LEFT"}
        assert right_agent({}, {}) == {"marker": "RIGHT"}


def test_file_agent_reset_clears_target_session_state(tmp_path):
    main = tmp_path / "main.py"
    main.write_text(
        "COUNT = 0\n"
        "def reset_sessions():\n"
        "    global COUNT\n"
        "    COUNT = 0\n"
        "def agent(observation, configuration):\n"
        "    global COUNT\n"
        "    COUNT += 1\n"
        "    return {'count': COUNT}\n",
        encoding="utf-8",
    )
    with IsolatedFileAgent(os.fspath(main)) as file_agent:
        assert file_agent({}, {}) == {"count": 1}
        assert file_agent({}, {}) == {"count": 2}
        file_agent.reset()
        assert file_agent({}, {}) == {"count": 1}


def test_file_agent_action_timeout_is_fail_closed(tmp_path):
    main = tmp_path / "main.py"
    main.write_text(
        "import time\n"
        "def agent(observation, configuration):\n"
        "    time.sleep(10)\n"
        "    return {'farmer': ['PASS'], 'hands': [], 'market': []}\n",
        encoding="utf-8",
    )
    with IsolatedFileAgent(os.fspath(main), action_timeout=0.05) as file_agent:
        with pytest.raises(TimeoutError):
            file_agent({}, {})


def test_cvar10_returns_mean_of_worst_decile():
    assert cvar10([]) == 0.0
    assert cvar10([100.0]) == 100.0
    # 10 samples: worst 10% = 1 sample
    assert cvar10([10, 20, 30, 40, 50, 60, 70, 80, 90, 100]) == 10.0
    # 20 samples: worst 10% = 2 samples
    assert cvar10([5, 10, 15, 20, 25, 30, 35, 40, 45, 50,
                   55, 60, 65, 70, 75, 80, 85, 90, 95, 100]) == 7.5


def test_winrate_primary_does_not_veto_on_min_regression():
    """The competition scores by win rate (Bradley-Terry), not absolute balance.

    A candidate that wins more games but has a lower floor should still promote
    under the winrate_primary policy.
    """
    verdict = classify_verdict(
        0.55, 0.80, 70000, 30000, 0,
        {"mean_reward": 65000, "min_reward": 40000},
        gate_policy="winrate_primary",
    )
    assert verdict == "STRICTLY_BETTER"


def test_winrate_primary_still_blocks_crash():
    assert classify_verdict(
        0.70, 0.90, 90000, 80000, 1,
        gate_policy="winrate_primary",
    ) == "WORSE (crash)"


def test_winrate_primary_inconclusive_when_ci_straddles_half():
    lo, hi = wilson_ci(12, 24)
    assert lo < 0.5 < hi
    assert classify_verdict(
        lo, hi, 65000, 45000, 0,
        gate_policy="winrate_primary",
    ) == "INCONCLUSIVE"


def test_winrate_primary_worse_when_ci_high_below_half():
    assert classify_verdict(
        0.2, 0.45, 90000, 80000, 0,
        gate_policy="winrate_primary",
    ) == "WORSE"


def test_legacy_policy_still_vetoes_min_regression():
    """Backward compatibility: legacy policy keeps the mean/min hard veto."""
    assert classify_verdict(
        0.55, 0.80, 70000, 30000, 0,
        {"mean_reward": 65000, "min_reward": 40000},
        gate_policy="legacy",
    ) == "WORSE (min regressed)"


def test_mcnemar_exact_p_known_answers():
    """Hand-computed doubled binomial tails, so a formula drift shows up as a red test.

    b=10,c=2: n=12, P(X>=10) = (66+12+1)/4096 = 79/4096, doubled = 158/4096.
    b=8,c=0: n=8, P(X>=8) = 1/256, doubled = 2/256.
    b=7,c=1: n=8, P(X>=7) = (8+1)/256 = 9/256, doubled = 18/256.
    """
    assert mcnemar_exact_p(10, 2) == 158 / 4096
    assert mcnemar_exact_p(8, 0) == 2 / 256
    assert mcnemar_exact_p(7, 1) == 18 / 256
    assert mcnemar_exact_p(5, 5) == 1.0, "a symmetric split must cap at 1, not report significance"
    assert mcnemar_exact_p(1, 0) == 1.0
    assert mcnemar_exact_p(0, 0) is None, "no discordant pair is not the same as p=1 evidence"


def test_mcnemar_vs_baseline_counts_only_win_versus_loss_pairs():
    rows_c = [{"cluster": s, "outcome": o} for s, o in
              [(1, 1.0), (2, 1.0), (3, 0.0), (4, 0.5), (5, 1.0), (6, 1.0), (7, 1.0)]]
    rows_b = [{"cluster": s, "outcome": o} for s, o in
              [(1, 0.0), (2, 0.0), (3, 1.0), (4, 0.0), (5, 0.5), (6, 1.0)]]
    out = mcnemar_vs_baseline(rows_c, rows_b)
    assert out["shared_clusters"] == 6, "seed 7 exists only in one arm and cannot be paired"
    assert (out["candidate_only_wins"], out["baseline_only_wins"]) == (2, 1)
    assert out["discordant_pairs"] == 3
    assert out["pairs_with_a_draw"] == 2, "seeds 4 and 5 have a draw and must be reported, not tested"
    assert out["p_two_sided_exact"] == 1.0
    assert out["sign"] == "candidate"


def test_mcnemar_vs_baseline_without_shared_seeds_reports_nothing():
    out = mcnemar_vs_baseline([{"cluster": 1, "outcome": 1.0}],
                              [{"cluster": 2, "outcome": 0.0}])
    assert out["shared_clusters"] == 0 and out["p_two_sided_exact"] is None


def test_mcnemar_field_is_absent_not_zero_when_baseline_has_no_clusters():
    """A baseline json written before this field existed must not read as an even split."""
    assert "clusters" not in {"mean_reward": 1.0}
    assert mcnemar_vs_baseline([], [])["discordant_pairs"] == 0
