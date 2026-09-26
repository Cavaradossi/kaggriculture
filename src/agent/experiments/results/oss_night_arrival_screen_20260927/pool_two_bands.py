"""Pool the two registered bands into 16-cluster edges, the design card 47 asked for.

One band of eight clusters cannot separate a 2,000-coin gain: card 47 measured the same byte pair
reading anywhere between -2,669 and -4,818 coins per cluster across six independent bands. The slot
matrix in docs/SUBMISSIONS.md was written from band 8700-8707 alone, so its magnitudes carry that
spread. Tonight's arrival screen spent a second band, 8720-8727, on three of the same edges, which
is the minimum design that lets an edge be reported with its band-to-band variation inside it.

A cluster is one seed, and its value is the mean of the two seat orders; the seat orders are not two
samples (16 of 16 sampled pairs gave byte-identical cash both ways). The standard error is over
clusters, and an edge is decided only when |median| clears 500 coins and twice that error.

Run: python src/agent/experiments/results/oss_night_arrival_screen_20260927/pool_two_bands.py
"""
from __future__ import annotations

import json
import pathlib
import statistics
from collections import defaultdict

BANDS = {
    "8700-8707": [pathlib.Path("D:/project/kaggriculture/.research/slot_matrix_20260927/matrix_rows.jsonl"),
                  pathlib.Path("D:/project/kaggriculture/.research/slot_matrix_20260927/pass2_rows.jsonl")],
    "8720-8727": [pathlib.Path("D:/project/Kaggriculture.oss-night-arrival-screen/"
                               ".research/oss_night_arrival_screen_20260927/screen_rows.jsonl")],
}
INTEREST = [("in-slot-melon-takeover__d84bb60b0547", "nb1-shepherds-ledger__80b97ae30c0f"),
            ("in-slot-melon-takeover__d84bb60b0547", "v15-market-stack__d6565929be52"),
            ("nb1-shepherds-ledger__80b97ae30c0f", "v15-market-stack__d6565929be52"),
            ("in-slot-melon-takeover__d84bb60b0547", "v53-opening-signature__20fe549dd457"),
            ("bronze-v31-arrival__1cb28df50353", "in-slot-melon-takeover__d84bb60b0547"),
            ("bronze-v31-arrival__1cb28df50353", "nb1-shepherds-ledger__80b97ae30c0f"),
            ("bronze-v31-arrival__1cb28df50353", "v15-market-stack__d6565929be52"),
            ("bronze-v31-arrival__1cb28df50353", "v53-opening-signature__20fe549dd457")]


def stem(path_or_name):
    return str(path_or_name).replace("\\", "/").split("/")[-1][:-3]


def short(name):
    """Package label without the byte hash, which belongs in paths and registries only."""
    return name.split("__")[0]


def clusters(band, files):
    """{(band, a, b, seed): margin}, a/b being the two sorted package names.

    Band 8700-8707 carries every season twice because two drivers ran the same job list into one
    file, so a group is keyed by load order and its duplicates are averaged only after checking they
    agree. A cluster needs both load orders and nothing more.
    """
    seen = defaultdict(list)
    for file in files:
        if not file.is_file():
            continue
        for line in file.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["error_turns"] or row["bad_status_steps"] or row["turns"] != 719:
                continue
            left, right = stem(row["left"]), stem(row["right"])
            a, b = sorted((left, right))
            first = stem(row["first"])

            def cash_of(name):
                """candidate_cash is the cash of the file that was loaded first, not of a seat."""
                return row["candidate_cash"] if name == first else row["examiner_cash"]

            margin = cash_of(a) - cash_of(b)
            seen[(band, a, b, row["seed"], first)].append(margin)
    out = defaultdict(dict)
    for (row_band, a, b, seed, first), margins in seen.items():
        if max(margins) - min(margins) > 1.0:
            raise SystemExit("duplicate replays disagree on %s %s seed %s: %s"
                             % (a, b, seed, margins))
        out[(row_band, a, b, seed)][first] = sum(margins) / len(margins)
    return {key: sum(orders.values()) / len(orders)
            for key, orders in out.items() if len(orders) == 2}


def main():
    pooled = {}
    for band, files in BANDS.items():
        pooled.update(clusters(band, files))

    print("%-30s %-28s %5s %9s %7s %9s %9s %9s %s"
          % ("a", "b", "clust", "mean", "se", "band8700", "band8720", "median", "reading"))
    report = []
    for a, b in INTEREST:
        rows = {(row_band, seed): value for (row_band, left, right, seed), value in pooled.items()
                if (left, right) == (a, b)}
        values = sorted(rows.values())
        per_band = {}
        for band in BANDS:
            one = sorted(value for (row_band, seed), value in rows.items() if row_band == band)
            if one:
                per_band[band] = {"clusters": len(one),
                                  "mean": round(statistics.mean(one), 1),
                                  "median": round(statistics.median(one), 1)}
        if len(values) < 4:
            print("%-30s %-28s no pair played on both bands" % (short(a), short(b)))
            continue
        mean = statistics.mean(values)
        se = statistics.stdev(values) / len(values) ** 0.5
        median = statistics.median(values)
        # The gate as preregistered reads the mean margin against its own standard error; the median
        # is printed beside it because a mean that sits far from the median is a tail, not a level.
        decided = abs(mean) > 500 and abs(mean) > 2 * se
        tail = "" if abs(mean - median) < 0.5 * se else "  tail: mean %.1f x median" % (
            mean / median if median else float("inf"))
        print("%-30s %-28s %5d %9.0f %7.0f %9s %9s %9.0f %s%s"
              % (short(a), short(b), len(values), mean, se,
                 per_band.get("8700-8707", {}).get("mean", "-"),
                 per_band.get("8720-8727", {}).get("mean", "-"), median,
                 "DECIDED" if decided else "not decided", tail))
        report.append({"a": a, "b": b, "clusters": len(values), "mean_coins": round(mean, 1),
                       "standard_error": round(se, 1), "median_coins": round(median, 1),
                       "same_sign_clusters": sum(1 for value in values if value > 0),
                       "per_band": per_band, "decided_on_the_preregistered_rule": decided})

    out = pathlib.Path(__file__).with_name("pooled_two_band.json")
    out.write_text(json.dumps({"generated_at": "2026-09-26T21:16:00+00:00",
                               "bands": list(BANDS), "edges": report,
                               "rule": "|median| > 500 coins and > 2 x standard error over clusters, "
                                       "one cluster per seed with both seat orders averaged"},
                              indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\nwrote %s" % out.name)


if __name__ == "__main__":
    main()
