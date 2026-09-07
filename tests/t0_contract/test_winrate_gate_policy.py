import os
import pytest

from tools.winrate_gate import (IsolatedFileAgent, classify_verdict,
                                cvar10, seed_cluster_summary, wilson_ci)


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
    assert (report["wins"], report["draws"], report["losses"]) == (1, 1, 1)
    assert report["paired_score"] == 0.5
    assert [row["games"] for row in report["rows"]] == [2, 2, 2]
    assert [row["cluster"] for row in report["rows"]] == [0, 1, 2]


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


def test_file_agent_rejects_helper_stealing_the_last_callable_slot(tmp_path):
    main = tmp_path / "main.py"
    main.write_text(
        "def agent(observation, configuration):\n"
        "    return {'ok': True}\n"
        "def helper(observation, configuration):\n"
        "    return {'ok': False}\n",
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="last module-level callable"):
        IsolatedFileAgent(os.fspath(main))


def test_file_agent_binds_the_named_agent_when_helpers_precede_it(tmp_path):
    main = tmp_path / "main.py"
    main.write_text(
        "def helper():\n"
        "    return {'stolen': True}\n"
        "def agent(observation, configuration):\n"
        "    return {'farmer': ['PASS'], 'hands': [], 'market': []}\n",
        encoding="utf-8",
    )
    with IsolatedFileAgent(os.fspath(main)) as file_agent:
        assert file_agent({}, {}) == {"farmer": ["PASS"], "hands": [], "market": []}
