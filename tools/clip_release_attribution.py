"""Why the clip-release layer lost money: split the coin difference into its engine-recorded flows.

`tools/endgame_clip_release_arm.py` reads terminal cash for the layer and its parent on the same
seeds. A negative mean can come from two different mechanisms, and they call for different replies:

  - the release sold the held clip at a poor price, and nothing else changed;
  - the release put supply into the market pool, and since the town takes a fixed rate a unit per
    step, extra units lower the clearing price for our own much larger planned sales later.

Only the second is a property of the channel rather than of the two numbers in the table, so this
runs both entries under the coin recorder and reports, per product, the units the engine actually
filled, the coins it took for them and the coins each side earned in total.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.endgame_clip_release_arm import (  # noqa: E402
    LAST_DAY, SCOPE, STEPS_PER_DAY, build_layer, play)
from tools.market_cash_recorder import cash_summary, recording  # noqa: E402

FIRST_DAY = {"WOOL": 6, "MILK": 10}


def recorded_run(entry, opponent, seed):
    with recording() as rows:
        env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720 or {steps[-1][0].status, steps[-1][1].status} != {"DONE"}:
        raise RuntimeError("seed %d stopped after %d steps" % (seed, len(steps)))
    summary = cash_summary(rows, steps)
    if not summary["checks"]["daily_identity_ok"]:
        raise RuntimeError("seed %d: the coin recorder did not close against observed cash on "
                           "%d of %d days, so no flow here can be read"
                           % (seed, len(summary["checks"]["failed_days"]),
                              summary["checks"]["days_checked"]))
    total = {"sell_revenue": 0.0, "spend_total": 0.0, "units_by_item": {},
             "revenue_by_item": {}, "refused_by_item": {}}
    for day, bucket in summary["days"]["0"].items():
        total["sell_revenue"] += bucket["sell_revenue"]
        total["spend_total"] += bucket["spend_total"]
        for key in ("units_by_item", "revenue_by_item", "refused_by_item"):
            for item, value in bucket[key].items():
                total[key][item] = total[key].get(item, 0) + value
    total["terminal_cash"] = float(steps[-1][0].reward)
    return total


def describe(side, product):
    units = side["units_by_item"].get(product, 0)
    coins = side["revenue_by_item"].get(product, 0.0)
    return {"units_filled": units, "coins": round(coins, 1),
            "coins_per_unit": round(coins / units, 2) if units else None,
            "sell_rows_refused": side["refused_by_item"].get(product, 0)}


def all_items(parent, layer):
    """Every product both sides sold, with the coin difference next to the units behind it.

    The in-scope goods are only part of the story: the release shares a price path with the crops the
    tape sells, so the coin that moved can sit in a row nobody touched on purpose.
    """
    rows = {}
    for item in sorted(set(parent["revenue_by_item"]) | set(layer["revenue_by_item"])):
        rows[item] = {
            "parent_units": parent["units_by_item"].get(item, 0),
            "layer_units": layer["units_by_item"].get(item, 0),
            "parent_coins": round(parent["revenue_by_item"].get(item, 0.0), 1),
            "layer_coins": round(layer["revenue_by_item"].get(item, 0.0), 1),
            "coin_difference": round(layer["revenue_by_item"].get(item, 0.0)
                                     - parent["revenue_by_item"].get(item, 0.0), 1)}
    return rows



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--fraction", type=float, default=0.5)
    parser.add_argument("--cap", type=int, default=4)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    parents = {seed: play(args.entry, args.opponent, seed) for seed in args.seeds}
    best = {product: 0 for product in SCOPE}
    for recorded in parents.values():
        for step, prices in recorded["price_path"].items():
            day = (step - 1) // STEPS_PER_DAY
            if day > LAST_DAY:
                continue
            for product in SCOPE:
                if day >= FIRST_DAY[product]:
                    best[product] = max(best[product], prices.get(product, 0))
    table = {"offer": {product: round(best[product] * args.fraction) for product in SCOPE},
             "cap": {product: args.cap for product in SCOPE}, "first": FIRST_DAY}

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="clip_release_attr_"))
    episodes = []
    try:
        layer = build_layer(args.entry, table, workspace)
        for seed in args.seeds:
            parent = recorded_run(args.entry, args.opponent, seed)
            released = recorded_run(layer, args.opponent, seed)
            if not any(released["units_by_item"].get(product, 0) for product in SCOPE):
                raise RuntimeError("seed %d: the layer filled none of %s at all, so the flows below "
                                   "describe the parent twice" % (seed, "/".join(SCOPE)))
            episodes.append({
                "seed": seed,
                "terminal_cash_parent": parent["terminal_cash"],
                "terminal_cash_layer": released["terminal_cash"],
                "gain": round(released["terminal_cash"] - parent["terminal_cash"], 1),
                "total_sell_revenue_parent": round(parent["sell_revenue"], 1),
                "total_sell_revenue_layer": round(released["sell_revenue"], 1),
                "sell_revenue_change": round(released["sell_revenue"] - parent["sell_revenue"], 1),
                "spend_change": round(released["spend_total"] - parent["spend_total"], 1),
                "revenue_rows": all_items(parent, released),
                "wool": {k: describe(side, "WOOL")
                         for k, side in (("parent", parent), ("layer", released))},
                "milk": {k: describe(side, "MILK")
                         for k, side in (("parent", parent), ("layer", released))}})
            print("seed %d: gain %+.0f | sell revenue change %+.0f | wool coins/unit %s -> %s | "
                  "milk coins/unit %s -> %s"
                  % (seed, episodes[-1]["gain"], episodes[-1]["sell_revenue_change"],
                     episodes[-1]["wool"]["parent"]["coins_per_unit"],
                     episodes[-1]["wool"]["layer"]["coins_per_unit"],
                     episodes[-1]["milk"]["parent"]["coins_per_unit"],
                     episodes[-1]["milk"]["layer"]["coins_per_unit"]))
    finally:
        import shutil
        shutil.rmtree(workspace, ignore_errors=True)

    report = {"kind": "endgame_clip_release_attribution",
              "card_id": "CARD-ENDGAME-CLIP-RELEASE-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/clip_release_attribution.py --opponent %s --seeds %s "
                        "--fraction %s --cap %s"
                        % (args.opponent, " ".join(str(s) for s in args.seeds), args.fraction,
                           args.cap),
              "exported_table": table,
              "best_price_while_it_existed": best,
              "episodes": episodes,
              "gain_per_seed": [episode["gain"] for episode in episodes],
              "sell_revenue_change_per_seed": [episode["sell_revenue_change"]
                                               for episode in episodes],
              "note": "seat 0 flows only, and the daily coin identity was asserted on every run; "
                      "consumed seeds, so exploratory and not a promotion gate"}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"gain_per_seed": report["gain_per_seed"],
                      "sell_revenue_change_per_seed": report["sell_revenue_change_per_seed"]},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
