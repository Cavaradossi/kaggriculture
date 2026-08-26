#!/usr/bin/env python3
"""Fit grouped bagging once and freeze an OOF per-intent calibration allowlist."""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.conservative_intent_policy import PRODUCTION, predict_details  # noqa: E402
from tools.train_yarn14_ensemble_student import (  # noqa: E402
    extract_features,
    fit_bagged,
    load_rows,
    sha256,
    write_module,
)

CARD_ID = "YARN14-PER-INTENT-CALIBRATION-DISTILL-001"
PREREG_SHA256 = "d2d36e586b83d17402238ac142224410d45a10b1ce0f1b8c1c789e3f33d9e45c"
PRECISION_MIN = 0.60
MIN_CLUSTERS = 3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ranking-json", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--module-out", required=True)
    args = parser.parse_args()
    source, options, rows = load_rows(args.ranking_json)
    all_predictions = []
    intent_stats = {option: {"predicted": 0, "positive": 0, "seeds": set()} for option in options if option != PRODUCTION}
    for held_out in sorted({row["seed"] for row in rows}):
        train = [row for row in rows if row["seed"] != held_out]
        test = [row for row in rows if row["seed"] == held_out]
        model = fit_bagged(train, options)
        artifact = {"primary": "grouped_bagged_cart", "options": options, "models": {"grouped_bagged_cart": model}}
        for row in test:
            details = predict_details(row["observation"], artifact, "grouped_bagged_cart")
            option = details["intent"]
            all_predictions.append((row, option))
            if option != PRODUCTION:
                stat = intent_stats[option]
                stat["predicted"] += 1
                if row["advantages"][option] > 0:
                    stat["positive"] += 1
                stat["seeds"].add(held_out)
    allowlist = []
    calibration = {}
    for option, stat in intent_stats.items():
        precision = stat["positive"] / stat["predicted"] if stat["predicted"] else 0.0
        calibration[option] = {"predicted": stat["predicted"], "positive": stat["positive"], "precision": precision, "seed_clusters": sorted(stat["seeds"]), "eligible": precision >= PRECISION_MIN and len(stat["seeds"]) >= MIN_CLUSTERS}
        if calibration[option]["eligible"]:
            allowlist.append(option)
    full_model = fit_bagged(rows, options)
    full_model["kind"] = "per_intent_calibrated_grouped_bagged_cart"
    full_model["allowlist"] = allowlist
    artifact = {
        "kind": "yarn14_per_intent_calibrated_student_artifact", "schema_version": 4,
        "card": CARD_ID, "prereg_sha256": PREREG_SHA256, "options": options,
        "primary": "per_intent_calibrated_grouped_bagged_cart" if allowlist else None,
        "models": {"per_intent_calibrated_grouped_bagged_cart": full_model},
        "source": {"ranking_sha256": sha256(args.ranking_json), "teacher_sha256": source["context"]["teacher_sha256"], "option_registry_sha256": source["context"]["option_registry_sha256"], "rows": len(rows), "seeds": sorted({row["seed"] for row in rows})},
        "offline_diagnostics": {"calibration": calibration, "allowlist": allowlist, "rows": len(all_predictions), "passed": bool(allowlist)},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(artifact, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(args.out + ".tmp", args.out)
    write_module(args.module_out, artifact)
    print(json.dumps({"passed": bool(allowlist), "allowlist": allowlist, "calibration": calibration}, sort_keys=True))
    return 0 if allowlist else 1


if __name__ == "__main__":
    raise SystemExit(main())
