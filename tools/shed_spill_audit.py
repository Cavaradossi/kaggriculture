#!/usr/bin/env python3
"""How much produce do we DESTROY at the shed door every night?

WHY THIS EXISTS
---------------
tools/labour_audit.py proved our binding constraint is labour, not land: we spend
the same walking budget as the top-20 seats and get a third less work out of it
(travel tax 1.50 vs 1.04, work 1995 vs 2929). tools/priority_scale_sweep.py then
REFUTED the obvious cause -- rank-over-distance in the assignment kernel -- so the
walking is not misdirected, there is simply a lot of it.

A full verb histogram against the same 20 seats turned up a gap far larger than
any routing coefficient:

    op                     ours     top    ratio
    unit:DROP                 3    71.7     0.04   <-- this one
    market:BUY_PRODUCT       12   118.6     0.10
    market:SELL:WHEAT        56   624.2     0.09
    unit:DIG                  6    40.5     0.15

DROP is not a nicety. Two engine facts make it structural:

  1. SELL reads the SHED ONLY. `_commit_unit` (engine:640-643):
         if private["shed"].get(item, 0) <= 0: return False
     Produce sitting in a backpack is UNSELLABLE. The only paths into the shed
     are a voluntary DROP/PICKUP at a shed-access tile, a BUY_PRODUCT, and the
     once-a-night automatic drop.
  2. The nightly drop DISCARDS the overflow. `_drop_inventories_to_shed`:
         take = min(n, room)
         if take > 0: shed[item] = shed.get(item, 0) + take
         del inv[item]                      # <-- unconditional
     `del` runs whether or not the item fit, and shedCapacity is 100.

So with 3 voluntary DROPs per season, essentially every unit we harvest has to
survive one nightly bottleneck through a 100-slot shed that is ALSO holding
whatever we have not sold yet. Anything that does not fit is destroyed silently:
no log line, no negative reward, nothing that would show up in a score sweep.

This tool wraps the engine's own drop function and counts what it deletes,
valuing the loss at the market price prevailing that night, so the number is in
the same currency as the reward.

READ THE OUTPUT LIKE THIS
-------------------------
  * spill ~= 0  -> the shed is not binding; DROP is a red herring and the DROP
    gap is just a difference in style. Look elsewhere (DIG, BUY_PRODUCT).
  * spill large -> we are farming produce we then destroy, and the fix is
    logistics (sell down the shed before nightfall, DROP mid-day, or stop
    harvesting into a full shed), not more tiles or more crew.

Either answer is worth having, and neither is visible in the reward alone.

Usage:
    ./.venv/bin/python tools/shed_spill_audit.py
    ./.venv/bin/python tools/shed_spill_audit.py --seeds 0,1,2 --opponent pass
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as eng  # noqa: E402


def instrument():
    """Wrap the engine drop so we can see what it deletes. Returns the log."""
    log = []
    original = eng._drop_inventories_to_shed

    def wrapped(private, capacity):
        shed = private["shed"]
        before = sum(shed.values())
        # Recompute the engine's own arithmetic to attribute the loss per item.
        room = max(0, capacity - before)
        carried = collections.Counter()
        for inv in private["inventories"]:
            for item, n in inv.items():
                if n > 0:
                    carried[item] += n
        total_carried = sum(carried.values())
        original(private, capacity)
        after = sum(shed.values())
        stored = after - before
        log.append({
            "shed_before": before,
            "carried": dict(carried),
            "total_carried": total_carried,
            "stored": stored,
            "spilled": max(0, total_carried - stored),
            "room": room,
        })
        return None

    eng._drop_inventories_to_shed = wrapped
    return log, original


def price_of(market, item):
    try:
        return float(eng.market_price(item, market["inventory"][item],
                                      market.get("params")))
    except Exception:
        return 0.0


def run(seed, opponent):
    log, original = instrument()
    try:
        env = make("kaggriculture", configuration={"seed": seed})
        env.run([os.path.join(ROOT, "main.py"), opponent])
        reward = float(env.state[0].reward or 0.0)
        market = env.steps[-1][0].observation.get("market") or {}
    finally:
        eng._drop_inventories_to_shed = original

    # The wrapper fires once per farm per night; farm 0 is ours and the opponent
    # runs too, so take every other entry starting at 0.
    ours = log[0::2] if len(log) >= 2 else log

    spill_by_item = collections.Counter()
    for row in ours:
        if row["spilled"] <= 0:
            continue
        # Attribute the spill proportionally across what was carried: the engine
        # fills in inventory order, so exact attribution needs the same
        # iteration; proportional is honest to within rounding and we report the
        # total separately as the hard number.
        total = row["total_carried"] or 1
        for item, n in row["carried"].items():
            spill_by_item[item] += row["spilled"] * n / total

    value = sum(n * price_of(market, item) for item, n in spill_by_item.items())
    return {
        "seed": seed,
        "reward": reward,
        "nights": len(ours),
        "carried": sum(r["total_carried"] for r in ours),
        "stored": sum(r["stored"] for r in ours),
        "spilled": sum(r["spilled"] for r in ours),
        "spill_nights": sum(1 for r in ours if r["spilled"] > 0),
        "spill_by_item": {k: round(v, 1) for k, v in spill_by_item.most_common()},
        "spill_value": round(value, 0),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--opponent", default="pass")
    ap.add_argument("--output", default=None)
    args = ap.parse_args()

    rows = []
    for s in args.seeds.split(","):
        if not s.strip():
            continue
        row = run(int(s), args.opponent)
        rows.append(row)
        pct = 100.0 * row["spilled"] / row["carried"] if row["carried"] else 0.0
        print(f"seed {row['seed']}  reward {row['reward']:>9.0f}  "
              f"carried {row['carried']:>5}  stored {row['stored']:>5}  "
              f"SPILLED {row['spilled']:>5} ({pct:>4.1f}%)  "
              f"on {row['spill_nights']}/{row['nights']} nights  "
              f"~{row['spill_value']:>8.0f} of value", flush=True)
        if row["spill_by_item"]:
            print(f"          spill by item: {row['spill_by_item']}")

    if rows:
        print()
        print(f"mean spill {statistics.fmean([r['spilled'] for r in rows]):.0f} units, "
              f"~{statistics.fmean([r['spill_value'] for r in rows]):.0f} of value "
              f"against a mean reward of "
              f"{statistics.fmean([r['reward'] for r in rows]):.0f} "
              f"({100 * statistics.fmean([r['spill_value'] for r in rows]) / max(1, statistics.fmean([r['reward'] for r in rows])):.1f}% of bank)")

    if args.output:
        with open(args.output, "w") as fh:
            json.dump({"rows": rows}, fh, indent=2)
        print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
