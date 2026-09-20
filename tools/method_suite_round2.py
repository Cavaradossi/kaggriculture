"""Special action round two (operator approved 2026-09-20): coarse-context selection retraining.

Round one starved the context learner: thirty-odd buckets over thirty-seven cells. This round
shrinks the context space to what a live agent can bucket honestly - yarn in the first two shops
crossed with the money tercile at the routing step - widens training to 48 fresh paired seeds, and
lets an arm into the compiled policy only under the preregistered scenario rule in
manifest_round2.json: at least eight training cells, mean paired shift beyond two standard errors,
positive. Anything else keeps the shipped route. The policy package is then judged on untouched
holdout seeds 7401-7332 against the control package.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import method_suite_run as runner  # noqa: E402
import method_suite_arms as arms_module  # noqa: E402
from method_suite_arms import build_variant_tapes, base_tapes  # noqa: E402

RESULTS = runner.RESULTS
VARIANTS = runner.VARIANTS
ARMS_R2 = ["control", "wheat-down", "mix-to-straw", "mix-split", "herd-minus1"]
HOLDOUT_A = list(range(7401, 7417))
HOLDOUT_B = list(range(7417, 7433))
ROUTE_LINE = "            state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)"

COARSE_SNIPPET = '''
# Compiled coarse route table (special action round two, experiment artifact, not production).
_MS_ARMS = %s
_MS_POLICY = %s
_MS_CUTS = %s  # money terciles at the routing step, frozen from round one

def _ms_context(observation):
    farms = observation["farms"]
    mine = farms[observation["player"]]
    shops = (observation.get("town") or {}).get("unlocked_shops") or []
    yarn = "yarn" if "YARN_STORE" in list(shops[:2]) else "noyarn"
    money = float(mine.get("money") or 0)
    tier = "low" if money < _MS_CUTS[0] else ("mid" if money < _MS_CUTS[1] else "high")
    return yarn + "|" + tier

def _ms_select_plan(observation):
    try:
        shops = (observation.get("town") or {}).get("unlocked_shops") or []
        parent_plan = int(SHOP_PLANS.get(tuple(shops[:2]), 0))
        arm = _MS_POLICY.get(_ms_context(observation))
        if arm is None:
            return parent_plan
        return int(_MS_ARMS.get(arm, parent_plan))
    except Exception:
        return 0
'''


def coarse_bucket(shops2, money, cuts):
    yarn = "yarn" if "YARN_STORE" in shops2[:2] else "noyarn"
    tier = "low" if money < cuts[0] else ("mid" if money < cuts[1] else "high")
    return yarn + "|" + tier


def training_pool():
    """Live paired cells from round one and round two, shift per arm per (examiner, seed)."""
    shop_plans = runner.parent_shop_plans()
    _done, round_one = runner.load_done("screen")
    _done, round_two = runner.load_done("round2")
    rows = [r for r in round_one if r["arm"] in ARMS_R2] + round_two
    cells = {}
    for row in rows:
        features = row.get("features144") or {}
        shops2 = (features.get("shops2") or "").split(",")
        if len(shops2) < 2 or tuple(shops2[:2]) in shop_plans:
            continue  # the shipped route sends this cell to another tape; the arms are dark here
        cells.setdefault((row["examiner"], row["seed"]), []).append(row)
    money_round_one = sorted({(r.get("features144") or {}).get("money", 0)
                              for r in round_one if r["arm"] == "control"})
    n = len(money_round_one)
    cuts = [money_round_one[n // 3], money_round_one[2 * n // 3]] if n >= 6 else [800.0, 1000.0]
    samples = []
    for (examiner, seed), cell_rows in cells.items():
        anchor = next((r for r in cell_rows if r["arm"] == "control"), None)
        if anchor is None:
            continue
        margins = {}
        for row in cell_rows:
            margins.setdefault(row["arm"], []).append(row["margin"])
        if "control" not in margins:
            continue
        control_mean = sum(margins["control"]) / len(margins["control"])
        shifts = {arm: [sum(values) / len(values) - control_mean] for arm, values in margins.items()}
        features = anchor["features144"]
        samples.append({"context": coarse_bucket(features["shops2"].split(","), features["money"], cuts),
                        "shifts": shifts, "cell": (examiner, seed)})
    return samples, cuts


def fit_scenarios(samples):
    from collections import defaultdict
    stats = defaultdict(list)
    for sample in samples:
        for arm, values in sample["shifts"].items():
            if arm == "control":
                continue
            stats[(sample["context"], arm)].extend(values)
    eligible, report = {}, []
    for (context, arm), values in sorted(stats.items()):
        n = len(values)
        mean = sum(values) / n
        variance = sum((v - mean) ** 2 for v in values) / max(1, n - 1)
        se = (variance / n) ** 0.5
        passes = n >= 8 and se > 0 and mean > 2 * se
        report.append({"context": context, "arm": arm, "cells": n,
                       "mean_shift": round(mean, 1), "se": round(se, 1), "eligible": passes})
        if passes and (context not in eligible or mean > eligible[context][1]):
            eligible[context] = (arm, mean)
    policy = {context: value[0] for context, value in eligible.items()}
    return policy, report


def compile_policy(policy, cuts):
    chosen = sorted(set(policy.values()))
    assignment = {arm: slot for arm, slot in zip(chosen, [1, 3, 4, 5, 6])}
    parent = base_tapes()
    tapes = list(parent)
    for arm, slot in assignment.items():
        variant, _changed, _applied = build_variant_tapes(arm)
        tapes[slot] = variant[0]
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    if ROUTE_LINE not in source:
        raise SystemExit("route line moved; refusing to patch blind")
    snippet = COARSE_SNIPPET % (json.dumps({a: s for a, s in assignment.items()}),
                                json.dumps(policy), json.dumps([float(c) for c in cuts]))
    patched = source.replace(ROUTE_LINE, "            state.plan = _ms_select_plan(observation)")
    patched = patched.replace("class FarmView:", snippet + "\n\nclass FarmView:", 1)
    folder = os.path.join(VARIANTS, "selector_r2")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
        json.dump(tapes, handle, separators=(",", ":"))
    with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
        handle.write(patched)
    with open(os.path.join(ROOT, "LICENSE.txt"), "rb") as reader, \
            open(os.path.join(folder, "LICENSE.txt"), "wb") as writer:
        writer.write(reader.read())
    return folder, assignment


def command_fit_and_holdout(workers):
    samples, cuts = training_pool()
    policy, report = fit_scenarios(samples)
    folder, assignment = compile_policy(policy, cuts)
    jobs = []
    for seeds in (HOLDOUT_A, HOLDOUT_B):
        for seed in seeds:
            for examiner in runner.EXAMINERS:
                for seat in (0, 1):
                    for package in ("control", "selector_r2"):
                        jobs.append((package, examiner, seed, seat))
    ran = runner.run_jobs("round2_eval", jobs, workers)
    _done, rows = runner.load_done("round2_eval")
    halves = {"A": [r for r in rows if r["seed"] in set(HOLDOUT_A)],
              "B": [r for r in rows if r["seed"] in set(HOLDOUT_B)]}
    holdout = {}
    for half, subset in halves.items():
        summary = runner.summarize_split(subset)
        holdout[half] = summary.get("selector_r2")
    signs = [entry["mean_shift"] > 0 for entry in holdout.values() if entry]
    if not policy:
        verdict = "NO_ELIGIBLE_SCENARIO_lane_closed_at_demonstrated_power"
    elif all(signs) and len(signs) == 2:
        verdict = "SCENARIO_GAIN_CONFIRMED_on_unseen_seeds"
    else:
        verdict = "ELIGIBLE_ON_TRAINING_only_but_not_confirmed_on_holdout"
    document = {"captured_at": runner.datetime.now(runner.timezone.utc).isoformat(),
                "kind": "round2_result", "training_cells": len(samples), "money_cuts": cuts,
                "scenario_report": report, "policy": policy, "assignment": assignment,
                "holdout": holdout, "games_evaluated": ran, "verdict": verdict}
    with open(os.path.join(RESULTS, "round2_verdict.json"), "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"policy": policy, "holdout": {h: (e or {}).get("mean_shift") for h, e in holdout.items()},
                      "verdict": verdict}, indent=1))
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    raise SystemExit(command_fit_and_holdout(args.workers))
