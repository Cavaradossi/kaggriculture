#!/usr/bin/env python3
"""A/B ablation of the STRAWBERRY fertilizer lever, paired by seed.

WHY THIS EXISTS (anti-overfitting note)
---------------------------------------
Top-replay seats issue 43-72 FERTILIZE actions per game; we issued zero and
SOLD the fertilizer instead. That observation alone is not a reason to copy
them -- the hand/land sweep already showed that copying a top seat's visible
coordinates (14 hands, 3 quadrants) REGRESSED us by 15227, because the visible
number was a consequence of hidden throughput, not a cause of the score.

So this lever was derived from the engine before it was measured
(tools/fertilizer_roi.py, and the FERTILIZE_CROPS docstring in constants.py):

    an ongoing settle adds 2 units instead of 1 only when
        was_watered AND fertilized_until_day >= current_day      (engine:786)

i.e. neither water nor fertilizer pays alone -- only the PAIR, and only on a
settle day. That is the causal mechanism. This tool checks whether the
mechanism actually shows up in the score, on the SAME seeds with the lever as
the only difference, because a one-seed +9.6% is indistinguishable from a seed
lottery until it is paired.

Reject rule: the lever must win on EVERY seed. A mean-only win is exactly the
artefact we are trying not to ship.

Usage:
    ./.venv/bin/python tools/fertilizer_ablation.py [--seeds 0,1,2,3,4] [--out FILE]
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from src.agent import scheduler_turn, market_planner  # noqa: E402


def _set_lever(crops):
    """Toggle the lever everywhere it was bound by VALUE at import time.

    `from ... import FERTILIZE_CROPS` copies the reference into each module's
    namespace, so patching src.agent.constants alone would silently do nothing
    and the ablation would report two identical arms.
    """
    scheduler_turn.FERTILIZE_CROPS = crops
    market_planner.FERTILIZE_CROPS = crops


#: Arm definitions. `enabled=False` is the CONTROL arm, `True` the CANDIDATE.
#: Parameterised (rather than hardcoded to {"STRAWBERRY"} / set()) so the same
#: paired design can measure an INCREMENT to an already-promoted lever -- e.g.
#: FERT-ONESHOT-001 adds WHEAT on top of the shipped STRAWBERRY programme, and
#: its control has to be "strawberry only", not "no fertilizer at all".
CONTROL_CROPS = {"STRAWBERRY"}
CANDIDATE_CROPS = {"STRAWBERRY", "WHEAT"}


def run_cell(seed, enabled):
    _set_lever(set(CANDIDATE_CROPS) if enabled else set(CONTROL_CROPS))

    # In-process agent: env.run([<file>, ...]) re-imports main.py in a fresh
    # namespace and would discard the patch above.
    from src.agent.policy import agent as live_agent

    env = make("kaggriculture", configuration={"seed": seed})
    t0 = time.perf_counter()
    env.run([live_agent, "pass"])
    elapsed = time.perf_counter() - t0

    us = float(env.state[0].reward or 0.0)
    status = [s.status for s in env.state]

    # Count what the crew actually DID, so a null result can be told apart from
    # a wiring failure: "no gain" and "never fertilized" need different fixes.
    fert_actions = 0
    water_actions = 0
    for step in env.steps:
        action = step[0].action
        if not isinstance(action, dict):
            continue
        for key in ("farmer", "hands"):
            val = action.get(key)
            if not val:
                continue
            seq = [val] if key == "farmer" else val
            for act in seq:
                if not act:
                    continue
                op = act[0] if isinstance(act, (list, tuple)) else act
                if op == "FERTILIZE":
                    fert_actions += 1
                elif op == "WATER":
                    water_actions += 1

    farm = env.steps[-1][0].observation["farms"][0]
    tiles = farm.get("tiles", [])
    weeds = sum(1 for row in tiles for t in row
                if isinstance(t, dict) and t.get("kind") == "WEED")
    straw = sum(1 for row in tiles for t in row
                if isinstance(t, dict) and t.get("crop") == "STRAWBERRY")
    return {
        "seed": seed, "enabled": enabled, "reward": us, "status": status,
        "fertilize_actions": fert_actions, "water_actions": water_actions,
        "final_weeds": weeds, "final_strawberry": straw,
        "secs": round(elapsed, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--out", default=os.path.join(
        ROOT, "replay_catalog", "references", "fertilizer-ablation.json"))
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]

    rows = []
    print(f"{'seed':>4} {'arm':>4} {'reward':>10} {'FERT':>5} {'WATER':>6} "
          f"{'weeds':>6} {'straw':>6} {'s':>5}")
    for seed in seeds:
        for enabled in (False, True):
            r = run_cell(seed, enabled)
            rows.append(r)
            print(f"{r['seed']:>4} {'ON' if enabled else 'OFF':>4} "
                  f"{r['reward']:>10.0f} {r['fertilize_actions']:>5} "
                  f"{r['water_actions']:>6} {r['final_weeds']:>6} "
                  f"{r['final_strawberry']:>6} {r['secs']:>5.1f}"
                  + ("" if r["status"] == ["DONE", "DONE"] else f"  !! {r['status']}"))

    off = {r["seed"]: r["reward"] for r in rows if not r["enabled"]}
    on = {r["seed"]: r["reward"] for r in rows if r["enabled"]}
    deltas = {s: on[s] - off[s] for s in seeds}

    print("\nPAIRED DELTA (ON - OFF)")
    for s in seeds:
        pct = (deltas[s] / off[s] * 100.0) if off[s] else 0.0
        print(f"  seed {s}: {off[s]:>10.0f} -> {on[s]:>10.0f}  "
              f"{deltas[s]:>+9.0f}  ({pct:>+6.2f}%)")

    wins = sum(1 for s in seeds if deltas[s] > 0)
    worst = min(deltas.values())
    print(f"\n  seeds improved : {wins}/{len(seeds)}")
    print(f"  worst delta    : {worst:+.0f}")
    print(f"  mean delta     : {statistics.mean(deltas.values()):+.0f}")
    verdict = "ADOPT" if wins == len(seeds) else "REJECT (not robust across seeds)"
    print(f"  VERDICT        : {verdict}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump({"rows": rows, "deltas": deltas, "verdict": verdict}, fh, indent=2)
    print(f"\nwrote {args.out}")
    return 0 if wins == len(seeds) else 1


if __name__ == "__main__":
    sys.exit(main())
