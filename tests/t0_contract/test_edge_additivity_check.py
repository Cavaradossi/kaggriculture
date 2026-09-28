"""Known-answer tests for tools/edge_additivity_check.py.

The reader has to get two things right or the additivity verdict is meaningless: the margin must be
taken from the seat the cache row says the left player held (the ladder stores cash by absolute seat),
and a row stored under the reversed file name must come out as first minus second, not second minus
first. Both are pinned here with synthetic bands whose margins are additive by construction, and once
with a deliberate offset.
"""
from __future__ import annotations

import json
from pathlib import Path

from tools import edge_additivity_check as E

A, B, C = "aaa", "bbb", "ccc"


def write_pair(cache, first, second, seed, seat, margin):
    """Both mirrored seats of one game, where `first` beats `second` by `margin`."""
    for play_seat in (seat, 1 - seat):
        cash = [0, 0]
        cash[play_seat] = 1000 + margin
        cash[1 - play_seat] = 1000
        row = {"left": first, "right": second, "seed": seed, "seat": play_seat, "cash": cash, "bad": []}
        (cache / ("%s__%s__%d__%d.json" % (first, second, seed, play_seat))).write_text(
            json.dumps(row), encoding="utf-8")


def build(cache, offset_for_ac=0):
    for seed in range(1, 7):
        ab = 100 * seed
        bc = 50 * seed
        write_pair(cache, A, B, seed, seed % 2, ab)
        write_pair(cache, C, B, seed, (seed + 1) % 2, -bc)      # stored reversed: c-b = -bc
        write_pair(cache, A, C, seed, (seed + 1) % 2, ab + bc + offset_for_ac)


def test_margins_read_through_the_seat_and_stay_oriented(tmp_path: Path):
    build(tmp_path)
    ab = E.margins((A, B), 1, 6, str(tmp_path))
    bc = E.margins((B, C), 1, 6, str(tmp_path))
    ac = E.margins((A, C), 1, 6, str(tmp_path))
    assert ab == {s: 100.0 * s for s in range(1, 7)}
    assert bc == {s: 50.0 * s for s in range(1, 7)}
    assert ac == {s: 150.0 * s for s in range(1, 7)}


def test_an_additive_triangle_reports_additive(tmp_path: Path):
    build(tmp_path)
    out = E.check({"a_b": (A, B), "b_c": (B, C), "a_c": (A, C)}, 1, 6, str(tmp_path), "synthetic")
    assert out["shared_clusters"] == 6
    assert out["verdict"] == "ADDITIVE"
    assert abs(out["additivity_residual"]["median_implied_minus_actual"]) < 1e-6


def test_a_shifted_third_edge_is_a_violation(tmp_path: Path):
    build(tmp_path, offset_for_ac=700)
    out = E.check({"a_b": (A, B), "b_c": (B, C), "a_c": (A, C)}, 1, 6, str(tmp_path), "shifted")
    assert out["verdict"] == "NOT_ADDITIVE"
    assert out["additivity_residual"]["significant_violation"] is True
    assert abs(out["additivity_residual"]["median_implied_minus_actual"] + 700.0) < 1e-6, (
        "the residual is implied minus actual, so an inflated a-c edge reads negative")


def test_a_pair_without_shared_seeds_is_not_called_additive(tmp_path: Path):
    build(tmp_path)
    for seed in range(2, 7):
        for seat in (0, 1):
            (tmp_path / ("%s__%s__%d__%d.json" % (A, C, seed, seat))).unlink()
    out = E.check({"a_b": (A, B), "b_c": (B, C), "a_c": (A, C)}, 1, 6, str(tmp_path), "sparse")
    assert out["verdict"] == "INSUFFICIENT_SHARED_CLUSTERS"


def test_a_bad_row_is_dropped_not_counted_as_a_win(tmp_path: Path):
    """One crashed game has frozen cash, so letting it through hands the opponent a large win."""
    build(tmp_path)
    for seat in (0, 1):
        path = tmp_path / ("%s__%s__%d__%d.json" % (A, C, 3, seat))
        row = json.loads(path.read_text(encoding="utf-8"))
        row["bad"] = ["timeout"]
        row["cash"] = [99999, 0] if seat == 0 else [0, 99999]
        path.write_text(json.dumps(row), encoding="utf-8")
    ac = E.margins((A, C), 1, 6, str(tmp_path))
    assert 3 not in ac, "a seed whose both seats are bad must disappear, not become a fabricated margin"
    assert ac == {seed: 150.0 * seed for seed in range(1, 7) if seed != 3}


def test_band_agreement_separates_runs_and_reports_their_gap(tmp_path: Path):
    """Two seed runs of the same pair are reported as two bands, with the median gap between them."""
    for seed in range(1, 17):
        write_pair(tmp_path, A, B, seed, seed % 2, 100.0 * (seed % 3))
        write_pair(tmp_path, A, B, 100 + seed, seed % 2, 100.0 * (seed % 3) + 700.0)
    assert E.contiguous_runs(set(range(1, 17)) | set(range(101, 117))) == [(1, 16), (101, 116)]
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in tmp_path.glob("*.json")]
    got = E.band_agreement(rows, (A, B))
    assert [b["clusters"] for b in got["bands"]] == [16, 16]
    assert got["cross_band_gaps"][0]["median_gap"] == 700.0
    assert got["split_half"]["first"] == 8 and got["split_half"]["second"] == 8, (
        "a 16-seed band splits into two halves of eight, which is the shortest split reported")
    assert got["split_half"]["gap"] == 0.0


def write_seated_game(cache, first, second, seed, first_at_seat0, first_at_seat1, second_cash):
    """One game whose first player's own cash differs by seat, so a reader must average the seats."""
    (cache / ("%s__%s__%d__0.json" % (first, second, seed))).write_text(json.dumps(
        {"left": first, "right": second, "seed": seed, "seat": 0, "bad": [],
         "cash": [first_at_seat0, second_cash]}), encoding="utf-8")
    (cache / ("%s__%s__%d__1.json" % (first, second, seed))).write_text(json.dumps(
        {"left": first, "right": second, "seed": seed, "seat": 1, "bad": [],
         "cash": [second_cash, first_at_seat1]}), encoding="utf-8")


def test_the_residual_splits_into_own_cash_shifts_and_the_identity_closes(tmp_path: Path):
    """(a-b)+(b-c)-(a-c) must equal the sum of the three players' own-cash context shifts."""
    for seed in range(1, 9):
        write_seated_game(tmp_path, A, B, seed, 6000, 4000, 2000)      # a's own cash 5000 vs b
        write_seated_game(tmp_path, A, C, seed, 3000, 3000, 1000)      # a's own cash 3000 vs c
        write_seated_game(tmp_path, B, C, seed, 5000, 5000, 4000)      # b 5000 vs c 4000
    got = E.cash_context_terms(A, B, C, 1, 8, str(tmp_path))
    assert got["shared_seeds"] == 8
    assert got["identity_worst_abs_error_coins"] < 1e-9
    assert got["residual_from_margins"]["median"] == 2000.0            # 3000 + 1000 - 2000
    assert got["a_context"]["median"] == 2000.0                        # 5000 - 3000, seat-averaged
    assert got["b_context"]["median"] == 3000.0                        # 5000 - 2000
    assert got["c_context"]["median"] == -3000.0                       # 1000 - 4000
