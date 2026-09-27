"""Aggregate the gate G0 bound of CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927 and decide it.

The number that decides is the per-season net at the median fertiliser price: the bonus units a season's
own plant cycles could have won, priced at the price posted in the cycle, minus the fertiliser units that
would not have been sold. The ceiling column repeats that with the loosest assumptions the recording
allows, and the top-tier column says whether the leaders' application counts even fit inside their own
opportunity set, which is the check that keeps this from being a story about arithmetic.

The funding line is quoted per paired cluster in a local screen and a recorded season is one game, so the
comparison is a size reference, not a promotion gate.

Run: python bound_report.py [--in fertilizer_cycle_cap_bound.jsonl]
         [--out fertilizer_headroom_bound.json]
"""
from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from functools import lru_cache
from statistics import mean, median

from kaggle_environments.envs.kaggriculture.kaggriculture import MARKET_PARAMS, market_price

from bound_cycle_cap import ROOT

FUNDING_LINE = 2000.0


@lru_cache(maxsize=None)
def inventory_behind_price(item, price):
    """The market inventory the pinned engine would have posted this price at.

    market_price is non-increasing in inventory on both sides of the anchor, so a bisection finds it, and
    the highest inventory on a matching plateau is taken because that is the pessimistic reading: more
    supply already in the book means the next unit we add sells for less. The recordings give the price and
    not the inventory, so this recovers it rather than assuming a supply level.
    """
    params = MARKET_PARAMS[item]
    low, high = 0, params["I0"] + 4 * params["T"]
    while low < high:
        middle = (low + high + 1) // 2
        if market_price(item, middle) >= price:
            low = middle
        else:
            high = middle - 1
    return low


def realised_average_price(item, posted_price, quantity):
    """What the units would actually have fetched, selling all of them into the curve ourselves."""
    if quantity <= 0:
        return 0.0
    inventory = inventory_behind_price(item, posted_price)
    received = sum(market_price(item, inventory + step) for step in range(1, quantity + 1))
    return received / quantity

FIELDS = ("fertilizer_collected", "fertilizer_applied", "spare_units", "cycles_with_spare_room",
          "cycles_taken", "bonus_units_taken", "units_spent", "gross_at_cycle_cap",
          "net_at_median_cost", "net_at_ceiling_cost", "median_fertilizer_price",
          "unfinished_ongoing_cycles")


def distribution(rows, field):
    values = [float(row.get(field) or 0.0) for row in rows]
    if not values:
        return None
    ordered = sorted(values)
    return {"seasons": len(values), "mean": round(mean(values), 1),
            "median": round(median(values), 1),
            "p05": round(ordered[int(0.05 * (len(ordered) - 1))], 1),
            "p95": round(ordered[int(0.95 * (len(ordered) - 1))], 1),
            "max": round(ordered[-1], 1)}


def package_of_files():
    """Map each recorded episode id to the submission folder it was stored under, without parsing bodies."""
    mapping = {}
    for folder in (ROOT / "replay" / "submissions").glob("*/episodes"):
        for name in os.listdir(folder):
            if name.startswith("episode-"):
                mapping[name.split("-")[1].split(".")[0]] = folder.parent.name
    return mapping


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", default="fertilizer_cycle_cap_bound.jsonl")
    parser.add_argument("--out", default="fertilizer_headroom_bound.json")
    args = parser.parse_args()

    rows, unreadable = [], []
    for line in open(args.source, encoding="utf-8"):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        (unreadable if "unreadable" in row else rows).append(row)
    by_package = defaultdict(list)
    for row in (r for r in rows if r["pool"] == "own"):
        by_package[package_of_files().get(str(row["path"]).split("-")[1], "unknown")].append(row)

    report = {"card_id": "CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927", "gate": "G0",
              "funding_line": FUNDING_LINE, "source_rows": len(rows) + len(unreadable),
              "unreadable": len(unreadable), "first_unreadable": [r.get("unreadable") for r in unreadable[:3]],
              "reader": "bound_cycle_cap.py", "rows": args.source, "pools": {}}
    for pool in ("own", "top_live"):
        members = [row for row in rows if row["pool"] == pool]
        report["pools"][pool] = {
            "seasons": len(members),
            **{field: distribution(members, field) for field in FIELDS},
            "share_at_or_over_funding_line": round(sum(
                1 for row in members if row.get("net_at_median_cost", 0) >= FUNDING_LINE) / len(members), 3)
            if members else None,
        }
    per_crop = defaultdict(lambda: defaultdict(float))
    impacted = []
    halved = []
    for row in rows:
        if row["pool"] != "own":
            continue
        season_impacted = 0.0
        season_half = 0.0
        for crop, values in (row.get("plan_by_crop") or {}).items():
            bonus = int(round(float(values.get("bonus_units") or 0.0)))
            spent = float(values.get("units_spent") or 0.0)
            gross = float(values.get("gross") or 0.0)
            posted = int(round(gross / max(1, bonus)))
            after_our_supply = bonus * realised_average_price(crop, posted, bonus)
            for key in ("cycles", "bonus_units", "units_spent", "gross", "net"):
                per_crop[crop][key] += float(values.get(key) or 0.0)
            per_crop[crop]["gross_after_our_own_supply"] += after_our_supply
            season_impacted += after_our_supply - spent * float(row["median_fertilizer_price"])
            season_half += gross / 2.0 - spent * float(row["median_fertilizer_price"])
        impacted.append(season_impacted)
        halved.append(season_half)
    ordered_half = sorted(halved)
    ordered_impact = sorted(impacted)
    report["price_impact_sensitivity"] = {
        "why": "The bound prices each bonus unit at the posted price of its own cycle, which is what the "
               "premium glut ceiling card says we cannot do: our own extra volume moves the curve. This "
               "variant re-prices every bonus unit through the pinned engine's own curve, recovering the "
               "market inventory from the posted price and selling the added quantity into it. The "
               "half-value variant is a blunt cross-check on the same question.",
        "seasons": len(impacted),
        "mean_net_after_our_own_supply": round(mean(impacted), 1) if impacted else None,
        "median_net_after_our_own_supply": round(median(impacted), 1) if impacted else None,
        "p05_net_after_our_own_supply":
            round(ordered_impact[int(0.05 * (len(ordered_impact) - 1))], 1) if impacted else None,
        "share_at_or_over_funding_line_after_our_own_supply": round(sum(
            1 for value in impacted if value >= FUNDING_LINE) / len(impacted), 3) if impacted else None,
        "mean_net_if_bonus_units_fetch_half": round(mean(halved), 1) if halved else None,
        "median_net_if_bonus_units_fetch_half": round(median(halved), 1) if halved else None,
        "p05_net_if_bonus_units_fetch_half":
            round(ordered_half[int(0.05 * (len(ordered_half) - 1))], 1) if halved else None,
        "share_at_or_over_funding_line_at_half_value": round(sum(
            1 for value in halved if value >= FUNDING_LINE) / len(halved), 3) if halved else None,
    }
    report["our_plan_by_crop"] = {
        crop: {key: round(value, 1) for key, value in values.items()}
        for crop, values in sorted(per_crop.items(), key=lambda item: -item[1]["net"])}
    report["by_own_package"] = {
        package: {"seasons": len(members),
                  "mean_cash": round(mean(row["final_cash"] for row in members), 1),
                  "applied": distribution(members, "fertilizer_applied")["mean"],
                  "cycles_with_spare_room": distribution(members, "cycles_with_spare_room")["mean"],
                  "planning_bound": distribution(members, "net_at_median_cost"),
                  "ceiling_bound": distribution(members, "net_at_ceiling_cost")["mean"]}
        for package, members in sorted(by_package.items(), key=lambda item: -len(item[1]))}
    own = [row for row in rows if row["pool"] == "own"]
    top = [row for row in rows if row["pool"] == "top_live"]
    planning = distribution(own, "net_at_median_cost") or {}
    report["decision"] = {
        "g0_metric": "net at the median fertiliser price, per recorded season of our own games",
        "g0_value": planning,
        "clears_funding_line_on_the_mean": bool(planning.get("mean", 0) >= FUNDING_LINE),
        "clears_funding_line_on_the_median": bool(planning.get("median", 0) >= FUNDING_LINE),
        "clears_funding_line_on_the_fifth_percentile": bool(planning.get("p05", 0) >= FUNDING_LINE),
        "clears_line_after_our_own_supply": {
            "mean": bool(report["price_impact_sensitivity"]["mean_net_after_our_own_supply"] >= FUNDING_LINE),
            "median": bool(report["price_impact_sensitivity"]["median_net_after_our_own_supply"]
                           >= FUNDING_LINE),
            "p05": bool(report["price_impact_sensitivity"]["p05_net_after_our_own_supply"] >= FUNDING_LINE),
        },
        "loosest_ceiling_for_reference": distribution(own, "net_at_ceiling_cost"),
        "top_tier_check": {
            "seasons": len(top),
            "their_cycles_with_spare_room": distribution(top, "cycles_with_spare_room"),
            "their_applied": distribution(top, "fertilizer_applied"),
            "their_planning_bound": distribution(top, "net_at_median_cost"),
            "reading": "if the leaders' application count sits inside their own spare-room cycle count, the "
                       "opportunities this reader finds are the same kind of thing they are already spending on",
        },
        "caveats": [
            "the plan is not charged for walking: a hand has to stand on the tile, which the bound ignores",
            "extra units are priced at the posted price of the cycle, so no price collapse from selling the "
            "extra units is charged, which the premium glut ceiling card says is the binding structural fact",
            "ongoing cycles that the season cut short are counted, not priced, so the time value of a "
            "shortened cycle is reported as a count only",
            "a recorded season is not a paired cluster, so the funding line is read here as a size reference",
        ],
        "next_gate": "G1 only if the mean, the median and the fifth percentile of the bound all clear the "
                     "line; the rule is then priced against its own base on a registered band at G2",
    }
    text = json.dumps(report, indent=1, ensure_ascii=False)
    open(args.out, "w", encoding="utf-8").write(text + "\n")
    own_plan = report["pools"]["own"]
    print("own seasons %d  bound mean %.1f median %.1f p05 %.1f  share over line %s"
          % (own_plan["seasons"], own_plan["net_at_median_cost"]["mean"],
             own_plan["net_at_median_cost"]["median"], own_plan["net_at_median_cost"]["p05"],
             own_plan["share_at_or_over_funding_line"]))
    for crop, values in report["our_plan_by_crop"].items():
        print("  %-11s cycles %6.0f bonus units %6.0f spent %6.0f gross %8.0f net %8.0f"
              % (crop, values["cycles"], values["bonus_units"], values["units_spent"],
                 values["gross"], values["net"]))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
