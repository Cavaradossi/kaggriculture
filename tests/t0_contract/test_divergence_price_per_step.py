"""Tests for the step-price calibration (CARD-ACTION-DIVERGENCE-IN-THIN-LOSSES-20260929).

The clone games are a natural A/A pair: two seats chose the same multiset on every one of 720 steps, so
whatever their coins differ by is the engine's own seat asymmetry, not a policy difference. That anchors
the zero point, and the regression of |gap| on the number of divergent steps says what one differing
decision is worth on the observed field.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import divergence_price_per_step as price


def _row(gap, divergent):
    return {"gap_ours_minus_theirs": gap, "steps": 720,
            "agreement_overall": (720 - divergent) / 720.0}


def test_divergent_steps_are_counted_from_the_agreement_and_the_step_total():
    assert price.divergent_steps(_row(0.0, 202)) == 202
    assert price.divergent_steps(_row(0.0, 0)) == 0


def test_the_anchor_is_the_widest_absolute_gap_among_identical_play_games():
    rows = [_row(0.0, 0), _row(-100.0, 0), _row(0.0, 0), _row(250.0, 5)]
    assert price.identical_play_anchor(rows) == {"games": 3, "max_abs_gap": 100.0, "gaps": [0.0, -100.0, 0.0]}


def test_price_per_step_is_a_median_of_ratios_and_reports_its_sample():
    """A median of per-game ratios survives the handful of games where a tiny difference rides on many steps.

    Ratios here are 2, 10 and 50 coins per step, so a mean would report 20.7 and a median must report 10.
    """
    rows = [_row(-200.0, 100), _row(-1000.0, 100), _row(-5000.0, 100)]
    out = price.price_per_step(rows)
    assert out["n"] == 3
    assert out["coins_per_divergent_step_median"] == 10.0
    assert out["coins_per_divergent_step_mean"] > 20.0
    assert out["games_with_no_divergent_step_are_excluded"] == 0


def test_a_game_that_chose_identically_cannot_contribute_a_ratio():
    out = price.price_per_step([_row(-100.0, 0), _row(-1000.0, 100)])
    assert out["games_with_no_divergent_step_are_excluded"] == 1
    assert out["n"] == 1 and out["coins_per_divergent_step_median"] == 10.0


def test_the_calibration_states_what_it_cannot_separate():
    """Divergent steps are a property of the pair, not of us, so the number is not a difficulty score."""
    caveats = " ".join(price.CAVEATS)
    assert "not" in caveats.lower()
