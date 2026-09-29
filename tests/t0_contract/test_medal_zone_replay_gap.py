"""Tests for the medal-zone bucketing instrument (CARD-MEDAL-ZONE-REPLAY-GAP-20260929).

These were written after the instrument, so each one names the production change that would make it
fail. They target the two ways this kind of read goes wrong in this repository: taking the reward
pair without respect to which seat is ours, and letting a thin bucket be read as a rate.
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import medal_zone_replay_gap as gap


def test_bucket_edges_do_not_move_a_medal_zone_team_into_the_next_bucket():
    # fails if a bucket boundary is written with the wrong comparison.
    assert gap.bucket_of(1) == "1-100"
    assert gap.bucket_of(100) == "1-100"
    assert gap.bucket_of(101) == "101-500"
    assert gap.bucket_of(500) == "101-500"
    assert gap.bucket_of(501) == "501-1000"
    assert gap.bucket_of(1000) == "501-1000"
    assert gap.bucket_of(1001) == "1001-3000"
    assert gap.bucket_of(999999) == "3001-inf"
    assert gap.bucket_of(None) == gap.UNJOINABLE


def test_the_letter_compares_our_reward_against_the_opponents():
    # fails if the two arguments are swapped, which would turn every loss into a win.
    assert gap.result_letter(900.0, 1000.0) == "L"
    assert gap.result_letter(1000.0, 900.0) == "W"
    assert gap.result_letter(1000.0, 1000.0) == "D"


def test_a_thin_bucket_is_refused_as_a_rate():
    # fails if the small-sample guard is relaxed or the distinct-opponent floor is dropped.
    nineteen = [{"letter": "W", "gap": 500.0, "opponent": "team-%d" % i} for i in range(19)]
    assert gap.summarise(nineteen)["verdict"] == "UNRESOLVED_SMALL_N"
    twenty = [{"letter": "W", "gap": 500.0, "opponent": "team-%d" % i} for i in range(20)]
    assert gap.summarise(twenty)["verdict"] == "MEASURED"
    one_opponent = [{"letter": "W", "gap": 500.0, "opponent": "same"} for _ in range(40)]
    assert gap.summarise(one_opponent)["verdict"] == "UNRESOLVED_SMALL_N"


def fixture(episodes, own_letters=None, rows=None):
    board_rows = rows if rows is not None else [
        {"Rank": "1", "TeamId": "1", "TeamName": "Alice", "Score": "3000.0"},
        {"Rank": "300", "TeamId": "2", "TeamName": "Beatrice", "Score": "2200.0"},
        {"Rank": "4000", "TeamId": "3", "TeamName": "Carol", "Score": "1200.0"},
        {"Rank": "2090", "TeamId": "16658365", "TeamName": "OnlyFarms", "Score": "1646.3"},
    ]
    state = {
        "items": [{"kind": "replay", "captured_at": "2026-09-29T00:00:00Z",
                   "summary": {"episode_id": e["episode_id"], "teams": e["teams"],
                               "rewards": e["rewards"],
                               "statuses": e.get("statuses", ["DONE", "DONE"]), "steps": 720}}
                  for e in episodes],
        "own_results": own_letters or {},
    }
    return state, {"row_count": len(board_rows), "rows": board_rows}


def run(tmp_path, state, board):
    state_path = tmp_path / "state.json"
    board_path = tmp_path / "board.json"
    out_path = tmp_path / "out.json"
    state_path.write_text(json.dumps(state), encoding="utf-8")
    board_path.write_text(json.dumps(board), encoding="utf-8")
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "medal_zone_replay_gap.py"),
                           "--state", str(state_path), "--board", str(board_path), "--out", str(out_path)],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    return json.loads(out_path.read_text(encoding="utf-8"))


def test_our_seat_is_found_by_name_and_the_gap_is_taken_from_that_seat(tmp_path):
    # Beatrice is at seat 0 and scored higher: reading seat 0 as ours would report a win of +2000.
    episodes = [
        {"episode_id": 1, "teams": ["OnlyFarms", "Alice"], "rewards": [90000.0, 100000.0]},
        {"episode_id": 2, "teams": ["Beatrice", "OnlyFarms"], "rewards": [100000.0, 98000.0]},
        {"episode_id": 3, "teams": ["Carol", "OnlyFarms"], "rewards": [97000.0, 99000.0]},
        {"episode_id": 4, "teams": ["Alice", "Beatrice"], "rewards": [101000.0, 92000.0]},
    ]
    document = run(tmp_path, *fixture(episodes))
    buckets = document["own_games_by_opponent_bucket"]
    assert buckets["1-100"]["games"] == 1 and buckets["1-100"]["wins"] == 0
    assert buckets["1-100"]["median_gap_coins"] == -10000.0
    assert buckets["101-500"]["games"] == 1 and buckets["101-500"]["wins"] == 0
    assert buckets["101-500"]["median_gap_coins"] == -2000.0
    assert buckets["3001-inf"]["games"] == 1 and buckets["3001-inf"]["wins"] == 1
    assert buckets["3001-inf"]["median_gap_coins"] == 2000.0
    third = document["third_party_medal_zone_matches"]
    assert third["games"] == 1 and third["rows"][0]["winner"] == "Alice"
    assert third["rows"][0]["margin_coins"] == 9000.0


def test_a_self_played_episode_is_reported_as_an_identity_failure_not_as_a_game(tmp_path):
    # fails if self-play is allowed in: it would hand the medal zone a free win or loss.
    episodes = [{"episode_id": 5, "teams": ["OnlyFarms", "OnlyFarms"], "rewards": [99000.0, 98000.0]}]
    document = run(tmp_path, *fixture(episodes))
    assert document["identity_control"]["mismatches"] == 1
    assert document["identity_control"]["bars_bucket_claims"] is True
    assert document["own_games_all"] is None


def test_a_disagreement_with_the_letters_the_observer_recorded_bars_the_buckets(tmp_path):
    episodes = [{"episode_id": 1, "teams": ["OnlyFarms", "Alice"], "rewards": [100000.0, 90000.0]}]
    document = run(tmp_path, *fixture(episodes, own_letters={"56662072": {"1": "L"}}))
    assert document["identity_control"]["mismatches"] == 1
    row = document["identity_control"]["mismatch_rows"][0]
    assert row["recomputed"] == "W" and row["observer_recorded"] == "L"


def test_an_unparsable_summary_is_counted_rather_than_dropped(tmp_path):
    state, board = fixture([{"episode_id": 1, "teams": ["OnlyFarms", "Alice"], "rewards": [1.0, 2.0]}])
    state["items"].append({"kind": "replay", "captured_at": "x", "summary": "{not a dict"})
    document = run(tmp_path, state, board)
    assert document["replay_summaries_unparsed"] == 1
    assert document["replay_summaries_read"] == 1


def test_the_gain_curve_counts_only_the_games_the_extra_cash_actually_flips():
    # fails if the curve compares against the wrong side, or treats a tie as a win.
    rows = [
        {"our_cash": 100000.0, "opponent_cash": 99000.0},   # already a win
        {"our_cash": 99000.0, "opponent_cash": 100000.0},   # flipped by +2000, not by +350
        {"our_cash": 99800.0, "opponent_cash": 100000.0},   # flipped by +350
        {"our_cash": 100000.0, "opponent_cash": 100000.0},  # a draw at +0, a win at +350
    ]
    curve = gap.gain_curve(rows, [350, 2000])
    assert curve["0"]["wins"] == 1 and curve["0"]["draws"] == 1
    assert curve["350"]["wins"] == 3 and curve["350"]["draws"] == 0
    assert curve["2000"]["wins"] == 4
    assert curve["2000"]["win_rate"] == 1.0
    assert curve["350"]["win_rate_change_vs_no_gain"] == 0.5


def test_a_duplicated_team_name_is_not_joined_to_whichever_rank_was_read_last(tmp_path):
    rows = [
        {"Rank": "7", "TeamId": "9", "TeamName": "Alice", "Score": "1.0"},
        {"Rank": "900", "TeamId": "10", "TeamName": "Alice", "Score": "1.0"},
        {"Rank": "2090", "TeamId": "16658365", "TeamName": "OnlyFarms", "Score": "1.0"},
    ]
    episodes = [{"episode_id": 1, "teams": ["OnlyFarms", "Alice"], "rewards": [100.0, 200.0]}]
    document = run(tmp_path, *fixture(episodes, rows=rows))
    assert document["duplicate_name_count"] == 1
    assert document["unjoinable_games"] == 1
    assert document["own_games_by_opponent_bucket"][gap.UNJOINABLE]["games"] == 1
