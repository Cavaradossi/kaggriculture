import json

from tools.replay_phase_compare import seats_from_submission, seats_from_top_loss, summarize
from tools.run_v44_cashflow_train import seed_cluster_summary


def _episode(path, teams=("OnlyFarms", "Rival"), rewards=(10, 8)):
    step = [
        {
            "observation": {
                "day": 0,
                "hour": 23,
                "farms": [
                    {"money": 10, "unlocked_quadrants": ["NW"], "hands": [], "tiles": [[{"kind": "PLANT", "crop": "WHEAT"}]]},
                    {"money": 8, "unlocked_quadrants": ["NW"], "hands": [], "tiles": [[{"kind": "PASTURE", "animal": "COW"}]]},
                ],
                "private": {"shed": {"WHEAT": 2}, "inventories": [{"WHEAT": 1}]},
            },
            "action": {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 1]]},
        },
        {
            "observation": {
                "day": 0,
                "hour": 23,
                "farms": [
                    {"money": 10, "unlocked_quadrants": ["NW"], "hands": [], "tiles": [[{"kind": "PLANT", "crop": "WHEAT"}]]},
                    {"money": 8, "unlocked_quadrants": ["NW"], "hands": [], "tiles": [[{"kind": "PASTURE", "animal": "COW"}]]},
                ],
                "private": {"shed": {"MILK": 3}, "inventories": []},
            },
            "action": {"farmer": ["PASS"], "hands": [], "market": [["SELL", "MILK", 2]]},
        },
    ]
    document = {
        "info": {"EpisodeId": 1, "TeamNames": list(teams), "seed": 7},
        "rewards": list(rewards),
        "statuses": ["DONE", "DONE"],
        "steps": [step],
    }
    path.write_text(json.dumps(document), encoding="utf-8")


def test_submission_catalog_selects_named_team(tmp_path):
    raw_root = tmp_path / "raw"
    raw_root.mkdir()
    _episode(raw_root / "episode-1-replay.json")
    catalog = tmp_path / "submission.json"
    catalog.write_text(json.dumps({
        "episodes": [{
            "episode_id": 1,
            "raw_path": "episode-1-replay.json",
            "seats": [{"seat": 0, "team": "OnlyFarms"}, {"seat": 1, "team": "Rival"}],
        }]
    }), encoding="utf-8")

    _, seats = seats_from_submission(catalog, raw_root, "OnlyFarms")

    assert len(seats) == 1
    assert seats[0]["team"] == "OnlyFarms"
    assert seats[0]["opponent"] == "Rival"


def test_submission_catalog_skips_validation_self_play(tmp_path):
    raw_root = tmp_path / "raw"
    raw_root.mkdir()
    _episode(raw_root / "episode-1-replay.json", teams=("OnlyFarms", "OnlyFarms"), rewards=(10, 10))
    _episode(raw_root / "episode-2-replay.json", teams=("OnlyFarms", "Rival"), rewards=(10, 8))
    catalog = tmp_path / "submission.json"
    catalog.write_text(json.dumps({
        "episodes": [
            {
                "episode_id": 1,
                "raw_path": "episode-1-replay.json",
                "self_play": True,
                "seats": [{"seat": 0, "team": "OnlyFarms"}, {"seat": 1, "team": "OnlyFarms"}],
            },
            {
                "episode_id": 2,
                "raw_path": "episode-2-replay.json",
                "seats": [{"seat": 0, "team": "OnlyFarms"}, {"seat": 1, "team": "Rival"}],
            },
        ],
    }), encoding="utf-8")

    parsed, seats = seats_from_submission(catalog, raw_root, "OnlyFarms")

    assert parsed["_phase_compare_skipped_self_play"] == 1
    assert len(seats) == 1
    assert seats[0]["episode_id"] == 2


def test_top_loss_catalog_adds_loser_and_winner_seats(tmp_path):
    raw_root = tmp_path / "raw"
    raw_root.mkdir()
    _episode(raw_root / "episode-1-replay.json", teams=("TopTeam", "Winner"), rewards=(8, 10))
    catalog = tmp_path / "top-loss.json"
    catalog.write_text(json.dumps({
        "leaderboard": [{
            "rank": 1,
            "team_name": "TopTeam",
            "leaderboard_score": 3000,
            "losses": [{
                "episode_id": 1,
                "raw_path": "episode-1-replay.json",
                "seat": 0,
                "winner_seat": 1,
                "winner_name": "Winner",
            }],
        }]
    }), encoding="utf-8")

    _, seats = seats_from_top_loss(catalog, raw_root)

    assert [seat["role"] for seat in seats] == ["top_loss_seat", "loss_winner_seat"]
    assert [seat["team"] for seat in seats] == ["TopTeam", "Winner"]


def test_summary_keeps_roles_separate():
    rows = [
        {"group": "g", "role": "a", "margin": 1, "reward": 10, "land_unlocks": [1], "phase_counts": {"liquidation": {"verb:SELL": 2}}},
        {"group": "g", "role": "b", "margin": -1, "reward": 8, "land_unlocks": [], "phase_counts": {"liquidation": {"verb:SELL": 1}}},
    ]

    result = summarize(rows)

    assert {(row["role"], row["wins"], row["losses"]) for row in result} == {
        ("a", 1, 0),
        ("b", 0, 1),
    }


def test_cashflow_seed_clusters_use_seed_and_opponent_as_unit():
    rows = [
        {"opponent": "a", "seed": 1, "delta": 5},
        {"opponent": "a", "seed": 1, "delta": -1},
        {"opponent": "a", "seed": 2, "delta": 0},
        {"opponent": "b", "seed": 1, "delta": -3},
    ]

    result = seed_cluster_summary(rows)

    assert result["n"] == 3
    assert result["wins"] == 1
    assert result["draws"] == 1
    assert result["losses"] == 1
