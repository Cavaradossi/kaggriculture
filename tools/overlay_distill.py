"""Fit a 1s overlay lookup from per-day teacher labels. Offline only."""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.engine_day_teacher import MACROS, bucket_key  # noqa: E402

DEFAULT_LABELS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase3_overlay_labels.jsonl",
)
DEFAULT_TABLE = os.path.join(ROOT, "tools", "overlay_distill_table.json")
VALID_IDS = {m["id"] for m in MACROS}


def load_labels(path):
    rows = []
    if not path or not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            oid = rec.get("option_id")
            if oid not in VALID_IDS:
                continue
            feat = rec.get("features") or {}
            rec["bucket"] = rec.get("bucket") or bucket_key(feat)
            rows.append(rec)
    return rows


def fit_table(rows):
    votes = defaultdict(Counter)
    for rec in rows:
        votes[rec["bucket"]][rec["option_id"]] += 1
    table = {}
    for key, counter in votes.items():
        winner, n = counter.most_common(1)[0]
        table[key] = {
            "option_id": winner,
            "n": int(n),
            "votes": dict(counter),
        }
    return table


def lookup_option(table, feat):
    rec = (table or {}).get(bucket_key(feat)) or {}
    oid = rec.get("option_id") if isinstance(rec, dict) else rec
    for option in MACROS:
        if option["id"] == oid:
            return dict(option)
    return dict(MACROS[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=DEFAULT_LABELS)
    ap.add_argument("--out", default=DEFAULT_TABLE)
    args = ap.parse_args()
    rows = load_labels(args.labels)
    table = fit_table(rows)
    payload = {
        "experiment_id": "CHAMP-P3",
        "n_labels": len(rows),
        "n_buckets": len(table),
        "default": "prod",
        "table": table,
        "note": (
            "Majority overlay per (day, paid_land, cash_bucket, sellable_bucket). "
            "Consumer must not clone env or search."
        ),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    print(json.dumps({
        "wrote": args.out,
        "n_labels": len(rows),
        "n_buckets": len(table),
    }, indent=2))
    return 0 if rows else 2


if __name__ == "__main__":
    sys.exit(main() or 0)
