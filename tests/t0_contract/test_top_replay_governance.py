from tools.sync_top_replays import (
    csv_rows,
    measured_tree,
    select_episodes,
    select_submission,
    team_matches_filters,
)


def test_the_budget_guard_weighs_the_tree_the_downloads_fill(tmp_path):
    """A --replay-root in another checkout used to be measured against this checkout's empty replay/.

    The guard then always passed and said nothing about the disk the download was about to fill.
    """
    destination = tmp_path / "pool" / "replay" / "reference" / "top-live" / "episodes"
    destination.mkdir(parents=True)
    assert measured_tree(str(destination)) == str(destination.parents[2])
    loose = tmp_path / "loose-episodes"
    loose.mkdir()
    assert measured_tree(str(loose)) == str(loose)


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


def test_loss_record_quality_filters_margin_and_top_winner():
    from tools.sync_top_replays import loss_record_if_selected
    replay = {
        "info": {"TeamNames": ["Majkel1337", "DSM"], "EpisodeId": 7},
        "rewards": [1000.0, 1800.0],
        "steps": [[], []],
        "statuses": ["DONE", "DONE"],
    }

    rejected_margin = loss_record_if_selected(
        replay, "Majkel1337", 7, "2026-09-18T00:00:00Z",
        "episode-7-replay.json", min_loss_margin=1000.0)
    assert rejected_margin is None

    rejected_winner = loss_record_if_selected(
        replay, "Majkel1337", 7, "2026-09-18T00:00:00Z",
        "episode-7-replay.json", top_team_names={"Majkel1337"},
        require_winner_top=True)
    assert rejected_winner is None

    kept = loss_record_if_selected(
        replay, "Majkel1337", 7, "2026-09-18T00:00:00Z",
        "episode-7-replay.json", top_team_names={"Majkel1337", "DSM"},
        min_loss_margin=500.0, require_winner_top=True)
    assert kept["winner_name"] == "DSM"
    assert kept["loss_margin"] == 800.0


def test_team_filters_are_generic_and_repeatable():
    team = {"teamId": "16718819", "teamName": "Majkel1337"}

    assert team_matches_filters(team, team_ids=["16718819"])
    assert team_matches_filters(team, name_contains=["majkel"])
    assert team_matches_filters(
        team, team_ids=["16718819"], name_contains=["1337"])
    assert not team_matches_filters(team, team_ids=["other"])
    assert not team_matches_filters(team, name_contains=["DSM"])
