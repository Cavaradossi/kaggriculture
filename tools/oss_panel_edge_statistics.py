"""Apply this repository's promotion gate to a ladder panel, edge by edge.

``oss_ladder.py report`` prints a mean margin and sign counts per pair, and leaves
``resolvable_by_this_panel`` null when the report reads a single seed band, because there is no
second half to split against. The gate needs more than a mean: median over clusters, cluster sd,
standard error, and the two-part test |median| > floor AND |median| > 2 x SE.

Cluster margins come through the ladder's own ``cluster_margins`` so the seat-mirroring rule is not
re-implemented here; that re-implementation has already been wrong twice on 2026-09-25.

Usage::

    python tools/oss_panel_edge_statistics.py --band 260906110-260906117 \
        --subject a --subject b --out src/agent/experiments/results/<topic>/edge_statistics.json

Nothing here is a ranking: the local pool is measured cyclic, so the edges are reported separately
and no total order is computed from them.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import oss_ladder  # noqa: E402

RESOLUTION_FLOOR_COINS = 500
# The funding line is a label this tool reports and never applies: the gate is the floor above plus 2 x SE.
# It read 2000 after the operator lowered the line to 700 coins per cluster on 2026-09-28 (docs/ROUTE.md section 4).
FUNDING_LINE_COINS_PER_CLUSTER = 700


def parse_band(text: str) -> set:
    parts = text.split("-")
    if len(parts) == 2:
        return set(range(int(parts[0]), int(parts[1]) + 1))
    return {int(text)}


def edge_table(rows, band) -> list:
    """One record per unordered pair played inside ``band``, with the gate verdict applied."""
    grouped = {}
    for row in rows:
        if row.get("seed") not in band:
            continue
        grouped.setdefault(frozenset((row["left"], row["right"])), []).append(row)
    table = []
    for pair, pair_rows in sorted(grouped.items(), key=lambda kv: tuple(sorted(kv[0]))):
        left, right = sorted(pair)
        margins = oss_ladder.cluster_margins(pair_rows, left, right)
        values = list(margins.values())
        if len(values) < 2:
            table.append({"left": left, "right": right, "identity": [left, right],
                          "clusters": len(values), "games": len(pair_rows),
                          "verdict": "TOO_FEW_CLUSTERS_TO_JUDGE"})
            continue
        median = statistics.median(values)
        sd = statistics.stdev(values)
        se = sd / math.sqrt(len(values))
        decided = abs(median) > RESOLUTION_FLOOR_COINS and abs(median) > 2 * se
        winner = None if not decided else (left if median > 0 else right)
        table.append({
            "left": left, "right": right,
            "identity": [left, right],
            "seed_band": None,
            "clusters": len(values),
            "games": len(pair_rows),
            "median_margin_left_minus_right": round(median, 1),
            "mean_margin_left_minus_right": round(statistics.fmean(values), 1),
            "cluster_sd": round(sd, 1),
            "standard_error": round(se, 1),
            "positive_clusters": sum(1 for v in values if v > 0),
            "negative_clusters": sum(1 for v in values if v < 0),
            "illegal_rows": sum(1 for r in pair_rows if r.get("bad")),
            "error_rows": sum(1 for r in pair_rows if r.get("error")),
            "resolves_at_floor": bool(decided),
            "winner": winner,
            "verdict": ("%s_wins_by_this_edge" % winner if decided
                        else "UNDIFFERENTIATED_BY_THIS_PANEL"),
            "cluster_margins": {str(seed): round(v, 1) for seed, v in margins.items()},
        })
    return table


def subject_tally(table, subjects) -> dict:
    """Wins, losses and undifferentiated edges for each named subject, against everything played."""
    named = set(subjects)
    out = {}
    for subject in subjects:
        mine = [e for e in table if subject in e["identity"]]
        wins = [e for e in mine if e.get("winner") == subject]
        losses = [e for e in mine if e.get("winner") and e.get("winner") != subject]
        out[subject] = {
            "edges": len(mine),
            "wins": len(wins),
            "losses": len(losses),
            "undifferentiated": len(mine) - len(wins) - len(losses),
            "wins_against": sorted({next(x for x in e["identity"] if x != subject) for e in wins}),
            "loses_against": sorted({e["winner"] for e in losses}),
            "wins_every_edge_it_resolved": bool(mine) and not losses,
            "wins_every_edge_including_undifferentiated": all(
                e.get("winner") == subject for e in mine),
        }
    return out


def find_cycles(table) -> list:
    """Every three-object cycle whose three edges are all decided by the gate.

    The pool is not rankable, and the proof is a closed directed triangle rather than a narrative:
    A beats B, B beats C, C beats A, each edge clearing the floor and twice its own standard error.
    Undifferentiated edges are skipped, so a cycle reported here cannot be an artifact of noise.

    A winner keeps *every* loser it beat. Walking one successor per node, as this function did
    until 2026-09-27, only finds a cycle when the panel happens to be a functional graph: a node
    with two gate-cleared wins stored one of them and dropped the other, so the band
    ``260927020-260927027`` printed "cycles: 0" while melon beat this-2965, this-2965 beat
    shepherds-ledger and shepherds-ledger beat melon were all three decided. That is a false
    negative on the very claim the ladder cyclicality conclusion rests on.
    """
    beats = {}
    for edge in table:
        winner = edge.get("winner")
        if winner:
            loser = next(name for name in edge["identity"] if name != winner)
            beats.setdefault(winner, set()).add(loser)
    names = sorted({name for edge in table for name in edge["identity"]})
    cycles = []
    for trio in itertools.combinations(names, 3):
        for first, second, third in ((trio[0], trio[1], trio[2]), (trio[0], trio[2], trio[1])):
            if second in beats.get(first, ()) and third in beats.get(second, ()) \
                    and first in beats.get(third, ()):
                cycles.append({
                    "objects": list(trio),
                    "edges": [{"winner": winner, "loses_to": loser} for winner, loser in
                              ((first, second), (second, third), (third, first))],
                })
                break  # one orientation per unordered trio
    return cycles

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--band", required=True, help="seed band as start-end, e.g. 260906110-260906117")
    parser.add_argument("--subject", action="append", default=[],
                        help="object whose per-edge record is summarised; repeat")
    parser.add_argument("--ladder-cache", type=Path, default=None,
                        help="defaults to the cache of the checkout named by KAG_OSS_LADDER_ROOT")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--card", default=None)
    parser.add_argument("--capture", type=Path, default=None,
                        help="static capture index to carry the arrivals' provenance from")
    parser.add_argument("--reference", type=Path, default=None,
                        help="also write the dated external-evidence record from these same numbers")
    args = parser.parse_args(argv)

    band = parse_band(args.band)
    cache = args.ladder_cache or oss_ladder.CACHE
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in Path(cache).glob("*.json")]
    table = edge_table(rows, band)
    for edge in table:
        edge["seed_band"] = args.band

    games = sum(e["games"] for e in table)
    cycles = find_cycles(table)
    source = "python tools/oss_panel_edge_statistics.py --band %s %s --out %s%s%s" % (
        args.band,
        " ".join("--subject %s" % s for s in args.subject),
        args.out,
        " --card %s" % args.card if args.card else "",
        " --capture %s --reference %s" % (args.capture, args.reference)
        if args.capture and args.reference else "",
    )
    document = {
        "kind": "oss_panel_per_edge_statistics",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "ladder_cache": str(cache),
        "engine_pin": "kaggle-environments==1.32.7",
        "card": args.card,
        "seed_band": args.band,
        "clusters": len(band),
        "edges": len(table),
        "games": games,
        "gate": "|median margin| > %d coins AND > 2 x standard error over the seed clusters of "
                "both mirrored seats; a pair under this line ranks nobody"
                % RESOLUTION_FLOOR_COINS,
        "resolution_floor_coins": RESOLUTION_FLOOR_COINS,
        "funding_line_coins_per_cluster": FUNDING_LINE_COINS_PER_CLUSTER,
        "subjects": args.subject,
        "subject_tally": subject_tally(table, args.subject),
        "cycles_of_decided_edges": cycles,
        "table": table,
        "note": "Edges are reported separately and no total order is computed from them.",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("%-30s %-30s %4s %9s %8s %8s %6s %s" % (
        "left", "right", "clus", "median", "sd", "se", "signs", "winner"))
    for edge in sorted(table, key=lambda e: -abs(e.get("median_margin_left_minus_right") or 0)):
        print("%-30s %-30s %4d %9s %8s %8s %2d/%-3d %s" % (
            edge["left"][:30], edge["right"][:30], edge.get("clusters", 0),
            edge.get("median_margin_left_minus_right", "-"), edge.get("cluster_sd", "-"),
            edge.get("standard_error", "-"), edge.get("positive_clusters", 0),
            edge.get("negative_clusters", 0), edge.get("winner") or "undifferentiated"))

    print("\nsubjects on band %s (%d edges, %d games, %d clusters):"
          % (args.band, len(table), games, len(band)))
    for subject, tally in sorted(document["subject_tally"].items()):
        print("%-56s edges=%d wins=%d losses=%d undiff=%d wins_every_resolved_edge=%s"
              % (subject[:56], tally["edges"], tally["wins"], tally["losses"],
                 tally["undifferentiated"], tally["wins_every_edge_it_resolved"]))
    print("\ncycles where all three edges clear the gate: %d" % len(cycles))
    for cycle in cycles:
        print("  " + " -> ".join("%s beats %s" % (edge["winner"], edge["loses_to"])
                                 for edge in cycle["edges"]))
    print("written:", args.out)

    if args.reference:
        write_reference(args, document)
    return 0


def relative_to_root(path) -> str:
    resolved = Path(path)
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return str(resolved)


def panel_objects(document) -> list:
    """Identity of every object in the panel, read from the ladder registry rather than retyped.

    A title cannot settle who is strongest: the same kernel name was captured twice with different
    bytes, so each row carries the staged label, the canonical `owner/package@sha12`, the content
    hash, and whether the staged label agrees with the content.
    """
    registry = oss_ladder.build_registry()
    labels = sorted({name for edge in document["table"] for name in edge["identity"]})
    objects = []
    for label in labels:
        row = registry.get(label) or {}
        objects.append({"staged_label": label,
                        "canonical_name": row.get("canonical_name"),
                        "content_sha256_12": row.get("sha256_12"),
                        "name_matches_content": row.get("name_matches_content"),
                        "played_edges": sum(1 for edge in document["table"] if label in edge["identity"])})
    return objects


def write_reference(args, document) -> None:
    """Dated external-evidence record: what was captured, and what the panel then measured."""
    captures = []
    if args.capture and args.capture.is_file():
        capture_doc = json.loads(args.capture.read_text(encoding="utf-8"))
        for capture in capture_doc.get("captures", []):
            probe = capture.get("identity_probe") or {}
            metadata = capture.get("metadata") or {}
            captures.append({
                "kernel": capture.get("kernel_id"),
                "source_url": capture.get("source_url"),
                "title": metadata.get("title"),
                "captured_at": capture.get("captured_at"),
                "status": capture.get("status"),
                "returncode": capture.get("returncode"),
                "decoded_main_sha256": capture.get("decoded_main_sha256"),
                "notebook_sha256": capture.get("notebook_sha256"),
                "probe_seed": probe.get("seed"),
                "probe_status": probe.get("status"),
                "probe_steps": probe.get("steps"),
                "probe_reward_vs_pass": probe.get("reward"),
                "probe_digest": probe.get("digest"),
            })
    reference = {
        "kind": "oss_arrivals_panel_evidence",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": document["source"],
        "capture_manifest": None if not args.capture else relative_to_root(args.capture),
        "evidence": relative_to_root(args.out),
        "engine_pin": document["engine_pin"],
        "panel": {
            "seed_band": document["seed_band"],
            "clusters": document["clusters"],
            "edges": document["edges"],
            "games": document["games"],
            "pairing": "each pair on both mirrored seats, so one cluster is two games",
            "illegal_rows": sum(e.get("illegal_rows", 0) for e in document["table"]),
            "error_rows": sum(e.get("error_rows", 0) for e in document["table"]),
        },
        "objects": panel_objects(document),
        "cycles_of_decided_edges": document["cycles_of_decided_edges"],
        "gate": document["gate"],
        "funding_line_coins_per_cluster": document["funding_line_coins_per_cluster"],
        "captures": captures,
        "subject_tally": document["subject_tally"],
        "edges": [{"left": e["left"], "right": e["right"], "clusters": e.get("clusters"),
                   "median": e.get("median_margin_left_minus_right"),
                   "cluster_sd": e.get("cluster_sd"), "standard_error": e.get("standard_error"),
                   "signs": "%d/%d" % (e.get("positive_clusters", 0), e.get("negative_clusters", 0)),
                   "winner": e.get("winner")}
                  for e in document["table"]],
        "not_claimed": [
            "not a ranking: the pool is measured cyclic, so the edges are reported separately",
            "not a promotion decision: no closed-loop gate was run and nothing was uploaded",
            "not a pool-wide statement: only the objects staged for this panel were played, "
            "so a subject that wins every edge it resolved still has unmeasured opponents",
            "not a leaderboard observation: every number here is measured on the pinned engine",
        ],
    }
    args.reference.parent.mkdir(parents=True, exist_ok=True)
    args.reference.write_text(json.dumps(reference, indent=1, ensure_ascii=False) + "\n",
                              encoding="utf-8")
    print("written:", args.reference)


if __name__ == "__main__":
    raise SystemExit(main())
