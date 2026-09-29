#!/usr/bin/env python3
"""Read win/loss/tie out of the ladder cache instead of median coins.

The official scoring rule is explicit - "the actual coin difference in a match does not affect the
rating change - only the win, loss, or tie outcome matters" (docs/COMPETITION_OVERVIEW.md §1) - but every
promotion gate here ranks bytes by the per-cluster median of the coin margin. The two statistics can
order the same bytes differently, and the recorded cache already holds the win/loss/tie answer, so this
reader costs no engine games.

Seat logic is NOT re-implemented here. Per-cluster margins come from `oss_ladder.cluster_margins`, whose
docstring records two occasions (2026-09-25) on which a hand-rolled copy of it got the sign wrong and
made a report measure nothing. Whatever that function would average over one mirrored pair, this reader
only scores when BOTH seats of that seed are present and clean, so a seat effect cannot be read as a win:
a subject that gains 400 coins from seat 0 and loses 400 from seat 1 is counted as a tie, not as half a
win and not as a win plus a loss.

The median printed here must equal the median `tools/oss_panel_edge_statistics.py` prints for the same
band and edge. That is the control: if the two disagree, this reader is wrong, not the gate.

Offline and read-only apart from --out. 0 engine games.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from oss_ladder import cluster_margins  # noqa: E402  the one seat rule, not a copy of it
from winrate_gate import wilson_ci  # noqa: E402  reuse the interval, do not re-derive it

MIRROR_SEATS = 2


def load_rows(cache_dir, subject, band_lo, band_hi):
    """Every cached row pairing `subject` with anything, inside the seed band. Filtered by filename so a
    75k-file cache is not read one JSON document at a time."""
    cache = pathlib.Path(cache_dir)
    rows = []
    for path in sorted(cache.glob("*.json")):
        parts = path.stem.split("__")
        if len(parts) != 4 or parts[0] != subject and parts[1] != subject:
            continue
        try:
            seed, seat = int(parts[2]), int(parts[3])
        except ValueError:
            continue
        if not band_lo <= seed <= band_hi:
            continue
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    return rows


def opponents_in(rows, subject):
    return sorted({row["right"] if row["left"] == subject else row["left"] for row in rows})


def summarise(rows, subject, opponent, thin=700):
    """Win/loss/tie over complete mirrored clusters of one edge, plus how many of them are thin."""
    pair_rows = [row for row in rows if {row.get("left"), row.get("right")} == {subject, opponent}]
    seats_seen, rejected = defaultdict(set), set()
    for row in pair_rows:
        seed = row.get("seed")
        if row.get("bad") or row.get("error") or "cash" not in row:
            rejected.add(seed)
            continue
        seats_seen[seed].add(row.get("seat"))
    complete = sorted(seed for seed, seats in seats_seen.items() if len(seats) >= MIRROR_SEATS
                      and seed not in rejected)
    margins = cluster_margins(pair_rows, subject, opponent)
    values = [margins[seed] for seed in complete if seed in margins]
    wins = sum(1 for value in values if value > 0)
    losses = sum(1 for value in values if value < 0)
    ties = sum(1 for value in values if value == 0)
    thin_band = [value for value in values if abs(value) <= thin]
    decisive = [value for value in values if abs(value) > thin]
    return {"subject": subject, "opponent": opponent, "thin_coins": thin,
            "clusters": len(values), "games_counted": MIRROR_SEATS * len(values),
            "incomplete_clusters": sum(1 for seed, seats in seats_seen.items()
                                       if len(seats) < MIRROR_SEATS and seed not in rejected),
            "rejected_clusters": len(rejected),
            "wins": wins, "losses": losses, "ties": ties,
            "win_rate": round(wins / len(values), 4) if values else None,
            "score_rate": round((wins + 0.5 * ties) / len(values), 4) if values else None,
            "ci95": [round(value, 4) for value in wilson_ci(wins, len(values))],
            "median_margin": round(statistics.median(values), 1) if values else None,
            "thin_band_clusters": len(thin_band),
            "thin_band_wins": sum(1 for value in thin_band if value > 0),
            "thin_band_losses": sum(1 for value in thin_band if value < 0),
            "decisive_clusters": len(decisive),
            "decisive_wins": sum(1 for value in decisive if value > 0)}


def summarise_all(rows, subject, thin=700):
    """One entry per opponent. Edges are never pooled: two edges do not imply a third."""
    return {"vs_%s" % opponent: summarise(rows, subject, opponent, thin=thin)
            for opponent in opponents_in(rows, subject)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", required=True, help="the ladder cache directory")
    parser.add_argument("--subject", required=True, help="sha12 of the byte to score")
    parser.add_argument("--band", required=True, help="LO-HI seed band already played in the cache")
    parser.add_argument("--thin", type=int, default=700,
                        help="a cluster this close to zero is 'thin' (default: the funding line)")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    lo, hi = (int(part) for part in args.band.split("-"))
    rows = load_rows(args.cache, args.subject, lo, hi)
    edges = summarise_all(rows, args.subject, thin=args.thin)
    document = {"kind": "ladder-paired-winrate",
                "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": "%s %s" % (pathlib.Path(__file__).name,
                                     " ".join(argv if argv is not None else sys.argv[1:])),
                "subject": args.subject, "band": [lo, hi], "rows_read": len(rows), "edges": edges}
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("subject %s band %d-%d rows %d" % (args.subject, lo, hi, len(rows)))
    print("%-24s %6s %6s %4s %6s %-16s %10s %6s"
          % ("edge", "clus", "win", "tie", "loss", "win rate 95% CI", "med coins", "thin"))
    for key in sorted(edges, key=lambda name: -(edges[name]["win_rate"] or 0.0)):
        row = edges[key]
        print("%-24s %6d %6d %4d %6d %5.3f [%5.3f,%5.3f] %10s %6d"
              % (key, row["clusters"], row["wins"], row["ties"], row["losses"],
                 row["win_rate"] or 0.0, row["ci95"][0], row["ci95"][1],
                 row["median_margin"], row["thin_band_clusters"]))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
