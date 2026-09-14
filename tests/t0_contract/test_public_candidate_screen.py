from tools.public_candidate_screen import parse_named_path, summarize_games


def test_parse_named_path_requires_explicit_name():
    assert parse_named_path("v41=some/path.py") == ("v41", "some/path.py")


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
