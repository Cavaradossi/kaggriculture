"""Paired screen for the ported market layer, with its own power measurement.

This module deliberately reuses tools.winrate_gate so that the repository has one
paired-cash engine rather than two that can disagree. What it adds is the
arm-to-arm pairing (both arms against the same examiner at the same seed), the
per-cluster ledger that records failures as well as successes, and the cluster
count required to resolve a stated effect.

Gate G1 in the card is a power measurement, not a promotion claim.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.winrate_gate import run_file_games  # noqa: E402

SEATS = (True, False)

# One-sided 95 percent significance plus 80 percent power.
Z_SIGNIFICANCE = 1.6448536269514722
Z_POWER = 0.8416212335729143


def mean_game_margin(games):
    """Per-seed mean of (own reward - opponent reward) over that seed's seats.

    The sum of the two seats belongs to the same seed, so reporting it as an
    effect size would double the number. Only the mean is used downstream.
    Per-game deltas are kept because the registered acceptance statistic is the
    win-draw-loss outcome of each game, not the sign of a cluster average.
    """
    by_seed = {}
    for seed, own, other, status in games:
        by_seed.setdefault(seed, []).append((own - other, status))
    return {
        seed: {
            "mean_margin": sum(delta for delta, _ in items) / len(items),
            "game_deltas": [delta for delta, _ in items],
            "game_outcomes": [1.0 if delta > 0 else 0.5 if delta == 0 else 0.0
                              for delta, _ in items],
            "statuses": [status for _, status in items],
        }
        for seed, items in sorted(by_seed.items())
    }


def paired_differences(control, candidate):
    """Difference candidate minus control for every seed both arms reached."""
    shared = sorted(set(control) & set(candidate))
    rows = []
    for seed in shared:
        rows.append({
            "cluster": seed,
            "control_mean_margin": control[seed]["mean_margin"],
            "candidate_mean_margin": candidate[seed]["mean_margin"],
            "paired_margin_delta": (
                candidate[seed]["mean_margin"] - control[seed]["mean_margin"]
            ),
            "control_cluster_score": control[seed].get("cluster_score"),
            "candidate_cluster_score": candidate[seed].get("cluster_score"),
            "control_statuses": control[seed]["statuses"],
            "candidate_statuses": candidate[seed]["statuses"],
        })
    return rows


def clusters_needed(sd, target, significance=Z_SIGNIFICANCE, power=Z_POWER):
    """Clusters required for a one-sided test that the mean delta beats target."""
    if sd <= 0:
        return 1
    return math.ceil(((significance + power) ** 2) * (sd / target) ** 2)


def resolution_floor(sd, clusters, significance=Z_SIGNIFICANCE):
    """Smallest mean delta this cluster count can call significant, one sided."""
    if clusters <= 0:
        # Nothing was measured, so nothing is resolvable. Returning infinity keeps a
        # crashed run from being read as a small number, and stops an arithmetic
        # error from replacing the error rows that explain the crash.
        return math.inf
    return sd * significance / math.sqrt(clusters)


def run_pair(examiner, arm, seeds):
    games = run_file_games(str(examiner), str(arm), list(seeds), list(SEATS))
    return mean_game_margin(games)


def measure(arms, examiner, seeds, out_path, resume=True):
    """Run every arm against one examiner, one ledger line per cluster."""
    out_path = Path(out_path)
    done = {}
    if resume and out_path.is_file():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done.setdefault(row["arm"], {})[row["cluster"]] = row
    with out_path.open("a", encoding="utf-8", newline="\n") as sink:
        for name, arm_path in arms.items():
            seen = done.get(name, {})
            pending = [s for s in seeds if s not in seen]
            if not pending:
                continue
            for seed in pending:
                # One cluster at a time: a later crash must not discard the rows
                # that already completed, and a failed cluster still gets a line.
                try:
                    margins = run_pair(examiner, arm_path, [seed])
                    row = {
                        "arm": name,
                        "cluster": seed,
                        "examiner": Path(examiner).name,
                        "mean_margin": margins[seed]["mean_margin"],
                        "game_deltas": margins[seed]["game_deltas"],
                        "cluster_score": sum(margins[seed]["game_outcomes"])
                                         / len(margins[seed]["game_outcomes"]),
                        "statuses": margins[seed]["statuses"],
                    }
                except BaseException as exc:
                    row = {"arm": name, "cluster": seed,
                           "examiner": Path(examiner).name, "error": repr(exc)}
                sink.write(json.dumps(row) + chr(10))
                sink.flush()
                seen[seed] = row
            done[name] = seen
    return done


def summarize(ledger, target):
    control_name = next(name for name in ledger if "parent" in name)
    candidate_names = [n for n in ledger if n != control_name]
    report = {"control_arm": control_name, "target_per_cluster": target, "arms": {}}
    control = {seed: {"mean_margin": r["mean_margin"],
                      "cluster_score": r.get("cluster_score"),
                      "statuses": r["statuses"]}
               for seed, r in ledger[control_name].items() if "mean_margin" in r}
    for name in candidate_names:
        candidate = {seed: {"mean_margin": r["mean_margin"],
                           "cluster_score": r.get("cluster_score"),
                           "statuses": r["statuses"]}
                     for seed, r in ledger[name].items() if "mean_margin" in r}
        rows = paired_differences(control, candidate)
        deltas = [row["paired_margin_delta"] for row in rows]
        scores = [row["candidate_cluster_score"] - row["control_cluster_score"]
                  for row in rows
                  if row["candidate_cluster_score"] is not None
                  and row["control_cluster_score"] is not None]
        sd = statistics.stdev(deltas) if len(deltas) > 1 else 0.0
        mean = statistics.fmean(deltas) if deltas else 0.0
        standard_error = sd / math.sqrt(len(deltas)) if deltas and sd else 0.0
        report["arms"][name] = {
            "clusters": len(deltas),
            "mean_paired_delta": mean,
            "paired_delta_standard_deviation": sd,
            "one_sided_95_percent_lower_bound": mean - Z_SIGNIFICANCE * standard_error,
            "clusters_better_than_control": sum(1 for d in deltas if d > 0),
            "clusters_worse_than_control": sum(1 for d in deltas if d < 0),
            "mean_cluster_score_delta": statistics.fmean(scores) if scores else None,
            "clusters_needed_for_target": clusters_needed(sd, target) if sd else 1,
            "resolution_floor_at_measured_clusters": resolution_floor(sd, len(deltas)),
            "positive_clusters": sum(1 for d in deltas if d > 0),
            "negative_clusters": sum(1 for d in deltas if d < 0),
            "per_cluster": rows,
        }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arms", nargs="+", required=True,
                        help="name=path pairs; one must contain 'parent'")
    parser.add_argument("--examiner", required=True)
    parser.add_argument("--seeds", required=True, help="comma separated")
    parser.add_argument("--out", required=True)
    parser.add_argument("--target", type=float, default=2000.0,
                        help="coins per cluster the design must resolve")
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args(argv)

    arms = dict(a.split("=", 1) for a in args.arms)
    seeds = [int(s) for s in args.seeds.split(",")]
    if not args.report_only:
        measure(arms, ROOT / args.examiner, seeds, ROOT / args.out)
    ledger = {}
    for line in (ROOT / args.out).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            ledger.setdefault(row["arm"], {})[row["cluster"]] = row
    print(json.dumps(summarize(ledger, args.target), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
