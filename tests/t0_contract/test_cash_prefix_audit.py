"""Pin the cash-prefix reader before any candidate is scored on it.

The reader is what turns an affordability argument into a measurement, so these cases are about the
shapes that would otherwise be silently wrong: which step opens a day, whether a dip inside a day is
seen at all when the day closes solvent, and whether a failed identity is counted rather than averaged
away.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.cash_prefix_audit import daily_prefix, first_unsolvent_step  # noqa: E402


def steps_for(seat_cash_by_step, other_cash=0.0):
    """One row per step. A seat's cash sits at that seat's index in farms, for every viewer."""
    rows = []
    for index, cash in enumerate(seat_cash_by_step):
        observation = {"observation": {"farms": [{"money": cash}, {"money": other_cash}]},
                       "step": index}
        rows.append([dict(observation), dict(observation)])
    return rows


def test_a_day_opens_at_the_last_step_of_the_previous_day():
    rows = steps_for([100, 120, 90, 400, 380])
    days = daily_prefix(rows, seat=0, turns_per_day=2)
    assert days[0]["opening"] == 100 and days[0]["closing"] == 120
    assert days[1]["opening"] == 120 and days[1]["closing"] == 400
    assert days[2]["opening"] == 400 and days[2]["closing"] == 380


def test_a_dip_inside_the_day_is_seen_even_when_the_day_closes_solvent():
    rows = steps_for([500, -40, 2600])
    days = daily_prefix(rows, seat=0, turns_per_day=3)
    assert days[0]["closing"] == 2600
    assert days[0]["lowest"] == -40
    assert days[0]["spent_since_open"] == 540
    assert first_unsolvent_step(days) == 0


def test_a_season_that_never_dips_reports_no_unsolvent_day():
    days = daily_prefix(steps_for([3000, 2800, 5000, 9000]), seat=0, turns_per_day=2)
    assert first_unsolvent_step(days) is None


def test_the_reader_follows_the_seat_it_was_asked_about_not_the_other_one():
    rows = steps_for([700, 700], other_cash=1300)
    assert daily_prefix(rows, seat=0, turns_per_day=2)[0]["closing"] == 700
    assert daily_prefix(rows, seat=1, turns_per_day=2)[0]["closing"] == 1300
