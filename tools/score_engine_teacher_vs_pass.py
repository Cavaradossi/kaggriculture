#!/usr/bin/env python3
"""Checkpointed vs-pass scoring for the engine plan teacher. Seed 0 only."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.engine_plan_teacher import OPTION_NAMES, compile_plan_options, score_vs_pass  # noqa: E402


def main():
    out = os.path.join(
        ROOT, "src", "agent", "experiments", "results",
        "oracle_above_frontier", "teacher_vs_pass_seed0.json",
    )
    catalog_out = os.path.join(
        ROOT, "src", "agent", "experiments", "results",
        "oracle_above_frontier", "teacher_catalog.json",
    )
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(catalog_out, "w", encoding="utf-8") as fh:
        json.dump({
            "kind": "engine_plan_teacher_catalog",
            "production_continuation_index": 0,
            "options": compile_plan_options(),
            "not_behavior_clone": True,
        }, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    done = {}
    if os.path.isfile(out):
        with open(out, encoding="utf-8") as fh:
            prev = json.load(fh)
        for row in prev.get("rows") or []:
            done[row.get("option")] = row
    rows = []
    for name in OPTION_NAMES:
        if name in done and not done[name].get("crash"):
            rows.append(done[name])
            print("skip", name)
            continue
        print("score", name, flush=True)
        rec = score_vs_pass(name, 0)
        rows.append(rec)
        payload = {
            "kind": "engine_plan_teacher_vs_pass",
            "seed": 0,
            "note": "compiler smoke vs pass; not 19100; not live tetsuya",
            "rows": rows,
        }
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        if rec.get("crash"):
            print("crash", name)
            return 1
    prod = next(r for r in rows if r["option"] == "production_continuation")
    payload = {
        "kind": "engine_plan_teacher_vs_pass",
        "seed": 0,
        "note": "compiler smoke vs pass; not 19100; not live tetsuya",
        "production_continuation_reward": prod["candidate_reward"],
        "rows": rows,
        "deltas_vs_production": [
            {
                "option": r["option"],
                "delta_reward": r["candidate_reward"] - prod["candidate_reward"],
                "delta_margin": r["game_margin"] - prod["game_margin"],
            }
            for r in rows
        ],
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
