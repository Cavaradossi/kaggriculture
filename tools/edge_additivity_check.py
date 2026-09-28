"""Do two paired edges measured on one seed band add up?

The slot decision needs one table of edges between the bytes we hold, but the edges on record were
measured on different bands: valve-off versus nb3 on `12260-12772`, valve-off versus the base on the
same band, valve-off versus v53 on `15000-15512`. Subtracting numbers from different bands is
exactly the mistake that already cost this repository two reversals (section 4.33: three 16-cluster
"gate-passing" edges all shrank when re-measured at 513 clusters).

This tool reads cluster margins through the ladder's own `cluster_margins`, so the mirrored-seat
rule is not re-implemented here, and compares the third edge against the sum of the other two on the
same seeds. The error of a difference of paired medians is reported against the observed spread of
that difference across clusters, not against an assumed independent sum.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or Path(__file__).resolve().parents[1])
# The data root comes from the environment because the ladder cache is shared across checkouts; the code
# path must NOT. Measured 2026-09-28 22:1xZ: putting the env root on sys.path made `from tools import
# oss_ladder` resolve to whichever branch the main checkout happens to have checked out, which silently
# swapped in an older reader and turned two unrelated contract tests red inside a full run.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import oss_ladder  # noqa: E402


from tools import oss_ladder  # noqa: E402

RESOLUTION_FLOOR_COINS = 500
_ROWS: dict = {}


def load_rows(cache):
    """Every ladder cache row, read once per directory and shared by all edges.

    The row list is passed to ``oss_ladder.cluster_margins`` rather than parsed here: the panel
    instrument that produced every recorded 513-cluster edge reads the cache the same way, so a
    hand-written reader could disagree with the record for reasons that are not the measurement.
    """
    key = str(Path(cache).resolve())
    if key not in _ROWS:
        _ROWS[key] = [json.loads(p.read_text(encoding="utf-8"))
                      for p in sorted(Path(cache).glob("*.json"))]
    return _ROWS[key]


def margins(pair, lo, hi, cache):
    """Cluster margins for one pair over seeds lo..hi, oriented as first minus second.

    ``cluster_margins`` drops rows flagged ``bad`` (an agent that crashed part-way keeps frozen cash,
    which hands its opponent a large win that measures the crash) and averages a seed over whatever
    seat rows exist; both rules are the ladder's, not this tool's.
    """
    left, right = pair
    rows = [row for row in load_rows(cache)
            if isinstance(row.get("seed"), int) and lo <= row["seed"] <= hi
            and {row.get("left"), row.get("right")} == {left, right}]
    return oss_ladder.cluster_margins(rows, left, right)


def summary(values):
    if not values:
        return {"clusters": 0}
    med = statistics.median(values)
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return {"clusters": len(values), "median": round(med, 1), "cluster_sd": round(sd, 1),
            "standard_error": round(sd / (len(values) ** 0.5), 1)}


def check(triangle, lo, hi, cache, label):
    """triangle = {edge: (left, right)} with two known edges and one to compare against them."""
    (a, b), (b, c), (a, c) = triangle["a_b"], triangle["b_c"], triangle["a_c"]
    ab = margins((a, b), lo, hi, cache)
    bc = margins((b, c), lo, hi, cache)
    ac = margins((a, c), lo, hi, cache)
    shared = sorted(set(ab) & set(bc) & set(ac))
    if len(shared) < 2:
        return {"triangle": label, "band": "%d-%d" % (lo, hi), "shared_clusters": len(shared),
                "verdict": "INSUFFICIENT_SHARED_CLUSTERS", "ab": len(ab), "bc": len(bc), "ac": len(ac)}
    implied = [ab[s] + bc[s] for s in shared]
    actual = [ac[s] for s in shared]
    resid = [i - j for i, j in zip(implied, actual)]
    s = summary(resid)
    se = s.get("standard_error", 0.0)
    med = s.get("median", 0.0)
    return {
        "triangle": label, "band": "%d-%d" % (lo, hi), "shared_clusters": len(shared),
        "clusters_per_edge": {"a_b": len(ab), "b_c": len(bc), "a_c": len(ac)},
        "edge_a_b": summary([ab[s] for s in shared]), "edge_b_c": summary([bc[s] for s in shared]),
        "edge_a_c": summary(actual),
        "additivity_residual": {"median_implied_minus_actual": med, "cluster_sd": s.get("cluster_sd"),
                                "standard_error": se,
                                "significant_violation": bool((se and abs(med) > 2 * se)
                                                              or (not se and abs(med) > 1e-9))},
        # A residual with no spread at all is the strongest case, not an unjudgeable one: the only way
        # it is additive is if the residual itself is zero.
        "verdict": ("ADDITIVE" if (se and abs(med) <= 2 * se) or (not se and abs(med) < 1e-9)
                    else "NOT_ADDITIVE"),
        "note": "residual = (a-b)+(b-c)-(a-c) per cluster; a violation of the 500-coin resolution "
                "floor or more means the three edges cannot be combined into one ranking table",
    }


def contiguous_runs(seeds):
    """[(lo, hi), ...] over sorted seed ids, split wherever the seed numbers stop being adjacent.

    A run is a seed band as it was actually consumed by one campaign, so comparing medians between runs
    is the cheapest available test of the assumption every stitched table makes: that a band is only a
    sampling device and the same pair measured on another band gives the same answer.
    """
    ordered = sorted(seeds)
    if not ordered:
        return []
    runs, start, prev = [], ordered[0], ordered[0]
    for seed in ordered[1:]:
        if seed != prev + 1:
            runs.append((start, prev))
            start = seed
        prev = seed
    runs.append((start, prev))
    return runs


def _spread(values):
    med = statistics.median(values)
    se = statistics.stdev(values) / math.sqrt(len(values)) if len(values) > 1 else 0.0
    return len(values), med, se


def own_cash(rows, pair, lo, hi):
    """{stem: {seed: that player's own final cash}} for one pair, averaged over the two mirrored seats.

    `cluster_margins` only returns the difference, which is enough for an edge but hides the mechanism. The
    residual identity `(a-b)+(b-c)-(a-c) = (a|b - a|c) + (b|c - b|a) + (c|a - c|b)` needs each player's own
    cash in each pairing, so it is read here through the same seat rule rather than inferred from margins.
    """
    left, right = pair
    collected = {left: defaultdict(list), right: defaultdict(list)}
    for row in rows:
        if {row.get("left"), row.get("right")} != {left, right}:
            continue
        if row.get("bad") or row.get("error") or "cash" not in row:
            continue
        seed = row.get("seed")
        if not (isinstance(seed, int) and lo <= seed <= hi):
            continue
        # `seat` is the absolute seat the row's left player held; `cash` is indexed by absolute seat.
        seat_of_left = row["seat"]
        collected[row["left"]][seed].append(row["cash"][seat_of_left])
        collected[row["right"]][seed].append(row["cash"][1 - seat_of_left])
    return {stem: {s: sum(v) / len(v) for s, v in sorted(seeds.items())}
            for stem, seeds in collected.items()}


def cash_context_terms(a, b, c, lo, hi, cache):
    """Split the triangle residual into the three players' own-cash shifts between pairings."""
    rows = load_rows(cache)
    ab, bc, ac = own_cash(rows, (a, b), lo, hi), own_cash(rows, (b, c), lo, hi), own_cash(rows, (a, c), lo, hi)
    seeds = sorted(set(ab[a]) & set(ab[b]) & set(bc[b]) & set(bc[c]) & set(ac[a]) & set(ac[c]))
    if len(seeds) < 2:
        return {"shared_seeds": len(seeds)}
    terms = {
        # how much each player's own season cash moves when its opponent changes.
        "a_context": [ab[a][s] - ac[a][s] for s in seeds],
        "b_context": [bc[b][s] - ab[b][s] for s in seeds],
        "c_context": [ac[c][s] - bc[c][s] for s in seeds],
    }
    margin_residual = [(ab[a][s] - ab[b][s]) + (bc[b][s] - bc[c][s]) - (ac[a][s] - ac[c][s]) for s in seeds]
    term_sum = [sum(values[i] for values in terms.values()) for i in range(len(seeds))]
    worst = max(abs(margin_residual[i] - term_sum[i]) for i in range(len(seeds)))
    out = {"shared_seeds": len(seeds),
           "identity_worst_abs_error_coins": round(worst, 6),
           "residual_from_margins": summary(margin_residual),
           "legend": {"a_context": "a's own cash against b minus a's own cash against c",
                      "b_context": "b's own cash against c minus b's own cash against a",
                      "c_context": "c's own cash against a minus c's own cash against b",
                      "sum_of_three_equals": "the triangle residual (a-b)+(b-c)-(a-c)"},
           "players": {"a": a, "b": b, "c": c}}
    for name, values in terms.items():
        out[name] = summary(values)
    return out


def band_agreement(rows, pair, min_clusters=16):
    """Per-band medians for one pair, plus the split-half gap inside its largest band."""
    left, right = pair
    margins = oss_ladder.cluster_margins(
        [row for row in rows if {row.get("left"), row.get("right")} == {left, right}], left, right)
    per_band = []
    for lo, hi in contiguous_runs(margins):
        values = [margins[s] for s in sorted(margins) if lo <= s <= hi]
        if len(values) < min_clusters:
            continue
        n, med, se = _spread(values)
        per_band.append({"band": "%d-%d" % (lo, hi), "clusters": n,
                         "median": round(med, 1), "standard_error": round(se, 1)})
    split_half = None
    if per_band:
        big = max(per_band, key=lambda b: b["clusters"])
        lo, hi = (int(x) for x in big["band"].split("-"))
        mid = (lo + hi) // 2
        first = [margins[s] for s in sorted(margins) if lo <= s <= mid]
        second = [margins[s] for s in sorted(margins) if mid < s <= hi]
        if len(first) >= 8 and len(second) >= 8:
            n1, m1, s1 = _spread(first)
            n2, m2, s2 = _spread(second)
            pooled = math.hypot(s1, s2)
            split_half = {"band": big["band"], "first": n1, "second": n2,
                          "first_median": round(m1, 1), "second_median": round(m2, 1),
                          "gap": round(m1 - m2, 1),
                          "gap_in_combined_se": round(abs(m1 - m2) / pooled, 2) if pooled else None}
    gaps = []
    if len(per_band) >= 2:
        anchor = max(per_band, key=lambda b: b["clusters"])
        for b in per_band:
            if b is anchor:
                continue
            pooled = math.hypot(b["standard_error"], anchor["standard_error"])
            gaps.append({"band": b["band"], "against": anchor["band"],
                         "median_gap": round(b["median"] - anchor["median"], 1),
                         "gap_in_combined_se": round(abs(b["median"] - anchor["median"]) / pooled, 2)
                         if pooled else None})
    return {"identity": [left, right], "bands": per_band, "split_half": split_half,
            "cross_band_gaps": gaps}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(oss_ladder.CACHE))
    ap.add_argument("--triangle", action="append", required=True,
                    help="LABEL,a,b,c meaning a-b, b-c, a-c by payload stem")
    ap.add_argument("--band", action="append", required=True, type=lambda s: tuple(int(x) for x in s.split("-")))
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if len(args.triangle) != len(args.band):
        raise SystemExit("each --triangle needs its own --band")
    out = []
    rows = load_rows(args.cache)
    for spec, (lo, hi) in zip(args.triangle, args.band):
        label, a, b, c = [x.strip() for x in spec.split(",")]
        entry = check({"a_b": (a, b), "b_c": (b, c), "a_c": (a, c)}, lo, hi, args.cache, label)
        entry["cash_context_decomposition"] = cash_context_terms(a, b, c, lo, hi, args.cache)
        entry["band_agreement"] = {
            "%s vs %s" % pair: band_agreement(rows, pair)
            for pair in ((a, b), (b, c), (a, c))}
        out.append(entry)
    document = {
        "kind": "paired_edge_additivity_check",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/edge_additivity_check.py " + " ".join(sys.argv[1:]),
        "clusters_are": "one seed averaged over both mirrored seats, through the ladder cache only",
        "results": out,
    }
    Path(args.out).write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
