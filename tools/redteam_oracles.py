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
E8_PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                         "e8_shared_quote.json")
E9_PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                         "e9_prod_mix.json")
STRATEGY = os.path.join(ROOT, "src", "agent", "params", "strategy.json")
TEACHER_ONLY = ("future_opponent_actions", "future_prices", "hidden_seed")


def _oracle_blocks(doc):
    blocks = []
    if isinstance(doc.get("oracle"), dict):
        blocks.append(doc["oracle"])
    for key in ("oracle_a", "oracle_b"):
        if isinstance(doc.get(key), dict):
            blocks.append(doc[key])
    return blocks


def check_prereg(path=None, siblings=None):
    target = path or PREREG
    with open(target, encoding="utf-8") as handle:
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
    online = set()
    teacher = set()
    for block in _oracle_blocks(doc):
        online |= set(block.get("online_features") or ())
        teacher |= set(block.get("teacher_only") or ())
    leaked = online & set(TEACHER_ONLY)
    if leaked:
        findings.append(f"FAIL teacher-only features marked online: {sorted(leaked)}")
    if "future_opponent_actions" not in teacher:
        findings.append("FAIL teacher/online split not declared")
    for sibling in siblings or []:
        if not sibling or not os.path.isfile(sibling):
            continue
        with open(sibling, encoding="utf-8") as handle:
            other = json.load(handle)
        other_seeds = set()
        for name in ("train", "validation", "holdout"):
            other_seeds.update(other["splits"][name])
        clash = set(seen) & other_seeds
        if clash:
            findings.append(
                f"FAIL seed overlap with {os.path.basename(sibling)}: {sorted(clash)}"
            )
    if not findings:
        findings.append("PASS prereg splits disjoint; opponent matrix complete; "
                        "teacher features not in online set")
    return findings, doc


def check_production_defaults():
    findings = []
    with open(STRATEGY, encoding="utf-8") as handle:
        data = json.load(handle)
    new_layers = ("animal_mix_oracle", "sell_hold_oracle", "shared_quote_sell",
                  "prod_mix_oracle")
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
    parser.add_argument("--prereg", action="append", default=[])
    args = parser.parse_args()
    known = [path for path in (PREREG, E8_PREREG, E9_PREREG) if os.path.isfile(path)]
    preregs = args.prereg or known
    findings = []
    for path in preregs:
        siblings = [other for other in known
                    if os.path.abspath(other) != os.path.abspath(path)]
        block, _doc = check_prereg(path, siblings=siblings)
        findings.extend(block)
    findings.extend(check_production_defaults())
    if args.result:
        for path in args.result:
            findings.extend(check_result_file(path))
    else:
        default_results = [
            os.path.join(ROOT, "src", "agent", "experiments", "results", name)
            for name in ("e7_animal_train.json", "e7_sell_train.json",
                         "e7_head_train.json",                          "e8_shared_quote_train.json",
                         "e8_shared_quote.json",
                         "e9_prod_mix_train.json",
                         "e9_prod_mix.json")
        ]
        for path in default_results:
            if os.path.isfile(path):
                findings.extend(check_result_file(path))
    print("\n".join(findings))
    failed = any(line.startswith("FAIL") for line in findings)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
