"""Turn the per-examiner panel ledgers into a ranking with paired lower bounds.

The statistics are frozen in the card: a cluster is one seed with both seats
averaged, the sample size is the number of clusters, and every comparison is
paired by examiner and seed. This module reads ledgers only; it runs no games.

Slot pair score is defined here as the mean of its two packages' cluster win share
against the same examiner at the same seed. That treats the two slots as
exchangeable draws from one examiner, which is a simplification and is reported as
one: it is not a model of two packages meeting each other in a public game.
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

from tools.slot_increment_panel import (  # noqa: E402
    Z_SIGNIFICANCE, clusters_needed, resolution_floor,
)

MIN_CLUSTERS_FOR_A_BOUND = 2


def tracked_arms_from(arm_map, programs):
    """Which arms hold the two tracked slots, derived rather than asserted.

    The panel ledgers know arms by short names while the card names artifacts and
    submission ids, so this is the one place the two vocabularies meet. Deriving the
    answer from the registration means a mislabelled arm cannot silently produce an
    empty verdict, which is exactly the failure the first run of this report had.
    """
    declared = {str(row["submission_id"]): row for row in programs}
    unknown = sorted(name for name, submission in arm_map.items()
                     if submission not in declared)
    if unknown:
        raise ValueError("arms not declared in the registration: %s" % unknown)
    tracked = sorted(name for name, submission in arm_map.items()
                     if declared[submission].get("in_tracked_pair"))
    expected = sorted(row["artifact_id"] for row in programs if row.get("in_tracked_pair"))
    found = sorted(declared[arm_map[name]]["artifact_id"] for name in tracked)
    if len(tracked) != 2 or found != expected:
        raise ValueError("the arms do not reproduce the registered tracked pair: arms %s "
                         "map to %s but the registration says %s"
                         % (tracked, found, expected))
    return tracked


def load_ledgers(paths):
    """One entry per ledger, keyed by the label given on the command line.

    The panel records an examiner by the file name it was handed, and every arm is
    loaded from a file called main.py, so that field cannot tell three examiners
    apart. The label is therefore supplied here and the field is only checked for
    internal consistency.
    """
    by_examiner = {}
    for spec in paths:
        label, _, path = spec.partition("=")
        if not path:
            raise ValueError("a ledger needs a label: LABEL=PATH, got %r" % spec)
        source = Path(path)
        rows_path = source if source.is_absolute() else ROOT / source
        seen_examiner_field = set()
        with open(rows_path, encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                seen_examiner_field.add(row["examiner"])
                arm = by_examiner.setdefault(label, {}).setdefault(row["arm"], {})
                if row["cluster"] in arm:
                    raise ValueError(
                        "ledger %s records cluster %s for arm %s twice; a resumed "
                        "segment must not duplicate seeds" % (label, row["cluster"],
                                                              row["arm"]))
                arm[row["cluster"]] = row
        if len(seen_examiner_field) > 1:
            raise ValueError("ledger %s mixes examiner fields %s"
                             % (label, sorted(seen_examiner_field)))
        by_examiner.setdefault(label, {})
        for arm_rows in by_examiner[label].values():
            for row in arm_rows.values():
                row["ledger_label"] = label
    return by_examiner


def usable(row):
    return "mean_margin" in row and "cluster_score" in row


def per_program(ledger):
    report = {}
    for arm, clusters in ledger.items():
        rows = [row for row in clusters.values() if usable(row)]
        statuses = [status for row in rows for status in row["statuses"]]
        report[arm] = {
            "clusters": len(rows),
            "mean_cluster_win_share": statistics.fmean(r["cluster_score"] for r in rows) if rows else None,
            "mean_cluster_margin": statistics.fmean(r["mean_margin"] for r in rows) if rows else None,
            "clusters_won": sum(1 for r in rows if r["mean_margin"] > 0),
            "clusters_lost": sum(1 for r in rows if r["mean_margin"] < 0),
            "clusters_tied": sum(1 for r in rows if r["mean_margin"] == 0),
            "statuses_seen": sorted(set(statuses)),
            "unfinished_games": sum(1 for s in statuses if s != "DONE"),
        }
    return report


def paired_statistic(ledger, first, second):
    """Cluster-by-cluster difference of first minus second, paired by seed."""
    shared = sorted(set(ledger[first]) & set(ledger[second]))
    pairs = [(ledger[first][c], ledger[second][c]) for c in shared
             if usable(ledger[first][c]) and usable(ledger[second][c])]
    count = len(pairs)
    margins = [a["mean_margin"] - b["mean_margin"] for a, b in pairs]
    shares = [a["cluster_score"] - b["cluster_score"] for a, b in pairs]
    if count < MIN_CLUSTERS_FOR_A_BOUND:
        return {"clusters": count, "resolvable": False,
                "reason": "fewer than two paired clusters",
                "mean_margin_difference": statistics.fmean(margins) if margins else None,
                "mean_win_share_difference": statistics.fmean(shares) if shares else None}
    margin_sd = statistics.stdev(margins)
    share_sd = statistics.stdev(shares)
    mean_share = statistics.fmean(shares)
    share_standard_error = share_sd / math.sqrt(count)
    return {
        "clusters": count,
        "resolvable": True,
        "mean_win_share_difference": mean_share,
        "win_share_difference_standard_deviation": share_sd,
        "one_sided_95_percent_lower_bound_win_share":
            mean_share - Z_SIGNIFICANCE * share_standard_error,
        "clusters_first_better": sum(1 for d in shares if d > 0),
        "clusters_second_better": sum(1 for d in shares if d < 0),
        "clusters_tied": sum(1 for d in shares if d == 0),
        "mean_margin_difference": statistics.fmean(margins),
        "margin_difference_standard_deviation": margin_sd,
        "one_sided_95_percent_lower_bound_margin":
            statistics.fmean(margins) - Z_SIGNIFICANCE * margin_sd / math.sqrt(count),
        "resolution_floor_win_share": resolution_floor(share_sd, count),
        "clusters_needed_for_share_gain_of_one_tenth": clusters_needed(share_sd, 0.10),
    }


def pairwise_matrix(ledger):
    arms = sorted(ledger)
    return {first: {second: paired_statistic(ledger, first, second)
                    for second in arms if second != first}
            for first in arms}


def pair_score(ledger, members):
    """Mean win share per cluster across the named members, ignoring missing arms."""
    per_cluster = {}
    for cluster in sorted(set.intersection(*(set(ledger[name]) for name in members))):
        rows = [ledger[name][cluster] for name in members]
        if all(usable(row) for row in rows):
            per_cluster[cluster] = statistics.fmean(row["cluster_score"] for row in rows)
    return per_cluster


def compare_pairs(ledger, tracked, alternative):
    first = pair_score(ledger, tracked)
    second = pair_score(ledger, alternative)
    shared = sorted(set(first) & set(second))
    deltas = [second[c] - first[c] for c in shared]
    if len(deltas) < MIN_CLUSTERS_FOR_A_BOUND:
        return {"clusters": len(deltas), "resolvable": False}
    sd = statistics.stdev(deltas)
    mean = statistics.fmean(deltas)
    return {
        "clusters": len(deltas),
        "resolvable": True,
        "alternative_minus_tracked_mean_win_share": mean,
        "one_sided_95_percent_lower_bound":
            mean - Z_SIGNIFICANCE * sd / math.sqrt(len(deltas)),
        "clusters_alternative_better": sum(1 for d in deltas if d > 0),
        "clusters_tracked_better": sum(1 for d in deltas if d < 0),
        "standard_deviation": sd,
    }


def versus_reference(ledger, reference):
    """Every arm's paired cluster win share against one reference arm, with its bound."""
    if reference not in ledger:
        raise ValueError("reference arm %s is not in this ledger (%s)"
                         % (reference, sorted(ledger)))
    return {name: paired_statistic(ledger, name, reference)
            for name in sorted(ledger) if name != reference}


def pair_verdicts(by_examiner, arms, tracked, reactive_examiners):
    """Every alternative pair against the tracked pair, on the reading examiners.

    A pair that could not be evaluated on a declared examiner is recorded as skipped
    rather than left out, because the first run of this report silently produced an
    empty verdict set and reported "no pair wins", which read like a measurement.
    """
    verdicts = {}
    for first_index, first in enumerate(arms):
        for second in arms[first_index + 1:]:
            pair = [first, second]
            per_examiner, skipped = {}, []
            for examiner in reactive_examiners:
                ledger = by_examiner.get(examiner, {})
                if not set(pair) <= set(ledger) or not set(tracked) <= set(ledger):
                    skipped.append(examiner)
                    continue
                per_examiner[examiner] = compare_pairs(ledger, tracked, pair)
            beats_on_all = (len(per_examiner) == len(reactive_examiners)
                            and all(row["resolvable"]
                                    and row["one_sided_95_percent_lower_bound"] > 0
                                    for row in per_examiner.values()))
            verdicts["+".join(pair)] = {"on_reactive_examiners": per_examiner,
                                        "skipped_examiners": skipped,
                                        "beats_tracked_pair_on_all": beats_on_all}
    return verdicts


def rank(ledger):
    stats = per_program(ledger)
    ordered = sorted(stats, key=lambda name: (stats[name]["mean_cluster_win_share"]
                                              if stats[name]["mean_cluster_win_share"]
                                              is not None else -1.0), reverse=True)
    return {"program_order_by_mean_win_share": ordered,
            "per_program": stats,
            "pairwise": pairwise_matrix(ledger)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", action="append", required=True)
    parser.add_argument("--prereg", required=True)
    parser.add_argument("--reference-arm", default=None,
                        help="arm to compare everything against, for a card with no tracked "
                             "pair. Without it the tracked pair is derived from the "
                             "registration, and a registration that names none is an error.")
    parser.add_argument("--arm-map", action="append", default=[],
                        help="arm_name=submission_id, repeat once per arm, so the short "
                             "ledger names can be checked against the registration")
    parser.add_argument("--reactive-examiner", action="append", default=[],
                        help="label of an examiner that carries the strength reading, "
                             "repeat once per reactive examiner")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    arm_map = {}
    for spec in args.arm_map:
        name, _, submission = spec.partition("=")
        arm_map[name] = submission
    tracked = ([] if args.reference_arm
               else tracked_arms_from(arm_map, prereg.get("programs", [])))
    artifact_of = {str(row["submission_id"]): row["artifact_id"]
                   for row in prereg.get("programs", [])}
    by_examiner = load_ledgers(args.ledger)

    missing = [label for label in args.reactive_examiner if label not in by_examiner]
    if missing:
        raise ValueError("reactive examiners %s are not among the ledgers %s"
                         % (missing, sorted(by_examiner)))
    if args.reference_arm:
        for label, ledger in by_examiner.items():
            if args.reference_arm not in ledger:
                raise ValueError("reference arm %s is absent from ledger %s"
                                 % (args.reference_arm, label))

    report = {
        "kind": "slot_pair_ranking" if tracked else "reference_ranking",
        "card_id": prereg["card_id"],
        "ledger_files": list(args.ledger),
        "reference_arm": args.reference_arm,
        "arm_name_to_submission_id": arm_map,
        "tracked_pair_arm_names": tracked,
        "tracked_pair_artifact_ids": ([artifact_of[arm_map[name]] for name in tracked]
                                       if tracked else None),
        "submission_id_to_artifact_id": artifact_of,
        "examiners": {},
        "reactive_examiners": list(args.reactive_examiner),
    }
    for examiner, ledger in sorted(by_examiner.items()):
        entry = rank(ledger)
        entry["clusters_per_arm"] = {name: row["clusters"]
                                     for name, row in entry["per_program"].items()}
        if args.reference_arm:
            entry["versus_reference"] = versus_reference(ledger, args.reference_arm)
        report["examiners"][examiner] = entry
    if args.reference_arm:
        out_path = ROOT / args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
        print(json.dumps({
            examiner: {name: (stat.get("mean_win_share_difference"),
                              stat.get("one_sided_95_percent_lower_bound_win_share"),
                              stat.get("clusters"))
                       for name, stat in entry["versus_reference"].items()}
            for examiner, entry in report["examiners"].items()}, indent=2, ensure_ascii=False))
        return 0

    # The decision statistic: every alternative pair against the tracked pair, on the
    # examiners that carry the strength reading.
    all_arms = sorted(next(iter(by_examiner.values())))
    verdicts = pair_verdicts(by_examiner, all_arms, tracked, args.reactive_examiner)
    report["alternative_pairs_vs_tracked_pair"] = verdicts
    report["any_pair_beats_tracked_pair_on_every_reactive_examiner"] = any(
        row["beats_tracked_pair_on_all"] for row in verdicts.values())
    report["tracked_pair_is_top_two_by_mean_win_share_per_examiner"] = {
        examiner: set(tracked) <= set(entry["program_order_by_mean_win_share"][:2])
        for examiner, entry in report["examiners"].items()}

    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    summary = {examiner: entry["program_order_by_mean_win_share"]
               for examiner, entry in report["examiners"].items()}
    print(json.dumps({"written": args.out, "ranking_per_examiner": summary,
                      "a_pair_beats_the_tracked_pair":
                          report["any_pair_beats_tracked_pair_on_every_reactive_examiner"]},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
