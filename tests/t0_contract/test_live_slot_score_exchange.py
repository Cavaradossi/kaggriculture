"""Tests for the pooled score-exchange instrument (CARD-LIVE-SLOT-SCORE-EXCHANGE-20260929).

The instrument is allowed to make exactly two claims, and each has a test that fails when the code
stops supporting it: a package that played no games between two readings must be reported as idle
with its change measured (not assumed to be zero), and the per-game exchange rate must be fitted
only over pairs where games were added, against the held win rate measured in the later reading.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import live_slot_score_exchange as ex


def _panel(captured, rows):
    return {"captured_at": captured, "ranked": rows}


def _row(sub, score, games, held):
    return {"submission_id": str(sub), "public_score_now": score, "public_games": games,
            "win_rate_held": held}


def test_a_package_with_no_new_games_is_idle_and_its_change_is_measured_not_assumed():
    readings = [_panel("2026-09-28T00:00:00+00:00", [_row(500, 1700.0, 80, 0.50)]),
                _panel("2026-09-28T06:00:00+00:00", [_row(500, 1700.0, 80, 0.50)]),
                _panel("2026-09-28T12:00:00+00:00", [_row(500, 1712.5, 80, 0.50)])]
    summary = ex.summarise(ex.pairs(readings))
    assert summary["idle_pairs"] == 2
    assert summary["idle_abs_change_max"] == 12.5, "an idle package that moved must be visible, not silent"
    assert summary["active_pairs"] == 0
    assert summary["fit"] is None


def test_the_exchange_rate_is_fitted_only_over_pairs_that_added_games():
    # two packages, exact line points-per-game = 7.5 x (held win rate - 0.5):
    # strong package held 0.70 adds 3 games and gains 4.5 points, weak one held 0.30 adds 3 and loses 4.5.
    readings = []
    for step, hour in enumerate((0, 6, 12)):
        readings.append(_panel("2026-09-28T%02d:00:00+00:00" % hour, [
            _row(600, 1500.0 + 4.5 * (step + 1), 30 + 3 * (step + 1), 0.70),
            _row(601, 1500.0 - 4.5 * (step + 1), 30 + 3 * (step + 1), 0.30)]))
    readings.append(_panel("2026-09-28T18:00:00+00:00", [_row(602, 1200.0, 40, 0.50)]))
    summary = ex.summarise(ex.pairs(readings))
    assert summary["active_pairs"] == 4, summary
    assert summary["idle_pairs"] == 0
    fit = summary["fit"]
    assert abs(fit["slope"] - 7.5) < 1e-9, fit
    assert abs(fit["intercept"]) < 1e-9, fit
    # the reading where a submission appears for the first time contributes no pair
    assert all(p["submission_id"] in (600, 601) for p in ex.pairs(readings))


def test_a_submission_missing_from_one_reading_does_not_make_a_pair():
    readings = [_panel("2026-09-28T00:00:00+00:00", [_row(800, 1500.0, 30, 0.50)]),
                _panel("2026-09-28T06:00:00+00:00", [_row(801, 1500.0, 30, 0.50)])]
    assert ex.pairs(readings) == []
