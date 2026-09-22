"""Contract tests for the paired-cash screen behind CARD-SOLD-UNIT-DOMINANCE-CENSUS gate G2.

G2 spends the last of the card's game budget, so the arithmetic and the refusal paths are pinned here
instead of being discovered in a finished run: the screen must fail closed when an examiner's bytes are
not the bytes the preregistration pinned, must reject an arm that was never registered, and must report
a known answer for the one statistic a decision is made on.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import sold_unit_cash_screen as screen  # noqa: E402
from tools import sold_unit_revenue_decomposition as decompose  # noqa: E402


def test_an_examiner_whose_bytes_left_the_registered_pin_stops_the_screen():
    """The examiners are a preregistration choice, so a drifted fixture is a hard stop, not a warning."""
    original = screen.committed_blob_sha256
    screen.committed_blob_sha256 = lambda relative: "0" * 64
    try:
        raise_expected = False
        try:
            screen.frozen_examiners()
        except SystemExit as refused:
            raise_expected = "drifted from the registered pin" in str(refused)
        assert raise_expected, "a drifted examiner must be refused by name"
    finally:
        screen.committed_blob_sha256 = original


def test_the_registered_examiner_set_is_two_thirds_of_a_pair_and_exists_in_git():
    examiners = screen.frozen_examiners()
    assert len(examiners) == 2
    for examiner in examiners:
        assert os.path.isfile(examiner["path"])
        assert len(examiner["committed_blob_sha256"]) == 64


def test_an_arm_the_census_never_registered_cannot_be_screened():
    raise_expected = False
    try:
        screen.survivor_arm(os.path.join(ROOT, "main.py"), "invented_arm")
    except SystemExit as refused:
        raise_expected = "not a single registered arm" in str(refused)
    assert raise_expected


def test_the_paired_statistic_reports_the_answer_it_was_handed():
    """Hand-checked arithmetic on four cluster differences: mean 25, deviations 75/-75/0/0."""
    stats = screen.paired_statistics([100.0, -50.0, 25.0, 25.0])
    assert stats["clusters"] == 4
    assert stats["mean_paired_cash_difference"] == 25.0
    assert stats["cluster_standard_deviation"] == 61.2
    assert stats["standard_error"] == 30.6
    assert stats["one_sided_95_lower_bound"] == -25.4
    assert (stats["positive_on_clusters"], stats["exactly_zero_on_clusters"],
            stats["negative_on_clusters"]) == (3, 0, 1)


def test_a_bound_that_cannot_clear_zero_cannot_pass_the_screen():
    """Meaningful but not yet resolvable: clusters that average positive and straddle zero."""
    assert screen.paired_statistics([100.0, -50.0, 25.0, 25.0])["one_sided_95_lower_bound"] <= 0
    resolved = screen.paired_statistics([100.0, 100.0, 100.0, 100.0])
    assert resolved["cluster_standard_deviation"] == 0.0
    assert resolved["one_sided_95_lower_bound"] == 100.0


def cell(candidate_cash, parent_cash):
    return {"examiner": "a", "seat": 0, "candidate_cash": candidate_cash,
            "parent_cash": parent_cash,
            "paired_cash_difference": candidate_cash - parent_cash,
            "delivered_revenue_difference": candidate_cash - parent_cash,
            "implied_spend_difference": 0.0,
            "wheat_units_delivered_candidate": 3, "wheat_units_delivered_parent": 1}


def seated_pair(first, second):
    """Four cells: two seatings of the same examiner, each recorded once as its own cell."""
    return [dict(first, seat=0), dict(second, seat=1), dict(first, seat=0), dict(second, seat=1)]


def cluster(seed, cells):
    return {"seed": seed, "cells": cells, "all_cells_ran": len(cells) == screen.CELLS_PER_CLUSTER,
            "every_status_done": True, "worst_coin_reconciliation_gap": 0.0,
            "cluster_mean_paired_cash_difference": 1.0 if cells else 0.0}


def test_an_incomplete_cluster_is_never_counted_as_an_observation():
    complete = cluster(1, seated_pair(cell(1000.0, 900.0), cell(1000.0, 900.0)))
    partial = cluster(2, [cell(1000.0, 900.0)])
    assert screen.cluster_differences([complete]) == [1.0]
    assert screen.cluster_differences([complete, partial]) == [1.0]


def test_the_seat_swap_is_reported_as_fact_rather_than_assumption():
    """The preregistration runs both seats; the screen has to say whether that bought anything."""
    agreeing = screen.seat_symmetry(
        [cluster(1, seated_pair(cell(1000.0, 900.0), cell(1000.0, 900.0)))])
    assert (agreeing["seat_pairs"], agreeing["pairs_that_agree_to_the_coin"]) == (1, 1)
    assert agreeing["seating_carries_independent_information"] is False
    differing = screen.seat_symmetry(
        [cluster(2, seated_pair(cell(1000.0, 900.0), cell(1000.0, 800.0)))])
    assert differing["seating_carries_independent_information"] is True
    assert screen.seat_symmetry([cluster(3, [cell(1000.0, 900.0)])])["seat_pairs"] == 0


def test_the_seed_span_is_inclusive_at_both_ends():
    assert screen.parse_seed_span("7-9") == [7, 8, 9]
    assert screen.parse_seed_span("7") == [7]


def test_the_revenue_split_adds_back_up_to_the_coin_it_explains():
    """Units at the old price, old volume at the new price, and the cross term, with nothing lost."""
    rows = decompose.product_rows({"WOOL": {"units": 300, "revenue": 75000.0}},
                                  {"WOOL": {"units": 250, "revenue": 50000.0}})
    row = rows[0]
    assert (row["units_change"], row["revenue_change"]) == (50, 25000.0)
    assert row["earned_by_extra_units"] == 10000.0
    assert row["earned_by_price_path"] == 12500.0
    assert row["interaction"] == 2500.0
    assert round(row["earned_by_extra_units"] + row["earned_by_price_path"]
                 + row["interaction"], 6) == row["revenue_change"]
    lost = decompose.product_rows({}, {"WHEAT": {"units": 4, "revenue": 100.0}})[0]
    assert lost["units_change"] == -4
    assert lost["mean_price_candidate"] == 0.0


def test_the_planned_cluster_count_fits_the_registered_game_ceiling():
    """G2's budget is spent in clusters of eight games, so the plan has to be checked before playing."""
    planned_clusters = len(screen.parse_seed_span(screen.DEFAULT_SEED_SPAN))
    spent_before_playing = (planned_clusters * screen.GAMES_PER_CLUSTER + 4
                            + screen.WIRING_GAMES_SPENT_BEFORE_THE_RUN)
    assert spent_before_playing <= screen.GAME_CEILING, spent_before_playing
    assert screen.GAMES_PER_CLUSTER == 2 * screen.CELLS_PER_CLUSTER
