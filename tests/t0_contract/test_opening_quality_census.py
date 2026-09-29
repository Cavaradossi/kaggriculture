"""Contract tests for the opening-quality census instrument.

The instrument answers one question with no opponent variance: how much money does each staged
package bank by the end of day N when it plays `pass`? These fixtures pin the reading conventions
before any game is run, because every cash claim in this repository that turned out wrong was wrong
in the step/seat pairing, not in the engine.

Convention asserted here, and it is the repository's own step arithmetic (`step = (day-1)*24 + hour`):
day d's settled money is read at step index `d*24` -- the first observation of day d+1, which already
contains every event of day d including the day-boundary settlement. Day 30 reads index 720.
"""
import pytest

from tools.opening_quality_census import (
    action_stream,
    daily_money_curve,
    money_at_day,
    rank_entries,
)


def episode(money_at_index, actions=None, length=None, seats=2):
    """Build an `env.steps`-shaped list: steps[index][seat], money held until the next change."""
    if length is None:
        length = max(money_at_index) + 1
    steps = []
    last = (0, 0)
    for index in range(length):
        if index in money_at_index:
            last = money_at_index[index]
        per_seat = []
        for seat in range(seats):
            step = {"status": "DONE" if index == length - 1 else "ACTIVE",
                    "observation": {"farms": {other: {"money": last[other]}
                                              for other in range(seats)}}}
            if index > 0 and actions and (index, seat) in actions:
                step["action"] = actions[(index, seat)]
            elif index > 0:
                step["action"] = "WAIT"
            per_seat.append(step)
        steps.append(per_seat)
    return steps


def test_money_at_day_reads_the_asked_seat_from_either_side_of_the_observation():
    steps = episode({24: (100, 900), 48: (140, 950)})
    assert money_at_day(steps, seat=0, day=1) == 100
    assert money_at_day(steps, seat=1, day=1) == 900
    assert money_at_day(steps, seat=0, day=2) == 140
    assert money_at_day(steps, seat=0, day=2, from_seat=1) == 140


def test_daily_money_curve_has_one_entry_per_day_and_walks_the_step_multiples():
    steps = episode({24: (100, 900), 48: (250, 950), 72: (400, 990)}, length=73)
    result = daily_money_curve(steps, seat=0, days=3)
    assert result["curve"] == [100, 250, 400]
    assert result["truncated_days"] == []


def test_a_short_episode_clamps_to_the_last_step_and_names_the_missing_days():
    steps = episode({24: (100, 0), 48: (250, 5)}, length=49)
    result = daily_money_curve(steps, seat=0, days=4)
    assert result["curve"] == [100, 250, 250, 250], "a clamped tail must not raise"
    assert result["truncated_days"] == [3, 4]


def test_action_stream_starts_at_step_one_and_never_at_the_initial_observation():
    steps = episode({24: (1, 1)}, actions={(1, 0): "CULTIVATE:WHEAT", (2, 0): "WATER"}, length=6)
    stream = action_stream(steps, seat=0, upto=4)
    assert stream[:3] == ["CULTIVATE:WHEAT", "WATER", "WAIT"]
    assert len(stream) == 4, "one entry per requested step, counted from step 1"


def test_rank_entries_excludes_failed_rows_and_only_marks_the_floor_as_candidate():
    rows = [
        {"entry": "live", "curve": [1000, 2000], "truncated_days": []},
        {"entry": "borrowed", "curve": [1000, 2600], "truncated_days": []},
        {"entry": "noise", "curve": [1000, 2100], "truncated_days": []},
        {"entry": "crashed", "error": "ValueError('boom')"},
    ]
    table = rank_entries(rows, day=2, control="live", floor=500)
    assert table["failed_entries"] == ["crashed"]
    assert table["control_value"] == 2000
    assert {row["entry"]: row["versus_control"] for row in table["table"]} == {
        "borrowed": 600, "noise": 100, "live": 0}
    assert [row["entry"] for row in table["candidates"]] == ["borrowed"], \
        "an edge under the floor must not be turned into a ranking"


def test_an_unplayed_day_is_reported_not_silently_zeroed():
    rows = [{"entry": "live", "curve": [1000], "truncated_days": []}]
    with pytest.raises(ValueError, match="day 5"):
        rank_entries(rows, day=5, control="live", floor=500)
