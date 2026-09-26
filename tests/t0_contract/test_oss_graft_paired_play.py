"""The paired harness must refuse a half-played cluster and must read 0.0 for identical arms."""
import pytest

from tools import oss_graft_paired_play as harness


def row(arm, seed, seat, cash, examiner="EX"):
    return {"arm": arm, "seed": seed, "seat": seat, "candidate_cash": cash,
            "examiner_cash": 1000.0, "examiner": examiner, "error_turns": 0, "turns": 719,
            "seconds": 1.0, "counters": {}}


def test_a_cluster_missing_a_seat_is_refused_instead_of_being_average_into_a_result():
    rows = [row("candidate", 1, 0, 900), row("candidate", 1, 1, 910), row("control", 1, 0, 905)]
    with pytest.raises(RuntimeError, match="missing a seat"):
        harness.paired_differences(rows, "EX")


def test_both_seats_are_one_observation_not_two():
    rows = [row("candidate", 1, 0, 900), row("candidate", 1, 1, 910),
            row("control", 1, 0, 900), row("control", 1, 1, 910)]
    differences = harness.paired_differences(rows, "EX")
    assert differences == [0.0]


def test_identical_arms_read_exactly_zero_and_the_summary_says_so():
    rows = []
    for seed in (1, 2):
        for seat in (0, 1):
            rows.append(row("candidate", seed, seat, 1234.0))
            rows.append(row("control", seed, seat, 1234.0))
    statistics = harness.summary(harness.paired_differences(rows, "EX"))
    assert statistics["clusters"] == 2
    assert statistics["mean_paired_cash_difference"] == 0.0
    assert statistics["exactly_zero_clusters"] == 2
    assert statistics["positive_clusters"] == 0


def test_a_one_sided_bound_is_reported_for_a_cluster_spread():
    statistics = harness.summary([-2.0, -255.0, 11.0, 75.0])
    assert statistics["clusters"] == 4
    assert statistics["mean_paired_cash_difference"] == -42.8
    assert statistics["one_sided_95_lower_bound"] < statistics["mean_paired_cash_difference"]
