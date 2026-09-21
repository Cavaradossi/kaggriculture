#!/usr/bin/env python3
"""Ceiling for the one endgame shape no card has priced: sell the late clip at an earlier good price.

An earlier attempt at this number was withdrawn because it counted the SELL quantities written in the
tape, which are requests, not fills - most of them never sell, and three seeds produced identical
totals. This version counts what the engine actually paid: the per-unit recorder logs one row per
unit committed, carrying the coins that unit brought in, so every row here is a real sale at a real
price.

The bound is deliberately generous. For each product, take the best realised price our own season
reached on or before day 27, and imagine the units we actually sold on days 28 and 29 had gone out at
that price instead. No market impact is allowed for, so a fill is counted even though pushing that
volume earlier would have moved the price against us; the number is a ceiling, not a forecast. It is
read per seed, and a seed where the ceiling is small cannot be rescued by averaging.

Offline tooling. Runs the pinned engine, never imports it into online code.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.cash_prefix_audit import require_shipped_shape  # noqa: E402
from tools.sell_price_calibration import load_engine_module, realised_sale  # noqa: E402

_ENGINE = None


def load_engine_source():
    global _ENGINE
    if _ENGINE is None:
        _ENGINE, _path = load_engine_module()
    return _ENGINE


def realised_units(engine, product, start_inventory, quantity):
    return realised_sale(engine, product, start_inventory, quantity)
from tools.market_cash_recorder import recording  # noqa: E402

STEPS_PER_DAY = 24
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG",
            "MILK", "WOOL", "FERTILIZER")
# The two products the registered card scopes in: held animal output, not an input we also buy.
SCOPE = ("WOOL", "MILK")
LAST_DAY = 27


def play(entry, opponent, seed, seat=0):
    from kaggle_environments import make
    with recording() as rows:
        environment = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        environment.run([str(entry), str(opponent)] if seat == 0
                        else [str(opponent), str(entry)])
    steps = environment.steps
    if len(steps) < 720:
        raise RuntimeError("the run issued %d of 720 steps, so an agent raised and the engine swallowed it"
                           % len(steps))
    if {steps[-1][0].status, steps[-1][1].status} != {"DONE"}:
        raise RuntimeError("the episode ended %s / %s, which is a crash to report"
                           % (steps[-1][0].status, steps[-1][1].status))
    sales = {}
    for step, row_seat, operation, item, coins, committed in rows:
        if row_seat != seat or str(operation) != "SELL" or not committed:
            continue
        price = float(coins)
        if price <= 0:
            continue
        sales.setdefault(item, []).append(((step - 1) // STEPS_PER_DAY, price))
    shed_rise_day = {}
    prices = {}
    inventory = {}
    previous = {}
    for step in range(1, len(steps)):
        own = steps[step][0]
        day = (step - 1) // STEPS_PER_DAY
        shed = (own["observation"].get("private") or {}).get("shed") or {}
        for item in PRODUCTS:
            count = int(shed.get(item, 0) or 0)
            if count > previous.get(item, 0) and item not in shed_rise_day:
                shed_rise_day[item] = day
            previous[item] = count
        for item, price in (own["observation"]["market"]["prices"] or {}).items():
            prices.setdefault(item, {})[day] = int(price)
        for item, stock in (own["observation"]["market"]["inventory"] or {}).items():
            inventory.setdefault(item, {})[day] = int(stock)
    return sales, shed_rise_day, prices, inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--late-from", type=int, default=28)
    parser.add_argument("--stage", choices=("ceiling", "impact"), default="ceiling")
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    require_shipped_shape(args.entry)

    episodes = []
    for seed in args.seeds:
        sales, arrived, prices, inventory = play(args.entry, args.opponent, seed)
        raw = (sales, arrived, prices, inventory)
        best_early = {item: max(price for day, price in units if day <= LAST_DAY)
                      for item, units in sales.items() if any(day <= LAST_DAY for day, _ in units)}
        # What a schedule could actually have done: sell only after the good exists, and only at a price
        # the engine really showed on or after the day the first unit of it reached the shed.
        best_after_arrival = {item: max([price for day, price in prices.get(item, {}).items()
                                         if day >= arrived.get(item, 0)] or [0])
                              for item in sales}
        late_units = 0
        ceiling_extra = 0.0
        actionable = 0.0
        realised_late = 0.0
        per_item = {}
        for item, units in sorted(sales.items()):
            late = [price for day, price in units if day >= args.late_from]
            if not late:
                continue
            early_best = best_early.get(item, 0)
            extra = sum(max(0.0, early_best - price) for price in late)
            reachable = sum(max(0.0, best_after_arrival.get(item, 0) - price) for price in late)
            actionable += reachable
            late_units += len(late)
            ceiling_extra += extra
            realised_late += sum(late)
            per_item[item] = {"late_units": len(late), "late_mean_price": round(sum(late) / len(late), 1),
                              "best_earlier_price": early_best, "ceiling_extra": round(extra, 1),
                              "first_day_in_shed": arrived.get(item),
                              "best_price_after_it_existed": best_after_arrival.get(item, 0),
                              "actionable_ceiling": round(reachable, 1)}
        episodes.append({"seed": seed, "units_sold_all_season": sum(len(v) for v in sales.values()),
                         "units_sold_late": late_units, "coins_from_late_sales": round(realised_late, 1),
                         "ceiling_if_late_units_had_gone_at_earlier_best": round(ceiling_extra, 1),
                         "ceiling_only_after_the_good_existed": round(actionable, 1),
                         "per_item": per_item, "_raw": raw})
        print("seed %d: %d units sold in the season, %d on days %d+ bringing %.0f coins; "
              "ceiling for moving them earlier %+.0f coins"
              % (seed, episodes[-1]["units_sold_all_season"], late_units, args.late_from,
                 realised_late, ceiling_extra))
        for item, detail in per_item.items():
            print("   %-11s late %4d at mean %6.1f, best earlier %4d, ceiling %+.0f"
                  % (item, detail["late_units"], detail["late_mean_price"],
                     detail["best_earlier_price"], detail["ceiling_extra"]))

    impact_rows = []
    if args.stage == "impact":
        engine_path = load_engine_source()
        for row, seed in zip(episodes, args.seeds):
            sales, arrived, prices, inventory = row["_raw"]
            for product in SCOPE:
                late = [price for day, price in sales.get(product, []) if day >= args.late_from]
                if not late:
                    continue
                options = []
                for day in range(arrived.get(product, 0), LAST_DAY + 1):
                    if day not in inventory.get(product, {}):
                        continue
                    options.append((day, realised_units(engine_path, product, inventory[product][day],
                                                        len(late))))
                if not options:
                    continue
                best_day, best = max(options, key=lambda entry: entry[1]["proceeds"])
                actual_day = max(day for day, price in sales.get(product, [])
                                 if day >= args.late_from)
                actual = realised_units(engine_path, product,
                                        inventory.get(product, {}).get(actual_day, 10000), len(late))
                impact_rows.append({"seed": seed, "product": product, "late_units": len(late),
                                    "realised_mean_in_the_game": round(sum(late) / len(late), 2),
                                    "model_mean_for_those_units": actual["mean_unit_price"],
                                    "earliest_day_it_existed": arrived.get(product),
                                    "best_release_day": best_day,
                                    "gain_allowing_for_our_own_impact":
                                        round(best["proceeds"] - actual["proceeds"], 1),
                                    "naive_ceiling_for_this_product":
                                        row["per_item"].get(product, {}).get("ceiling_extra", 0.0)})
                print("seed %d %-5s %d late units at a realised mean of %.2f; the model says %.2f for the "
                      "same units from that inventory; moving them to day %d with our own impact allowed "
                      "gains %+.0f coins (naive ceiling was %+.0f)"
                      % (seed, product, len(late), impact_rows[-1]["realised_mean_in_the_game"],
                         actual["mean_unit_price"], best_day,
                         impact_rows[-1]["gain_allowing_for_our_own_impact"],
                         impact_rows[-1]["naive_ceiling_for_this_product"]))
        gains = [row["gain_allowing_for_our_own_impact"] for row in impact_rows]
        naive = [row["naive_ceiling_for_this_product"] for row in impact_rows]
        share = (sum(gains) / sum(naive)) if naive else None
        print("impact-respecting gain: %s coins, median %.0f, = %.0f%% of the zero-impact ceiling"
              % ([round(g) for g in gains], sorted(gains)[len(gains) // 2] if gains else 0,
                 100 * share if share else 0))

    ceilings = [row["ceiling_if_late_units_had_gone_at_earlier_best"] for row in episodes]
    for row in episodes:
        row.pop("_raw", None)
    report = {"kind": "endgame_sell_ceiling", "card_id": "CARD-ENDGAME-SELL-CEILING-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/endgame_sell_ceiling.py --opponent %s --seeds %s"
                        % (args.opponent, " ".join(str(seed) for seed in args.seeds)),
              "note": "per-unit committed sales only; zero market impact allowed for, so this is a "
                      "ceiling and not a forecast",
              "episodes": episodes,
              "impact_respecting": impact_rows,
              "ceiling_per_seed": ceilings,
              "median_ceiling": sorted(ceilings)[len(ceilings) // 2] if ceilings else None,
              "actionable_per_seed": [row["ceiling_only_after_the_good_existed"] for row in episodes],
              "median_actionable": (sorted(row["ceiling_only_after_the_good_existed"] for row in episodes)
                                    [len(episodes) // 2] if episodes else None)}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("wrote", args.out)
    print(json.dumps({"ceiling_per_seed": ceilings, "median": report["median_ceiling"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
