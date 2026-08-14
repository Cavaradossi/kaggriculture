#!/usr/bin/env python3
"""Independent red-team checks for E7 oracles (not graded by oracle authors)."""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.strategy import ALL_LAYERS, is_enabled  # noqa: E402

PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                      "e7_market_response.json")
STRATEGY = os.path.join(ROOT, "src", "agent", "params", "strategy.json")
TEACHER_ONLY = ("future_opponent_actions", "future_prices", "hidden_seed")


def check_prereg():
    with open(PREREG, encoding="utf-8") as handle:
        doc = json.load(handle)
    splits = doc["splits"]
    seen = []
    findings = []
    for name in ("train", "validation", "holdout"):
        seeds = list(splits[name])
        if len(seeds) != len(set(seeds)):
            findings.append(f"FAIL seed reuse inside {name}: {seeds}")
        overlap = set(seeds) & set(seen)
        if overlap:
            findings.append(f"FAIL split overlap involving {name}: {sorted(overlap)}")
        seen.extend(seeds)
    required = {"6ad08fe", "distilled-v1", "glut", "withhold", "reactive"}
    missing = required - set(doc["opponents"])
    if missing:
        findings.append(f"FAIL opponent matrix missing {sorted(missing)}")
    online_a = set(doc["oracle_a"]["online_features"])
    online_b = set(doc["oracle_b"]["online_features"])
    leaked = (online_a | online_b) & set(TEACHER_ONLY)
    if leaked:
        findings.append(f"FAIL teacher-only features marked online: {sorted(leaked)}")
    teacher = set(doc["oracle_b"].get("teacher_only") or ())
    if "future_opponent_actions" not in teacher:
        findings.append("FAIL teacher/online split not declared for oracle B")
    if not findings:
        findings.append("PASS prereg splits disjoint; opponent matrix complete; "
                        "teacher features not in online set")
    return findings, doc


def check_production_defaults():
    findings = []
    with open(STRATEGY, encoding="utf-8") as handle:
        data = json.load(handle)
    new_layers = ("animal_mix_oracle", "sell_hold_oracle")
    for name in new_layers:
        if data.get("layers", {}).get(name) is True:
            findings.append(f"FAIL production layer {name} is ON")
    for name in ALL_LAYERS:
        if name == "staged_cap2":
            continue
        if is_enabled(name):
            findings.append(f"FAIL optional layer {name} is ON")
    if not findings:
        findings.append("PASS new oracles absent/OFF; optional layers remain OFF "
                        "(staged_cap2 is the frozen champion default, not a new layer)")
    return findings


def check_result_file(path):
    findings = []
    if not path or not os.path.isfile(path):
        return ["SKIP no result file (oracle not yet run)"]
    with open(path, encoding="utf-8") as handle:
        doc = json.load(handle)
    if doc.get("decision") == "kill_no_distill":
        if doc.get("distilled") not in (None, "killed"):
            findings.append("FAIL distilled artifact present after kill")
        else:
            findings.append("PASS decision kill_no_distill; no distillation authorized")
    if doc.get("production_defaults_unchanged") is not True:
        findings.append("FAIL result does not attest production unchanged")
    for row in doc.get("rows") or []:
        if row.get("crash"):
            findings.append(f"FAIL crash seed={row.get('seed')} {row.get('treatment')}")
            break
    reports = doc.get("reports") or []
    if reports and all(r.get("verdict", "").startswith("KILL") for r in reports):
        findings.append("PASS all treatments killed; no distillation authorized")
    if not findings:
        findings.append("PASS result file has 0 crashes and records production-unchanged")
    return findings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", action="append", default=[])
    args = parser.parse_args()
    findings, _doc = check_prereg()
    findings.extend(check_production_defaults())
    if args.result:
        for path in args.result:
            findings.extend(check_result_file(path))
    else:
        default_results = [
            os.path.join(ROOT, "src", "agent", "experiments", "results", name)
            for name in ("e7_animal_train.json", "e7_sell_train.json",
                         "e7_head_train.json")
        ]
        for path in default_results:
            if os.path.isfile(path):
                findings.extend(check_result_file(path))
    print("\n".join(findings))
    failed = any(line.startswith("FAIL") for line in findings)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
