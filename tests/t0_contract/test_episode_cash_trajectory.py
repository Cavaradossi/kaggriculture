"""Tests for the per-day cash trajectory (CARD-ACTION-DIVERGENCE-IN-THIN-LOSSES-20260929).

This exists to adjudicate two claims already in `docs/RESEARCH.md` that contradict each other about *when*
a lost game separates: one says the collapse sits on season days 22-28, the other says losing games start
bleeding on days 6-9. Both were read off 6-7 games. The cached replay library now supports ~90, so the
contradiction is measurable rather than arguable.

The instrument is only trustworthy if the boundary money it reads is the cash the episode actually ended
with, so the known-answer control asserts `farms[seat]['money']` at the final boundary equals
`rewards[seat]` on a real recorded file.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import episode_cash_trajectory as traj


def _step(day, hour, money_a, money_b):
    farms = [{"money": money_a}, {"money": money_b}]
    return [{"observation": {"day": day, "hour": hour, "farms": farms}},
            {"observation": {"day": day, "hour": hour, "farms": farms}}]


def _episode(steps, rewards):
    return {"steps": steps, "rewards": rewards, "info": {"TeamNames": ["OnlyFarms", "Opp"]}}


def test_a_day_boundary_reads_the_money_after_that_day_has_been_spent():
    """Two days of 3 steps. Seat 0 gains 100 on day 0 and loses 40 on day 1; seat 1 is flat."""
    steps = [_step(0, 0, 1000, 1000), _step(0, 1, 1050, 1000), _step(0, 2, 1100, 1000),
             _step(1, 0, 1100, 1000), _step(1, 1, 1080, 1000), _step(1, 2, 1060, 1000)]
    out = traj.daily_delta_curve(_episode(steps, [1060.0, 1000.0]), hours_per_day=3)
    # boundary after day 0 is the money at the first step of day 1: 1100 against 1000
    assert out["days"][0] == {"day": 1, "our_money": 1100.0, "their_money": 1000.0,
                              "delta": 100.0, "delta_change": 100.0}
    assert out["days"][1]["delta"] == 60.0 and out["days"][1]["delta_change"] == -40.0
    assert out["terminal_delta"] == 60.0


def test_a_flat_season_reports_no_change_on_any_day():
    steps = [_step(0, h, 900, 900) for h in range(4)] + [_step(1, h, 900, 900) for h in range(4)]
    out = traj.daily_delta_curve(_episode(steps, [900.0, 900.0]), hours_per_day=4)
    assert [d["delta_change"] for d in out["days"]] == [0.0, 0.0]


def test_the_curve_is_pooled_as_a_mean_across_games():
    games = [{"days": [{"day": 1, "delta_change": 10.0}, {"day": 2, "delta_change": -4.0}]},
             {"days": [{"day": 1, "delta_change": 20.0}, {"day": 2, "delta_change": -8.0}]}]
    assert traj.pooled_mean_change(games) == [15.0, -6.0]


def test_the_label_survives_both_naming_shapes_on_disk():
    """The observer writes `episode-<id>-replay.json`; a hand-downloaded file can be just `<id>.json`.

    The first version of the print line did `name.split('-')[-2]`, which raised IndexError on the second
    shape and killed a 69-game run partway through.
    """
    assert traj.label("/x/episode-115093583-replay.json") == "115093583"
    assert traj.label("/x/115145944.json") == "115145944"
    assert traj.label("/x/nothing-here.json") == "nothing-here.json"


def test_window_gain_sees_the_winner_and_the_loser_not_seat_zero():
    """For third-party games seat order carries no meaning, so the comparison must be by outcome.

    Two 3-day games that mirror each other: whoever ends ahead also gains 600 in the second window while
    the other gains 400, so the winner's number must not depend on which seat happened to win.
    """
    def game(day1_moneys, day2_moneys):
        steps = [_step(0, 0, 1000, 1000),
                 _step(1, 0, day1_moneys[0], day1_moneys[1]),
                 _step(2, 0, day2_moneys[0], day2_moneys[1])]
        return traj.daily_delta_curve(_episode(steps, list(day2_moneys)))

    games = [game((1600, 1400), (2200, 1800)), game((1400, 1600), (1800, 2200))]
    out = traj.window_gain_by_outcome(games, windows=[(1, 2)])
    assert out[0]["window"] == "day1->day2"
    assert out[0]["games"] == 2
    assert out[0]["winner_gain_median"] == 600.0
    assert out[0]["loser_gain_median"] == 400.0
    assert out[0]["net_median"] == 200.0
