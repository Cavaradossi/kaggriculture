import os

from tools.winrate_gate import (IsolatedFileAgent, classify_verdict,
                                seed_cluster_summary, wilson_ci)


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
