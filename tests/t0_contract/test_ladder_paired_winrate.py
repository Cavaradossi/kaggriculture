"""Tests for the paired win-rate reader over the ladder cache (§4.53 companion, 2026-09-29).

Why this exists: the official rule is "the actual coin difference in a match does not affect the rating
change - only the win, loss, or tie outcome matters", yet every promotion gate in this repository ranks
bytes by a per-cluster MEDIAN OF COINS. Those two statistics can order the same bytes differently, and
the ~75k recorded ladder games already contain the win/loss/tie answer at zero compute cost.

Fixtures follow the cache's own convention, which is the point of reusing `oss_ladder.cluster_margins`:
`cash` is in SEAT order and `seat` records which seat the row's `left` byte occupied. Writing a mirrored
row by hand is exactly the place where a hand-rolled copy flips a sign, so these tests pin the shape.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import ladder_paired_winrate as lpw


def row(pair_left, pair_right, seed, seat, cash, bad=()):
    return {"left": pair_left, "right": pair_right, "seed": seed, "seat": seat,
            "cash": list(cash), "bad": list(bad)}


def at_seat0(margin):
    """A row where the subject plays seat 0 and finishes `margin` coins ahead."""
    return [1000 + max(margin, 0), 1000 + max(-margin, 0)]


def at_seat1(margin):
    """The mirrored row for the same seed: the subject now sits at seat 1."""
    return [1000 + max(-margin, 0), 1000 + max(margin, 0)]


def cluster(seed, margin):
    return [row("A", "B", seed, 0, at_seat0(margin)), row("A", "B", seed, 1, at_seat1(margin))]


def edge(rows, subject="A", thin=700):
    return lpw.summarise(rows, subject, "B", thin=thin)


def test_a_subject_winning_both_mirrored_seats_is_one_win_and_the_counts_add_up():
    rows = cluster(1, 500) + cluster(2, 500)
    out = edge(rows)
    assert (out["wins"], out["losses"], out["ties"]) == (2, 0, 0)
    assert out["clusters"] == 2 and out["games_counted"] == 4
    assert out["median_margin"] == 500.0


def test_a_seat_mirrored_split_is_a_tie_not_half_a_win():
    # Wins by 400 from seat 0, loses by 400 from seat 1: a seat effect, not a strength difference.
    rows = [row("A", "B", 1, 0, at_seat0(400)), row("A", "B", 1, 1, at_seat1(-400))]
    out = edge(rows)
    assert (out["wins"], out["losses"], out["ties"]) == (0, 0, 1)
    assert out["median_margin"] == 0.0


def test_a_subject_recorded_on_the_right_side_is_normalised_not_sign_flipped_wrong():
    rows = [row("B", "A", 1, 0, [400, 900]), row("B", "A", 1, 1, [900, 400])]
    out = edge(rows)
    assert out["wins"] == 1 and out["median_margin"] == 500.0


def test_clusters_inside_the_thin_band_are_counted_separately():
    # A 300-coin cluster sits inside +/-700, where a flip is cheap; a 3,000-coin cluster does not.
    rows = cluster(1, 300) + cluster(2, 3000)
    out = edge(rows, thin=700)
    assert out["thin_band_clusters"] == 1 and out["thin_band_wins"] == 1
    assert out["decisive_clusters"] == 1


def test_a_cluster_with_one_seat_or_a_bad_row_is_reported_not_silently_dropped():
    rows = [row("A", "B", 1, 0, at_seat0(500)),
            row("A", "B", 2, 0, at_seat0(500)), row("A", "B", 2, 1, at_seat1(500), bad=["illegal"]),
            row("A", "B", 3, 0, at_seat0(500))]
    out = edge(rows)
    assert out["clusters"] == 0, "the only complete cluster carries an error and must not be scored"
    assert out["incomplete_clusters"] == 2
    assert out["rejected_clusters"] == 1


def test_the_win_rate_interval_comes_from_the_reusable_wilson_helper():
    from winrate_gate import wilson_ci
    rows = []
    for seed in range(1, 21):
        rows += cluster(seed, 500 if seed % 2 else -500)
    out = edge(rows)
    assert (out["wins"], out["losses"]) == (10, 10)
    assert out["ci95"] == [round(value, 4) for value in wilson_ci(10, 20)]


def test_edges_are_reported_per_opponent_and_never_pooled_across_opponents():
    # Pooling two opponents' clusters into one win rate is the mistake `docs/CLOSED_AXES.md` already
    # records ("two edges do not imply a third"), so the reader keeps them apart.
    rows = cluster(1, 500) + [row("A", "C", 1, 0, at_seat0(-500)), row("A", "C", 1, 1, at_seat1(-500))]
    out = lpw.summarise_all(rows, "A", thin=700)
    assert sorted(out) == ["vs_B", "vs_C"]
    assert out["vs_B"]["wins"] == 1 and out["vs_C"]["losses"] == 1
