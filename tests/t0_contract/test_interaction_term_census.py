"""Known-answer tests for tools/interaction_term_census.py.

The census is only honest if a triangle it calls additive really sums and a triangle it calls violated is
violated by the amount that was put in. Both are pinned on synthetic caches, and the band split is pinned
because a triangle closed across two bands is a different claim from one closed inside a single run.
"""
from __future__ import annotations

import json
from pathlib import Path

from tools import interaction_term_census as C

A, B, XC = "aaa", "bbb", "ccc"


def rows_for(seed, ab, bc, ac):
    """One cluster of three pairs, each played on both mirrored seats, with margins ab/bc/ac."""
    out = []
    for left, right, margin in ((A, B, ab), (B, XC, bc), (A, XC, ac)):
        for seat in (0, 1):
            # `cash` is indexed by absolute seat and `seat` says which seat the row's left player held.
            cash = [1000 + margin, 1000] if seat == 0 else [1000, 1000 + margin]
            out.append({"left": left, "right": right, "seed": seed, "seat": seat,
                        "cash": cash, "bad": []})
    return out


def edges(seed, offset_on_ac=0):
    ab, bc = 100 * (seed % 3), 50 * (seed % 4)
    return ab, bc, ab + bc + offset_on_ac


def test_an_additive_triangle_is_not_a_violation():
    rows = [r for s in range(1, 17) for r in rows_for(s, *edges(s))]
    got = C.census(rows, [A, B, XC], min_clusters=16)
    assert len(got) == 1
    assert got[0]["clusters"] == 16
    assert abs(got[0]["residual_median_coins"]) < 1e-9
    assert got[0]["violation_at_two_standard_errors"] is False


def test_a_shifted_edge_is_a_violation_of_the_shifted_amount():
    rows = [r for s in range(1, 17) for r in rows_for(s, *edges(s, offset_on_ac=-900))]
    got = C.census(rows, [A, B, XC], min_clusters=16)
    assert got[0]["residual_median_coins"] == 900.0
    assert got[0]["violation_at_two_standard_errors"] is True


def test_a_triangle_split_across_two_seed_runs_is_counted_twice():
    rows = [r for s in list(range(1, 17)) + list(range(200, 216)) for r in rows_for(s, *edges(s))]
    got = C.census(rows, [A, B, XC], min_clusters=16)
    assert [g["band"] for g in got] == ["1-16", "200-215"]


def test_an_incomplete_triangle_is_not_reported():
    rows = [r for s in range(1, 17) for r in rows_for(s, 100, 50, 150)]
    rows = [r for r in rows if (r["left"], r["right"]) != (A, XC)]
    assert C.census(rows, [A, B, XC], min_clusters=16) == []
    assert json.dumps(C.contiguous_runs(set())) == "[]"
