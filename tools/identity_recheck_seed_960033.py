#!/usr/bin/env python3
"""One-seed per-seat identity recheck for the confirm cluster 960033.

The confirm grid reported one cluster where the arm chosen by the seat-0 shop pair did not
reproduce base exactly. This script replays base and that arm per seat on the single seed and
prints each seat's own routing pair and router plan, so we can see whether the two seats of one
seed drew different shop pairs (which would make a cluster-level identity claim wrong while the
per-seat pairing stays exact).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ["PYTHONHASHSEED"] = "0"

from tools import continuation_ceiling as ceiling


def main():
    seed = 960033
    folders = ceiling.prepare_packages()
    examiner = os.path.join(ceiling.ROOT, "tests", "fixtures", "submissions",
                            "tschinkel", "main.py")
    import importlib.util
    spec = importlib.util.spec_from_file_location("production_entry_for_pair",
                                                  os.path.join(ceiling.ROOT, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    results = ceiling.run_grid(["base", "plan12"], [seed], examiner, workers=4, log=print)
    table = {(item["arm"], item["seat"]): item for item in results}
    report = []
    for seat in (0, 1):
        pair = tuple(table[("base", seat)]["shops_at_route"] or [])
        router = "plan%d" % entry.SHOP_PLANS.get(pair, 0)
        row = {"seat": seat, "pair": list(pair), "router_plan_this_seat": router,
               "base_cash": table[("base", seat)]["cash"],
               "plan12_cash": table[("plan12", seat)]["cash"]}
        row["identity_holds_per_seat"] = (row["plan12_cash"] == row["base_cash"]) if router == "plan12" else None
        report.append(row)
    out = os.path.join(ceiling.RESULTS, "identity_recheck_seed_960033.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump({"seed": seed, "per_seat": report}, handle, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
