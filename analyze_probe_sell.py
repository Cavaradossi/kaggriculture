#!/usr/bin/env python3
"""Compare pure vs sell-everything trajectories from probe_sell_summary.json.
Goal: find WHY blunt 'sell all' hurts (fert starvation? wheat-as-feed? market flood?)."""
import json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier")
S = json.load(open(os.path.join(OUTDIR, "probe_sell_summary.json")))

for seed, v in S.items():
    pure = {t["day"]: t for t in v["pure"]["trajectory"]}
    sell = {t["day"]: t for t in v["sell"]["trajectory"]}
    pds = v["sell"].get("per_day_sell", {})
    print("=" * 78)
    print("seed", seed, " pure_margin=%.0f sell_margin=%.0f delta=%.0f"
          % (v["pure"]["final_margin"], v["sell"]["final_margin"], v["delta"]))
    print("  sell_cash_total=%.0f" % v["sell"]["sell_cash_total"])
    print("  day | pure_our | sell_our |  diff   | sell_cash_this_day")
    print("  ----+----------+----------+---------+--------------------")
    for d in sorted(set(pure) | set(sell)):
        p = pure.get(d, {}).get("our_money", 0)
        s = sell.get(d, {}).get("our_money", 0)
        sc = pds.get(str(d), 0)
        print("  %3d | %8.0f | %8.0f | %7.0f | %8.0f" % (d, p, s, s - p, sc))
