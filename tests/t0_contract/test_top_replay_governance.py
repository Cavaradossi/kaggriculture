from tools.sync_top_replays import csv_rows, select_episodes, select_submission


def test_csv_rows_ignores_cli_pagination_notice():
    output = "Next Page Token = opaque\nteamId,teamName,score\n12,alpha,3.0\n"
    assert csv_rows(output, "teamId") == [
        {"teamId": "12", "teamName": "alpha", "score": "3.0"}
    ]


def test_select_submission_matches_leaderboard_not_latest_upload():
    rows = [
        {"id": "2", "dateSubmitted": "2026-08-12", "publicScore": "2600.0"},
        {"id": "1", "dateSubmitted": "2026-08-11", "publicScore": "3100.0"},
    ]
    assert select_submission(rows, 3100.0)["id"] == "1"


def test_select_submission_uses_best_active_as_score_fallback():
    rows = [
        {"id": "2", "dateSubmitted": "2026-08-12", "publicScore": "2900.0"},
        {"id": "1", "dateSubmitted": "2026-08-11", "publicScore": "3100.0"},
    ]
    assert select_submission(rows, 3100.1)["id"] == "1"


def test_select_episodes_uses_latest_completed_public_only():
    rows = [
        {"id": "4", "endTime": "2026-08-12T04:00", "state": "EpisodeState.COMPLETED",
         "type": "EpisodeType.EPISODE_TYPE_VALIDATION"},
        {"id": "3", "endTime": "2026-08-12T03:00", "state": "EpisodeState.COMPLETED",
         "type": "EpisodeType.EPISODE_TYPE_PUBLIC"},
        {"id": "2", "endTime": "2026-08-12T02:00", "state": "EpisodeState.ERRORED",
         "type": "EpisodeType.EPISODE_TYPE_PUBLIC"},
        {"id": "1", "endTime": "2026-08-12T01:00", "state": "EpisodeState.COMPLETED",
         "type": "EpisodeType.EPISODE_TYPE_PUBLIC"},
    ]
    assert [row["id"] for row in select_episodes(rows, 2)] == ["3", "1"]


def test_is_loss_for_team_uses_strict_cash():
    from tools.sync_top_replays import is_loss_for_team
    replay = {
        "info": {"TeamNames": ["Alpha", "Beta"], "EpisodeId": 1},
        "rewards": [100.0, 200.0],
        "steps": [[], []],
        "statuses": ["DONE", "DONE"],
    }
    lost, seat, rewards = is_loss_for_team(replay, "Alpha")
    assert lost is True
    assert seat == 0
    assert rewards == [100.0, 200.0]
    lost_b, seat_b, _ = is_loss_for_team(replay, "Beta")
    assert lost_b is False
    assert seat_b == 1


def test_action_match_rate_is_bounded_and_compares_turns():
    from tools.sync_top_replays import action_match_rate

    assert action_match_rate([], []) == 0.0
    assert action_match_rate(["a", "b"], ["a", "c"]) == 0.5
    assert action_match_rate(["a"], ["a", "b"]) == 0.5


def test_action_signature_uses_all_action_channels():
    from tools.sync_top_replays import seat_action_signature

    replay = {
        "steps": [
            [
                {"action": {"farmer": ["PASS"], "hands": [], "market": []}},
                {"action": {"farmer": ["PASS"], "hands": [], "market": []}},
            ],
            [
                {"action": {"farmer": ["EAST"], "hands": [], "market": [["SELL", "WHEAT", 1]]}},
                {"action": {"farmer": ["EAST"], "hands": [], "market": []}},
            ],
        ]
    }
    left = seat_action_signature(replay, 0)
    right = seat_action_signature(replay, 1)
    assert len(left) == len(right) == 2
    assert left[0] == right[0]
    assert left[1] != right[1]


def test_action_match_threshold_can_identify_exact_mirror():
    from tools.sync_top_replays import action_match_rate

    assert action_match_rate(["same", "same"], ["same", "same"]) == 1.0
    assert action_match_rate(["same", "different"], ["same", "same"]) == 0.5
