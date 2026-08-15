#!/usr/bin/env python3
"""Oracle-vs-control diagnostic for the offline resource oracle (P2/P3 lane).

IMPORTANT -- this is NOT a promotion gate. It is a SURROGATE calibration harness
required by RESEARCH 1.1 P2: "before wiring, do the mechanism-equivalence test
AND the oracle-vs-control closed-loop proof". The mechanism-equivalence half is
covered by tests/t0_contract/test_resource_oracle.py. This harness is the
*calibration* half: it ranks the oracle macro posture against a few reference
control postures under sampled market-pressure scenarios, using the SAME
ledger/price surrogate that resource_oracle.py uses.

Why it cannot arbitrate promotion (documented honestly):
  * The surrogate lumps all sales into one price path (no staggering), so it
    over-penalizes high-volume crops and under-values crew throughput and
    animals. Absolute magnitudes are NOT the live reward.
  * The authoritative oracle-vs-control proof is the REAL closed-loop gate
    (tools/winrate_gate.py --mode file) on the actual kaggle environment, which
    this harness does not replace.
  * Its only honest use here is to confirm the oracle does not crash, is
    deterministic, and to surface surrogate bias -- not to claim a win rate.

Verdict logic therefore reports the surrogate delta WITH a loud caveat and never
sets a promotion decision.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from statistics import mean

# Make the repo importable whether run by pytest (rootdir) or standalone.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from tools import resource_oracle as ro  # noqa: E402


# Reference control postures (all within engine bounds; land/hands chosen to
# echo the production family and two naive extremes).
CONTROLS = {
    "production_like": ro.Posture(
        buy_land=2,
        crops={"WHEAT": 40, "STRAWBERRY": 25, "MELON": 10},
        hands=10,
    ),
    "naive_wheat": ro.Posture(
        buy_land=3,
        crops={"WHEAT": 100},
        hands=6,
    ),
    "high_value_only": ro.Posture(
        buy_land=2,
        crops={"STRAWBERRY": 50, "MELON": 25},
        hands=8,
    ),
}


def _sample_pressure(rng, intensity):
    """Per-product inventory offset simulating opponent dumps (lower our price)."""
    pressure = {}
    for crop in ro.CROPS:
        if rng.random() < 0.6:
            pressure[crop] = int(rng.uniform(0, intensity))
    return pressure


def evaluate(posture, scenarios, intensity, seed=0):
    rng = random.Random(seed)
    terminals = []
    for _ in range(scenarios):
        pressure = _sample_pressure(rng, intensity)
        est = ro.estimate_posture(posture, reserve_floor=300, herd=None,
                                  market_pressure=pressure)
        if est is None or not est["feasible"]:
            terminals.append(0.0)
        else:
            terminals.append(est["terminal_balance"])
    return {
        "mean": mean(terminals),
        "min": min(terminals),
        "max": max(terminals),
        "n": len(terminals),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--scenarios", type=int, default=200)
    parser.add_argument("--intensity", type=float, default=1500.0)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    policy = ro.build_policy()
    oracle_posture = ro.Posture(
        buy_land=policy["posture"]["buy_land"],
        crops=dict(policy["posture"]["crops"]),
        hands=policy["posture"]["hands"],
    )
    oracle_est = evaluate(oracle_posture, args.scenarios, args.intensity, args.seed)

    controls = {}
    for name, posture in CONTROLS.items():
        controls[name] = evaluate(posture, args.scenarios, args.intensity, args.seed)

    comparison = {}
    for name, cval in controls.items():
        comparison[name] = {
            "oracle_mean": oracle_est["mean"],
            "control_mean": cval["mean"],
            "mean_delta": oracle_est["mean"] - cval["mean"],
            "oracle_min": oracle_est["min"],
            "control_min": cval["min"],
            "min_delta": oracle_est["min"] - cval["min"],
        }

    # Honest verdict: surrogate-only; never a promotion decision.
    dominates = all(
        comparison[n]["mean_delta"] >= 0 and comparison[n]["min_delta"] >= 0
        for n in controls
    )
    verdict = {
        "decision": "SURROGATE_ONLY_NO_PROMOTION",
        "oracle_dominates_all_controls_in_surrogate": dominates,
        "caveat": ("Surrogate lumps sales and under-values crew/animal throughput; "
                   "this is calibration, NOT a win-rate proof. The authoritative "
                   "oracle-vs-control proof is tools/winrate_gate.py --mode file "
                   "on the real kaggle environment."),
    }

    result = {
        "id": "resource-oracle-eval-001",
        "schema_version": ro.SCHEMA_VERSION,
        "scenarios": args.scenarios,
        "market_pressure_intensity": args.intensity,
        "oracle_posture": policy["posture"],
        "oracle_value_surrogate": oracle_est,
        "controls_surrogate": controls,
        "comparison": comparison,
        "verdict": verdict,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print("oracle posture=land%d hands%d crops=%s" % (
        oracle_posture.buy_land, oracle_posture.hands, oracle_posture.crops))
    print("oracle surrogate mean=%.1f min=%.1f" % (
        oracle_est["mean"], oracle_est["min"]))
    for name, c in comparison.items():
        print("  vs %-16s mean_delta=%+.1f min_delta=%+.1f" % (
            name, c["mean_delta"], c["min_delta"]))
    print("VERDICT: %s (dominates=%s)" % (
        verdict["decision"], verdict["oracle_dominates_all_controls_in_surrogate"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
