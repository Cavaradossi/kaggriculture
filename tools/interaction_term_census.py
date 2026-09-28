"""Census the interaction term over every triangle the ladder cache can close on one seed band.

Why this exists: the repository has twice been told and twice shown that a coin margin is not a distance
(`docs/CLOSED_AXES.md` row "adding margins across opponents as strength", judged negative on one number pair,
and the three-edge cycle in RESEARCH 4.8). The slot decision kept using edge differences anyway, so the open
question was not whether chaining ever fails but how big the failure is at the power the decision table is
read at. This walks every triple of bytes whose three edges were all played on one contiguous seed run and
computes the paired per-cluster residual `(a-b)+(b-c)-(a-c)`, so the answer is a distribution rather than an
anecdote.

Only direct edges enter. A triangle is closed only when the same seed appears in all three pair caches, so
the residual is a paired contrast on identical maps and its standard error comes from the spread of that
difference across clusters, not from an assumed independent sum.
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
from itertools import combinations
from pathlib import Path

ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or Path(__file__).resolve().parents[1])
# Data root from the environment, code root from this file: see the note in edge_additivity_check.py.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import oss_ladder  # noqa: E402


def contiguous_runs(seeds):
    """[(lo, hi), ...] over sorted seeds, splitting wherever the numbers stop being adjacent."""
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


def margins_by_pair(rows, stems):
    """{(lowStem, highStem): {seed: margin}} for every pair among `stems`, oriented low minus high."""
    out = {}
    for a, b in combinations(sorted(stems), 2):
        margins = oss_ladder.cluster_margins(rows, a, b)
        if margins:
            out[(a, b)] = margins
    return out


def census(rows, stems, min_clusters=16):
    per_pair = margins_by_pair(rows, stems)
    found = []
    for a, b, c in combinations(sorted(stems), 3):
        ab, bc, ac = per_pair.get((a, b)), per_pair.get((b, c)), per_pair.get((a, c))
        if not (ab and bc and ac):
            continue
        shared = set(ab) & set(bc) & set(ac)
        if len(shared) < min_clusters:
            continue
        for lo, hi in contiguous_runs(shared):
            inside = [s for s in sorted(shared) if lo <= s <= hi]
            if len(inside) < min_clusters:
                continue
            resid = [ab[s] + bc[s] - ac[s] for s in inside]
            med = statistics.median(resid)
            se = statistics.stdev(resid) / math.sqrt(len(resid)) if len(resid) > 1 else 0.0
            # Zero spread is the strongest case, not an unjudgeable one: the only way a residual with no
            # spread is additive is if the residual itself is zero.
            violation = bool(se and abs(med) > 2 * se) or (not se and abs(med) > 1e-9)
            found.append({"triple": [a, b, c], "band": "%d-%d" % (lo, hi), "clusters": len(inside),
                          "residual_median_coins": round(med, 1), "standard_error": round(se, 1),
                          "residual_in_standard_errors": round(abs(med) / se, 2) if se else None,
                          "violation_at_two_standard_errors": violation})
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default=str(oss_ladder.CACHE))
    ap.add_argument("--min-clusters", type=int, default=16)
    ap.add_argument("--most-played", type=int, default=30,
                    help="analyse only this many most-played payloads, so the triple count stays bounded")
    ap.add_argument("--stems", default="", help="comma list of payload stems, overrides --most-played")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(args.cache).glob("*.json"))]
    plays = defaultdict(int)
    for row in rows:
        plays[row["left"]] += 1
        plays[row["right"]] += 1
    if args.stems:
        stems = [s.strip() for s in args.stems.split(",") if s.strip()]
    else:
        stems = [s for s, _ in sorted(plays.items(), key=lambda kv: -kv[1])[:args.most_played]]
    found = census(rows, stems, args.min_clusters)
    violations = [f for f in found if f["violation_at_two_standard_errors"]]
    document = {
        "kind": "paired_edge_interaction_term_census",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/interaction_term_census.py " + " ".join(sys.argv[1:]),
        "clusters_are": "one seed averaged over both mirrored seats; a triangle counts only seeds "
                        "present in all three pair caches inside one contiguous seed run",
        "cache_rows": len(rows),
        "distinct_payloads_in_cache": len(plays),
        "stems_analysed": len(stems),
        "closed_triangles": len(found),
        "violations_at_two_standard_errors": len(violations),
        "violation_share": round(len(violations) / len(found), 3) if found else None,
        "violation_magnitude_coins": {
            "median": round(statistics.median([abs(f["residual_median_coins"]) for f in violations]), 1)
            if violations else None,
            "max": round(max((abs(f["residual_median_coins"]) for f in violations), default=0), 1),
        },
        "triangles": sorted(found, key=lambda f: -f["clusters"]),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    print("closed triangles: %d, violations at >2se: %d (%s), median |residual| of violations: %s coins" % (
        document["closed_triangles"], document["violations_at_two_standard_errors"],
        document["violation_share"], document["violation_magnitude_coins"]["median"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
