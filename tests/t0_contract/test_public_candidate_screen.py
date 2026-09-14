from tools.public_candidate_screen import (
    classify_panel_resolution,
    parse_named_path,
    summarize_games,
)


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


def _pair_summary(losses, paired_score=1.0, ci_low=0.6756):
    return {
        "seed_clusters": {
            "losses": losses,
            "paired_score": paired_score,
            "ci_low": ci_low,
        }
    }


def test_panel_is_saturated_when_every_opponent_has_no_loss():
    pairs = {
        "tschinkel": _pair_summary(0),
        "herd_safe": _pair_summary(0),
    }
    assert (
        classify_panel_resolution(pairs, ["tschinkel", "herd_safe"])
        == "SATURATED_NO_RESOLUTION"
    )


def test_panel_remains_resolved_when_one_opponent_has_a_loss():
    pairs = {
        "tschinkel": _pair_summary(0),
        "herd_safe": _pair_summary(1, paired_score=0.875, ci_low=0.5),
    }
    assert classify_panel_resolution(pairs, ["tschinkel", "herd_safe"]) == "RESOLVED"


def test_panel_saturation_accepts_explicit_ci_lower_bound():
    pairs = {
        "tschinkel": _pair_summary(1, paired_score=0.8, ci_low=1.0),
    }
    assert classify_panel_resolution(pairs, ["tschinkel"]) == "SATURATED_NO_RESOLUTION"
