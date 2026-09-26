"""Who sits where, and what a duplicate candidate can claim.

The paired gate decides promotion, so two properties must hold before anyone
promises an "independent closed-loop check":

1. the seat swap the gate documents actually reaches the engine, and the reward
   it returns is read from the candidate's own row;
2. a candidate that is the same file as its opponent scores exactly no edge, so
   an exact or behaviour-equivalent artifact can never be promoted by this gate.
"""
import os

import pytest

from tools.winrate_gate import (ROOT, classify_verdict, run_file_games, run_game,
                                seed_cluster_summary, wilson_ci)

PRODUCTION_ENTRY = os.path.join(ROOT, "main.py")
LAND_PRICE = 1000.0
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _seat_recording_land_buyer(seats_seen):
    """Buy the first paid quadrant once, and remember which seat ran this agent.

    One purchase against an opponent that never spends makes the final balance
    gap exactly the land price, so a mix-up between "which row is the candidate"
    and "which seat bought land" cannot hide.
    """
    def agent(observation, _configuration):
        seats_seen.append(observation.get("player"))
        market = [["BUY_LAND"]] if len(seats_seen) == 1 else []
        return {"farmer": ["PASS"], "hands": [], "market": market}
    return agent


def _always_pass(_observation, _configuration):
    return PASS_ACTION


def test_seat_swap_reaches_the_engine_and_rewards_come_from_the_candidates_seat():
    for candidate_first in (True, False):
        expected_seat = 0 if candidate_first else 1
        seats_seen = []
        candidate_reward, opponent_reward, status = run_game(
            _always_pass, 0, candidate_first, _seat_recording_land_buyer(seats_seen))
        assert status == "DONE"
        assert set(seats_seen) == {expected_seat}, (
            f"candidate_first={candidate_first}: the engine ran the candidate from "
            f"seat {sorted(set(seats_seen))}, not {expected_seat}")
        assert candidate_reward - opponent_reward == -LAND_PRICE, (
            f"candidate_first={candidate_first}: the seat that spent the land price "
            "is not the seat the gate reads the candidate reward from")


def _no_edge_verdicts(mean_reward, min_reward, clusters):
    """Every verdict this gate can reach for a candidate with no measured edge."""
    low, high = wilson_ci(clusters["paired_score"] * clusters["n"], clusters["n"])
    return [classify_verdict(low, high, mean_reward, min_reward, 0, gate_policy=policy)
            for policy in ("legacy", "winrate_primary")]


def _assert_reports_no_edge(games):
    report = seed_cluster_summary(games)
    assert [row["margin_sum"] for row in report["rows"]] == [0.0] * report["n"]
    assert report["paired_score"] == 0.5
    assert report["wins"] == report["losses"] == 0
    rewards = [candidate_reward for _seed, candidate_reward, _o, _s in games]
    assert _no_edge_verdicts(sum(rewards) / len(rewards), min(rewards), report) == \
        ["INCONCLUSIVE", "INCONCLUSIVE"]


def test_two_identical_seatings_of_one_seed_carry_no_independent_signal():
    """Fast guard: `pytest -q` deselects promotion, so the rule needs a cheap twin."""
    games = [(seed, 61000.0, 61000.0, "DONE")
             for seed in (0, 1) for _seat in (True, False)]
    _assert_reports_no_edge(games)


@pytest.mark.promotion
def test_production_entry_against_itself_reports_no_edge():
    """End-to-end: the shipped package matched against its own file cannot promote.

    Eight seeds and the seat-symmetry argument are recorded in
    src/agent/experiments/results/winrate_gate_seat_identity_20260924/.
    """
    games = run_file_games(PRODUCTION_ENTRY, PRODUCTION_ENTRY, [0], [True, False])
    assert [status for _seed, _c, _o, status in games] == ["DONE", "DONE"]
    for _seed, candidate_reward, opponent_reward, _status in games:
        assert candidate_reward == opponent_reward
    _assert_reports_no_edge(games)
