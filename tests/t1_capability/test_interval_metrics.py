from __future__ import annotations

import pytest

from tools.interval_metrics import interval_gate_ok, pinball, quantile, winkler


def test_quantile_interpolates_and_validates_probability():
    assert quantile([0, 10, 20], 0.25) == 5.0
    assert quantile([], 0.5) == 0.0
    with pytest.raises(ValueError):
        quantile([1], 1.1)


def test_pinball_and_winkler_penalize_misses():
    assert pinball(10, 8, 0.9) == pytest.approx(1.8)
    assert winkler(5, 0, 10) == 10.0
    assert winkler(12, 0, 10, alpha=0.2) == 30.0
    with pytest.raises(ValueError):
        winkler(5, 10, 0)


def test_interval_gate_reports_each_failed_dimension():
    gates = {
        "validation": {
            "interval_score_max_frac_of_persistence": 0.9,
            "coverage_min": 0.8,
            "width_max_frac_of_persistence": 1.25,
        }
    }
    persistence = {"interval_score": 10.0, "coverage": 0.7, "mean_width": 4.0}
    passing = {"interval_score": 8.0, "coverage": 0.8, "mean_width": 5.0}
    assert interval_gate_ok(passing, persistence, gates) == (True, [])

    failing = {"interval_score": 10.0, "coverage": 0.6, "mean_width": 6.0}
    assert interval_gate_ok(failing, persistence, gates) == (
        False,
        ["interval_score", "coverage", "width"],
    )
