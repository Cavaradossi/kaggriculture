"""The chassis-side idle-cash counter added by CARD-CHASSIS-SLACK-CENSUS-20260923.

The tool originally reported idle capital for the parent seat only, which answers "does
our entry sit on money it cannot spend" but not the same question about the package we
would have to build on. These tests pin that the counter reads the seat it is handed,
and pin the day-boundary reading rule the card's pass rule depends on.
"""
import pytest

from tools.idle_feed_census import COUNTERS, TURNS_PER_DAY, idle_cash_days, summarise


def synthetic_steps(seat_day_moneys, days=3):
    """A step list whose per-seat cash holds one value per day."""
    steps = []
    for day in range(days):
        for _ in range(TURNS_PER_DAY):
            frame = [{"observation": {"farms": [
                         {"money": seat_day_moneys[seat][day]} if seat_index == seat
                         else {"money": 0.0} for seat_index in range(2)]},
                         "action": {}, "status": "RUNNING", "reward": 0.0}
                     for seat in range(2)]
            steps.append(frame)
    steps[-1][0]["status"] = steps[-1][1]["status"] = "DONE"
    return steps


def build_split(seat_day_spends):
    return {"days": {str(seat): {str(day): {"spend_total": -spend}
                                 for day, spend in enumerate(spends)}
                     for seat, spends in seat_day_spends.items()}}


def test_the_idle_window_uses_the_given_seat_spend_column():
    rich = [9000.0, 9000.0, 9000.0]
    steps = synthetic_steps([rich, rich])
    split = build_split({0: [10.0, 900.0, 10.0], 1: [900.0, 10.0, 900.0]})
    assert idle_cash_days(steps, 0, split)["days"] == [0, 2]
    assert idle_cash_days(steps, 1, split)["days"] == [1]


def test_a_day_opens_at_the_previous_step_s_cash_so_a_dip_carries_backwards():
    """Pinned so a reader knows which days the definition can and cannot name idle."""
    steps = synthetic_steps([[9000.0, 100.0, 9000.0], [9000.0, 9000.0, 9000.0]])
    split = build_split({0: [10.0, 10.0, 10.0], 1: [10.0, 10.0, 10.0]})
    assert idle_cash_days(steps, 0, split)["days"] == [0], (
        "day 1 is excluded by its own low cash and day 2 by the low cash it opened on")
    assert idle_cash_days(steps, 1, split)["days"] == [0, 1, 2]


def _record(seed, parent_idle, chassis_idle, chassis_short=0.0):
    chassis_census = dict.fromkeys(COUNTERS, 0.0)
    chassis_census["wheat_pickup_short_units_purchasable"] = chassis_short
    return {"seed": seed, "parent_seat": 0, "parent_reward": 100.0, "chassis_reward": 90.0,
            "statuses": ["DONE", "DONE"], "cash_checks": {"daily_identity_ok": True},
            "parent_census": dict.fromkeys(COUNTERS, 0.0), "chassis_census": chassis_census,
            "idle_cash_days": {"days": parent_idle, "definition": "x"},
            "chassis_idle_cash_days": {"days": chassis_idle, "definition": "x"}}


def test_summary_keeps_parent_and_chassis_idle_days_apart():
    report = summarise([_record(1, [12, 13], []), _record(2, [], [9]),
                        _record(3, [], [4, 5], 3.0)])
    assert report["idle_cash_days_parent"] == [12, 13]
    assert report["idle_cash_days_chassis"] == [4, 5, 9]
    assert report["clusters_with_chassis_idle_day"] == [2, 3], (
        "a cluster whose only idle capital belongs to the parent is not chassis slack")


def test_an_idle_chassis_day_without_a_blocked_unit_carries_no_slack_units():
    report = summarise([_record(1, [], [4, 5], 0.0)])
    assert report["per_cluster"]["chassis"]["wheat_pickup_short_units_purchasable"] == 0.0
