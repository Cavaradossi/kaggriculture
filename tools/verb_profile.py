#!/usr/bin/env python3
"""Compare OUR realised *action verb* profile against the top-player profile.

Motivation
----------
`tools/flow_gap.py` compares realised product FLOW (units sold).  That answers
"what did we deliver" but not "which physical action are we short of".  This
script closes that gap: it tallies the per-episode count of every action verb
for our agent and for the cached top-live replay seats, then prints the
per-verb delta.

Why verbs and not strategy
--------------------------
The top-live set spans 59k..132k rewards while running an essentially identical
crop mix (see analyze_shop_causality.py).  So the separation is throughput of
specific verbs.  Two verbs the engine makes unusually cheap:

  * COLLECT_FERTILIZER -- `_daily_refresh_animals` sets
    ``tile["fertilizer_available"] = True`` UNCONDITIONALLY every night
    (kaggriculture.py:817).  Collecting is therefore a pure 1-hand-turn faucet
    for 1 FERTILIZER per animal per day; it does NOT gate animal production.
  * CARE -- `pending_care_bonus` ACCUMULATES across non-production days and is
    consumed whole on a fed production day (kaggriculture.py:810-818).  For an
    interval-2 COW a daily CARE turns 1 unit/cycle into 1+2=3; for interval-3
    SHEEP into 1+3=4.  Cost is one hand-turn and a FEED that is already needed.

Both are labour-only levers, which is exactly the sort of hidden variable that
does not show up in a crop-mix diff.

Usage
-----
    .venv/bin/python tools/verb_profile.py                 # seed 0 vs pass
    .venv/bin/python tools/verb_profile.py --seeds 0,1,2
    .venv/bin/python tools/verb_profile.py --opponent .wt_fert_base/main.py
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TOP_GLOB = os.path.join(ROOT, "replay", "reference", "top-live", "episodes", "*.json")

VERBS = [
    "PLANT", "WATER", "HARVEST", "FERTILIZE", "COLLECT_FERTILIZER", "CARE",
    "FEED", "PICKUP", "PLACE", "DIG", "BUILD_COOP", "BUILD_PASTURE",
    "HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL",
]


def verbs_of(action):
    """Count verbs in one turn's action dict {farmer, hands, market}."""
    c = collections.Counter()
    if not isinstance(action, dict):
        return c
    ops = []
    farmer = action.get("farmer")
    if isinstance(farmer, list) and farmer:
        ops.append(farmer)
    for group in ("hands", "market"):
        for sub in (action.get(group) or []):
            if isinstance(sub, list) and sub:
                ops.append(sub)
    for op in ops:
        verb = op[0] if isinstance(op, list) and op else None
        if isinstance(verb, str):
            c[verb] += 1
    return c


def top_profile():
    """Per-seat verb totals from the cached top-live replays."""
    seats = []
    for path in sorted(glob.glob(TOP_GLOB)):
        with open(path) as fh:
            doc = json.load(fh)
        rewards = doc.get("rewards") or [None, None]
        for seat in (0, 1):
            tot = collections.Counter()
            for step in doc.get("steps") or []:
                if seat < len(step):
                    tot += verbs_of(step[seat].get("action"))
            seats.append({"reward": rewards[seat], "verbs": tot})
    return seats


def our_profile(seed, opponent):
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": seed})
    env.run([os.path.join(ROOT, "main.py"), opponent])
    tot = collections.Counter()
    for step in env.steps:
        if step:
            tot += verbs_of(step[0].get("action"))
    reward = None
    if env.steps and env.steps[-1]:
        reward = env.steps[-1][0].get("reward")
    return {"reward": reward, "verbs": tot}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--opponent", default="pass")
    ap.add_argument("--top-quantile", type=int, default=20,
                    help="how many highest-reward top seats form the reference")
    args = ap.parse_args()

    seats = top_profile()
    seats = [s for s in seats if s["reward"] is not None]
    seats.sort(key=lambda s: -s["reward"])
    ref = seats[: args.top_quantile]
    if not ref:
        print("no cached top-live replays; run tools/sync_top_replays.py first")
        return 1

    ours = [our_profile(int(s), args.opponent)
            for s in args.seeds.split(",") if s.strip()]

    def mean(vals):
        vals = [v for v in vals if v is not None]
        return statistics.fmean(vals) if vals else 0.0

    print(f"top reference: {len(ref)} seats, "
          f"reward mean={mean([s['reward'] for s in ref]):.0f} "
          f"min={min(s['reward'] for s in ref):.0f}")
    print(f"ours:          {len(ours)} episode(s), "
          f"reward mean={mean([o['reward'] for o in ours]):.0f}")
    print()
    print(f"{'verb':<20}{'ours':>10}{'top':>10}{'delta':>10}{'ratio':>8}")
    for verb in VERBS:
        o = mean([x["verbs"].get(verb, 0) for x in ours])
        t = mean([x["verbs"].get(verb, 0) for x in ref])
        ratio = (o / t) if t else float("inf") if o else 1.0
        flag = ""
        if t >= 20 and ratio < 0.6:
            flag = "  <-- SHORT"
        elif t >= 20 and ratio > 1.6:
            flag = "  <-- OVER"
        print(f"{verb:<20}{o:>10.1f}{t:>10.1f}{o - t:>+10.1f}{ratio:>8.2f}{flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
