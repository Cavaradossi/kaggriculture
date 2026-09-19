#!/usr/bin/env python3
"""CARD-PRIOR-COMPILED-POLICY-20260919, fit stage: compile a lookup from worker-turn rows and score it.

The fit is deliberately a table, because the shipped thing has to be a table: no library, one second per
turn. The rule is majority action inside a bucket, taken at the finest bucket that has enough support,
backing off to coarser buckets when a cell is thin, and staying silent when nothing qualifies so the
candidate falls back to the inherited recording rather than inventing an action.

Two bars were fixed in the preregistration before any fitting run, and both are measured only on data
the fit never saw: exact-action accuracy at least 35 percent, and at least 10 points above the
majority-in-coarse-bucket baseline. Because a label distribution dominated by walking and passing can
make either bar look easy, the same numbers are also reported on the non-trivial subset, where the
recorded player actually did something. That extra column is reporting, not a moved bar.

Deterministic: no random split, no shuffling, no tie-breaking by iteration order.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-PRIOR-COMPILED-POLICY-20260919"
MIN_ROWS_IN_CELL = 40
ACCURACY_BAR = 0.35
LIFT_OVER_BASELINE_BAR = 0.10
TRIVIAL_LABELS = ("PASS", "NORTH", "SOUTH", "EAST", "WEST")
WALKING_LABELS = ("NORTH", "SOUTH", "EAST", "WEST")


def action_group(label):
    """Three families, because one blended accuracy cannot say which kind of decision is unpredictable."""
    if label in WALKING_LABELS:
        return "walking_toward_something"
    if label == "PASS":
        return "waiting"
    return "working_on_the_tile"


BACKOFF = [
    ("day", "hour", "slot", "under", "crop", "price", "carrying", "shed", "land", "crew"),
    ("day", "slot", "under", "crop", "price", "carrying", "shed", "land", "crew"),
    ("day", "slot", "under", "crop", "carrying", "land", "crew"),
    ("day", "slot", "under", "land", "crew"),
    ("day", "slot", "under"),
]
BASELINE_KEY = ("day", "slot", "under")


def read_rows(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def key_of(row, fields):
    return "|".join(str(row.get(field)) for field in fields)


def vote(cell):
    """Majority action in a cell, with the action name as a deterministic tie-break."""
    if not cell:
        return None
    ranked = sorted(cell.items(), key=lambda item: (-item[1], item[0]))
    return ranked[0][0]


def fit(train_rows):
    """Build the backoff chain of tables, each cell keeping its own support count."""
    tables = []
    for level, fields in enumerate(BACKOFF):
        cells = defaultdict(Counter)
        for row in train_rows:
            cells[key_of(row, fields)][row["label_op"]] += 1
        entries = {}
        for key, counts in cells.items():
            chosen = vote(counts)
            support = counts[chosen]
            if support >= MIN_ROWS_IN_CELL:
                entries[key] = {"action": chosen, "support": support,
                                "share": round(support / sum(counts.values()), 3),
                                "level": level}
        tables.append({"fields": list(fields), "entries": entries})
    return tables


def predict(tables, row):
    """The finest table that both covers the situation and has enough support, else silent."""
    for level, table in enumerate(tables):
        entry = table["entries"].get(key_of(row, table["fields"]))
        if entry:
            return entry["action"], level
    return None, None


def baseline_table(train_rows):
    cells = defaultdict(Counter)
    for row in train_rows:
        cells[key_of(row, BASELINE_KEY)][row["label_op"]] += 1
    return {key: vote(counts) for key, counts in cells.items()}


def cluster(values):
    """Mean and standard error across recordings, the unit a row count would otherwise hide.

    Thousands of rows come from a handful of games, and every row of one game shares one strategy, so
    the row-level figure carries no useful uncertainty. Weighting each recording equally is what lets a
    claim about the gap to the bar be checked rather than asserted.
    """
    count = len(values)
    if count == 0:
        return {"episodes": 0, "mean": None, "standard_error": None}
    mean = sum(values) / count
    if count == 1:
        return {"episodes": 1, "mean": round(mean, 4), "standard_error": None}
    spread = sum((value - mean) ** 2 for value in values) / (count - 1)
    return {"episodes": count, "mean": round(mean, 4),
            "standard_error": round((spread / count) ** 0.5, 4)}


def score(tables, baseline, rows):
    """Accuracy of the compiled table and of the baseline over the same unseen rows.

    A silent prediction counts as a miss everywhere, so a table that retreats to the
    easy situations cannot report a flattering subset accuracy.
    """
    hits = baseline_hits = considered = 0
    fired = 0
    did_something_total = did_something_hits = 0
    labels = Counter()
    per_episode = defaultdict(list)
    groups = defaultdict(lambda: [0, 0, 0])
    for row in rows:
        truth = row["label_op"]
        labels[truth] += 1
        if truth not in TRIVIAL_LABELS:
            did_something_total += 1
        action, _level = predict(tables, row)
        hit = int(action == truth)
        base = baseline.get(key_of(row, BASELINE_KEY))
        base_hit = int(base == truth) if base is not None else 0
        per_episode[row.get("episode_id")].append((hit, base_hit))
        group = groups[action_group(truth)]
        group[0] += 1
        group[1] += hit
        group[2] += base_hit
        if action is not None:
            fired += 1
            considered += 1
            hits += hit
            did_something_hits += hit if truth not in TRIVIAL_LABELS else 0
        baseline_hits += base_hit
    rows_total = len(rows)
    episode_accuracies = sorted(sum(h for h, _b in v) / len(v) for v in per_episode.values())
    episode_lifts = [(sum(h for h, _b in v) - sum(b for _h, b in v)) / len(v)
                     for v in per_episode.values()]
    return {"rows": rows_total,
            "episodes": len(episode_accuracies),
            "accuracy_clustered_by_recording": cluster(episode_accuracies),
            "lift_clustered_by_recording": cluster(episode_lifts),
            "accuracy_worst_episode": round(episode_accuracies[0], 4) if episode_accuracies else None,
            "accuracy_median_episode": round(episode_accuracies[len(episode_accuracies) // 2], 4)
            if episode_accuracies else None,
            "accuracy_best_episode": round(episode_accuracies[-1], 4) if episode_accuracies else None,
            "table_accuracy_on_fired_rows": round(hits / considered, 4) if considered else None,
            "table_coverage_of_rows": round(fired / rows_total, 4) if rows_total else None,
            "table_accuracy_over_all_rows": round(hits / rows_total, 4) if rows_total else None,
            "baseline_accuracy_over_all_rows": round(baseline_hits / rows_total, 4) if rows_total else None,
            "lift_over_baseline": round((hits - baseline_hits) / rows_total, 4) if rows_total else None,
            "accuracy_on_did_something_rows": round(did_something_hits / did_something_total, 4)
            if did_something_total else None,
            "share_of_rows_that_did_something": round(
                sum(count for label, count in labels.items() if label not in TRIVIAL_LABELS)
                / rows_total, 4) if rows_total else None,
            "by_action_group": {name: {"rows": counts[0],
                                       "share_of_rows": round(counts[0] / rows_total, 4) if rows_total else None,
                                       "table_accuracy": round(counts[1] / counts[0], 4) if counts[0] else None,
                                       "baseline_accuracy": round(counts[2] / counts[0], 4) if counts[0] else None}
                                for name, counts in sorted(groups.items())},
            "top_labels": dict(labels.most_common(6))}


def decide(validation_report, holdout_report):
    def clears(report):
        return (report["table_accuracy_over_all_rows"] or 0) >= ACCURACY_BAR and (report["lift_over_baseline"] or 0) >= LIFT_OVER_BASELINE_BAR
    if clears(validation_report) and clears(holdout_report):
        verdict = "PREDICTIVE_PRIOR_COMPILED_TABLE_IS_WORTH_SHIPPING"
    elif clears(validation_report):
        verdict = "CLEARED_TRAINING_BAND_FAILED_SEALED_HOLDOUT_no_candidate"
    else:
        verdict = "NOT_PREDICTIVE_FROM_VISIBLE_STATE_stop_and_report_missing_features"
    return {"verdict": verdict, "bars": {"accuracy": ACCURACY_BAR, "lift": LIFT_OVER_BASELINE_BAR,
                                         "min_rows_in_cell": MIN_ROWS_IN_CELL},
            "validation": validation_report, "holdout": holdout_report}


def compile_artifact(tables, meta, out_path):
    payload = {"schema_version": 1, "kind": "compiled_worker_action_table", "card": CARD,
               "generated_at": meta.get("captured_at"), "source_rows_sha256": meta.get("rows_sha256"),
               "backoff_levels": [{"fields": table["fields"], "cells": len(table["entries"])}
                                  for table in tables],
               "entries": [{"level": index, "cells": table["entries"]} for index, table in enumerate(tables)]}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, separators=(",", ":"), sort_keys=True)
    return out_path


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))

    def row(**over):
        base = {"day": "early", "hour": 1, "slot": "farmer", "under": "plant_thirsty", "crop": "WHEAT",
                "price": "fair", "carrying": "empty", "shed": "roomy", "land": 1, "crew": 3,
                "episode_id": "e1", "label_op": "WATER"}
        base.update(over)
        return base

    train = [row() for _ in range(MIN_ROWS_IN_CELL + 5)] + [row(under="empty", label_op="NORTH") for _ in range(MIN_ROWS_IN_CELL)]
    tables = fit(train)
    record("a well supported cell votes for the action the recordings took there",
           predict(tables, row())[0] == "WATER")
    record("a situation the fit never saw stays silent instead of guessing",
           predict(tables, row(under="weed", day="terminal", land=3))[0] is None)
    record("a thin cell backs off to a coarser one rather than memorising noise",
           all(table["entries"].get(key_of(row(), table["fields"])) is None or
               table["entries"][key_of(row(), table["fields"])]["support"] >= MIN_ROWS_IN_CELL
               for table in tables))
    unseen = ([row() for _ in range(10)]
              + [row(episode_id="e2", under="empty", label_op="SOUTH") for _ in range(4)]
              + [row(episode_id="e3", day="late", under="weed", label_op="WATER") for _ in range(2)])
    report = score(tables, baseline_table(train), unseen)
    record("accuracy and coverage are both reported over unseen rows, and a trained cell does fire there",
           report["rows"] == 16 and report["table_coverage_of_rows"] == round(14 / 16, 4)
           and report["table_accuracy_on_fired_rows"] == round(10 / 14, 4)
           and report["table_accuracy_over_all_rows"] == round(10 / 16, 4))
    record("walking and passing are separated from doing something, so a PASS-dominated label cannot fake a win",
           report["accuracy_on_did_something_rows"] == round(10 / 12, 4)
           and report["share_of_rows_that_did_something"] == round(12 / 16, 4))
    record("a row the table stays silent on counts as a miss in the did-something subset too",
           report["accuracy_on_did_something_rows"] < 1.0)
    record("accuracy is also reported per recording, so a number carried by one game is visible",
           report["episodes"] == 3 and report["accuracy_best_episode"] == 1.0
           and report["accuracy_worst_episode"] == 0.0 and report["accuracy_median_episode"] == 0.0)
    record("uncertainty is measured across recordings, not across rows of the same game",
           report["accuracy_clustered_by_recording"] == {"episodes": 3, "mean": round(1 / 3, 4),
                                                         "standard_error": round(1 / 3, 4)}
           and report["lift_clustered_by_recording"]["mean"] == 0.0)
    record("the report separates walking from working, so a failed number says which decision is unpredictable",
           report["by_action_group"]["working_on_the_tile"]["rows"] == 12
           and report["by_action_group"]["working_on_the_tile"]["table_accuracy"] == round(10 / 12, 4)
           and report["by_action_group"]["walking_toward_something"]["rows"] == 4
           and report["by_action_group"]["walking_toward_something"]["table_accuracy"] == 0.0)
    good = {"table_accuracy_over_all_rows": 0.4, "lift_over_baseline": 0.12}
    weak = {"table_accuracy_over_all_rows": 0.3, "lift_over_baseline": 0.12}
    for report_shape in (good, weak):
        report_shape.setdefault("rows", 1)
    record("clearing the bar on both bands is the only way forward",
           decide(good, good)["verdict"] == "PREDICTIVE_PRIOR_COMPILED_TABLE_IS_WORTH_SHIPPING")
    record("passing the seen band and failing the sealed one stops the card",
           decide(good, weak)["verdict"] == "CLEARED_TRAINING_BAND_FAILED_SEALED_HOLDOUT_no_candidate")
    record("no lift over the baseline closes the direction and asks which features are missing",
           decide(weak, weak)["verdict"] ==
           "NOT_PREDICTIVE_FROM_VISIBLE_STATE_stop_and_report_missing_features")
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        written = compile_artifact(tables, {"captured_at": "now", "rows_sha256": "abc"},
                                   os.path.join(folder, "table.json"))
        payload = json.load(open(written, encoding="utf-8"))
        record("the compiled artifact is a JSON table with its provenance and per-level cell counts",
               payload["source_rows_sha256"] == "abc" and len(payload["backoff_levels"]) == len(BACKOFF)
               and payload["backoff_levels"][0]["cells"] >= 1)
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--rows", required=False, default="")
    parser.add_argument("--out-dir", required=False, default="")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not (arguments.rows and arguments.out_dir):
        raise SystemExit("--rows and --out-dir are required")
    rows = read_rows(arguments.rows)
    splits = {name: [row for row in rows if row.get("split") == name]
              for name in ("train", "validation", "holdout")}
    if not splits["train"] or not splits["validation"] or not splits["holdout"]:
        raise SystemExit("every split needs rows before the fit: " + json.dumps(
            {name: len(value) for name, value in splits.items()}))
    started = datetime.now(timezone.utc)
    tables = fit(splits["train"])
    baseline = baseline_table(splits["train"])
    reports = {name: score(tables, baseline, splits[name]) for name in ("validation", "holdout")}
    decision = decide(reports["validation"], reports["holdout"])
    rows_digest = hashlib.sha256(open(arguments.rows, "rb").read()).hexdigest()
    artifact = compile_artifact(tables, {"captured_at": started.isoformat(), "rows_sha256": rows_digest},
                               os.path.join(arguments.out_dir, "compiled_action_table.json"))
    summary = {"schema_version": 1, "kind": "prior_fit_summary", "card": CARD,
               "captured_at": started.isoformat(), "source": " ".join(sys.argv),
               "rows_sha256": rows_digest,
               "rows_per_split": {name: len(value) for name, value in splits.items()},
               "teams_per_split": {name: sorted({row.get("label_team") or "" for row in value})
                                   for name, value in splits.items()},
               "cells_per_level": [len(table["entries"]) for table in tables],
               "decision": decision, "artifact": artifact,
               "wall_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1)}
    with open(os.path.join(arguments.out_dir, "fit_report.json"), "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": decision["verdict"],
                      "validation": reports["validation"]["table_accuracy_over_all_rows"],
                      "holdout": reports["holdout"]["table_accuracy_over_all_rows"],
                      "lift_validation": reports["validation"]["lift_over_baseline"],
                      "lift_holdout": reports["holdout"]["lift_over_baseline"],
                      "coverage_holdout": reports["holdout"]["table_coverage_of_rows"],
                      "holdout_accuracy_mean": reports["holdout"]["accuracy_clustered_by_recording"]["mean"],
                      "holdout_accuracy_se": reports["holdout"]["accuracy_clustered_by_recording"]["standard_error"],
                      "holdout_lift_mean": reports["holdout"]["lift_clustered_by_recording"]["mean"],
                      "holdout_lift_se": reports["holdout"]["lift_clustered_by_recording"]["standard_error"],
                      "rows": summary["rows_per_split"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
