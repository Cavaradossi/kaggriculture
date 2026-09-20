#!/usr/bin/env python3
"""Where does the student's money go? Verb and daily-cash divergence report.

Runs the teacher and the student once each on the same seed against the same examiner and
prints the verb histogram and the end-of-day cash path for both, so a failed equivalence
gate can be attributed to the production chain (plant/water/harvest counts) or to walking
waste instead of guessed at. Offline tooling.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def load(folder, tag):
    spec = importlib.util.spec_from_file_location(tag, os.path.join(folder, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play(name, folder, seed, examiner_path):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    entry = load(folder, "diag_%s" % name)
    policy = entry.Policy(folder)
    verbs = Counter()
    market_orders = Counter()
    cash_daily = []

    def ours(obs, conf=None):
        action = policy.act(obs)
        for worker in [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]:
            verbs[worker[0] if worker else "PASS"] += 1
        for order in action.get("market") or []:
            if order:
                market_orders[order[0]] += 1
        if int(obs["step"]) % 24 == 23:
            cash_daily.append((int(obs["step"]) // 24,
                               round(float(obs["farms"][obs["player"]]["money"]))))
        return action

    with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, examiner])
    return {"verbs": dict(verbs), "market_orders": dict(market_orders), "cash_daily": cash_daily}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1070040)
    parser.add_argument("--student", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "bc_ppo_tape_executor_20260921",
        "packages", "student_current"))
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "opponents", "king-buy30-sell25", "main.py"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    report = {"teacher": play("teacher", ROOT, args.seed, args.examiner),
              "student": play("student", args.student, args.seed, args.examiner)}
    json.dump(report, open(args.out, "w", encoding="utf-8"), indent=1)
    for name in ("teacher", "student"):
        rows = report[name]
        moves = sum(rows["verbs"].get(m, 0) for m in ("NORTH", "SOUTH", "EAST", "WEST"))
        print("%-8s WATER %-4d PLANT %-4d HARVEST %-4d PICKUP %-4d DROP %-4d FEED %-4d "
              "CARE %-4d moves %-5d PASS %-4d SELL %-4d BUY %-4d final %s"
              % (name, rows["verbs"].get("WATER", 0), rows["verbs"].get("PLANT", 0),
                 rows["verbs"].get("HARVEST", 0), rows["verbs"].get("PICKUP", 0),
                 rows["verbs"].get("DROP", 0), rows["verbs"].get("FEED", 0),
                 rows["verbs"].get("CARE", 0), moves, rows["verbs"].get("PASS", 0),
                 rows["market_orders"].get("SELL", 0),
                 sum(v for k, v in rows["market_orders"].items() if k.startswith("BUY")),
                 rows["cash_daily"][-1][1] if rows["cash_daily"] else 0))
        days = dict(rows["cash_daily"])
        print("   cash by day:", {d: days.get(d) for d in (3, 7, 14, 21, 29) if d in days})
    return 0


if __name__ == "__main__":
    sys.exit(main())
