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
import os
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or Path(__file__).resolve().parents[1])
sys.path.insert(0, str(ROOT))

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
    for spec, (lo, hi) in zip(args.triangle, args.band):
        label, a, b, c = [x.strip() for x in spec.split(",")]
        out.append(check({"a_b": (a, b), "b_c": (b, c), "a_c": (a, c)}, lo, hi, args.cache, label))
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
