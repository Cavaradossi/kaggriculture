"""Turn the attribution ledger into the gap table and the reachability verdict.

Reads the per-game profiles written by tools/parent_chassis_attribution.py. Nothing here
plays a game, so the ledger stays the single source and a corrected reading never costs
engine time twice.

Two quantities are kept apart on purpose. The *level* gap is how much more cash the chassis
holds at the end of a day; the *gain* gap is how much more it earned inside that day. Only
gain gaps add up to the final margin, and a day where one side has more cash but earns
nothing is a transfer, not production.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
from pathlib import Path

REACHABLE_CLASSES = {"in_place", "other", "movement"}
MOVEMENT_BOUND_CLASSES = {"needs_different_tile"}
TERMINAL_WINDOW_DAYS = (26, 27, 28, 29)
CASH_KEYS = ("sell_revenue", "spend_product", "spend_seed", "spend_animal", "spend_hire",
             "spend_land")


def cash_totals(cash, window=False):
    """Sum one seat's recorded coins and units over the season, or over the terminal window only.

    These come from tools/market_cash_recorder.py, which watches the engine move the money, so the
    revenue and the spending add back to the observed cash change by construction rather than by
    agreement between two implementations.
    """
    days = TERMINAL_WINDOW_DAYS if window else None
    totals = {key: 0.0 for key in CASH_KEYS}
    totals["units_sold"] = 0
    totals["orders_refused"] = 0
    items = {"revenue_by_item": {}, "units_by_item": {}, "refused_by_item": {}}
    for day, bucket in (cash or {}).items():
        if days is not None and int(day) not in days:
            continue
        for key in CASH_KEYS:
            totals[key] += float(bucket.get(key, 0.0) or 0.0)
        totals["units_sold"] += int(bucket.get("units_sold", 0) or 0)
        totals["orders_refused"] += int(bucket.get("orders_refused", 0) or 0)
        for name, field in (("revenue_by_item", float), ("units_by_item", int),
                            ("refused_by_item", int)):
            for item, value in (bucket.get(name) or {}).items():
                merged = items[name]
                merged[item] = merged.get(item, field(0)) + field(value)
    totals["spend_total"] = sum(totals[key] for key in CASH_KEYS if key != "sell_revenue")
    totals["net"] = totals["sell_revenue"] + totals["spend_total"]
    totals.update(items)
    return {key: (value if isinstance(value, dict) else round(value, 1))
            for key, value in totals.items()}


def window_share(rows):
    """How much of the season gap is earned inside the final four days, per cluster.

    Reported per cluster rather than on the averages, because averaging first would let one
    lucky seed carry the whole claim. The window is market-channel work by construction: the
    difference is in what gets sold and when, not in where a worker stands.
    """
    shares = []
    for row in rows:
        total = -row["margin_parent_minus_chassis"]
        if abs(total) < 1:
            continue
        inside = sum(value for day, value in row["gain_gap_by_day"].items()
                     if int(day) in TERMINAL_WINDOW_DAYS)
        shares.append({"seed": row["seed"], "season_gap": round(total, 1),
                       "terminal_window_gain": round(inside, 1),
                       "share": round(inside / total, 3) if total else None})
    values = [item["terminal_window_gain"] for item in shares]
    ordered = sorted(values)
    return {
        "window_days": list(TERMINAL_WINDOW_DAYS),
        "clusters": shares,
        "median_window_gain_coins": ordered[len(ordered) // 2] if ordered else 0,
        "clusters_where_window_carries_the_gap": sum(1 for value in values if value > 0),
        "clusters_evaluated": len(values),
    }


def load(ledger_path):
    return [json.loads(line) for line in Path(ledger_path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def profile_get(profile, day, field, default=0):
    """Read one field from a day bucket keyed by either int or string day numbers."""
    bucket = profile.get(day) or profile.get(str(day)) or {}
    return bucket.get(field, default)


def per_cluster(records):
    """Collapse the two seat orders of one seed into one cluster reading."""
    clusters = collections.defaultdict(list)
    for record in records:
        clusters[record["seed"]].append(record)
    rows = []
    for seed, group in sorted(clusters.items()):
        daily_gain = collections.defaultdict(float)
        cumulative_level = collections.defaultdict(float)
        verbs = collections.defaultdict(float)
        harvest = collections.defaultdict(float)
        plants = collections.defaultdict(float)
        sell_units = collections.defaultdict(float)
        sell_quoted = collections.defaultdict(float)
        land_days = {"parent": None, "chassis": None}
        hires = collections.defaultdict(float)
        shed_peak = collections.defaultdict(int)
        buy_wheat = collections.defaultdict(float)
        for record in group:
            parent, chassis = record["parent_profile"], record["chassis_profile"]
            for day in range(30):
                parent_gain = (float(profile_get(parent, day, "money_end"))
                               - float(profile_get(parent, day, "money_start")))
                chassis_gain = (float(profile_get(chassis, day, "money_end"))
                                - float(profile_get(chassis, day, "money_start")))
                daily_gain[day] += (chassis_gain - parent_gain) / len(group)
                cumulative_level[day] += (float(profile_get(chassis, day, "money_end"))
                                          - float(profile_get(parent, day, "money_end"))) / len(group)
                for verb_class, count in (profile_get(chassis, day, "verbs_by_class", {}) or {}).items():
                    verbs[verb_class] += count / len(group)
                for verb_class, count in (profile_get(parent, day, "verbs_by_class", {}) or {}).items():
                    verbs[verb_class] -= count / len(group)
                for crop, count in (profile_get(chassis, day, "harvest_by_crop", {}) or {}).items():
                    harvest[crop] += count / len(group)
                for crop, count in (profile_get(parent, day, "harvest_by_crop", {}) or {}).items():
                    harvest[crop] -= count / len(group)
                for crop, count in (profile_get(chassis, day, "plant_by_crop", {}) or {}).items():
                    plants[crop] += count / len(group)
                for crop, count in (profile_get(parent, day, "plant_by_crop", {}) or {}).items():
                    plants[crop] -= count / len(group)
                chassis_market = profile_get(chassis, day, "market", {}) or {}
                parent_market = profile_get(parent, day, "market", {}) or {}
                for item, quantity in (chassis_market.get("sell_units") or {}).items():
                    sell_units[item] += quantity / len(group)
                for item, quantity in (parent_market.get("sell_units") or {}).items():
                    sell_units[item] -= quantity / len(group)
                sell_quoted["chassis"] += float(chassis_market.get("sell_value_quoted", 0)) / len(group)
                sell_quoted["parent"] += float(parent_market.get("sell_value_quoted", 0)) / len(group)
                buy_wheat["chassis"] += float(chassis_market.get("buy_wheat", 0)) / len(group)
                buy_wheat["parent"] += float(parent_market.get("buy_wheat", 0)) / len(group)
                hires["chassis"] += profile_get(chassis, day, "hires_today") / len(group)
                hires["parent"] += profile_get(parent, day, "hires_today") / len(group)
                shed_peak["chassis"] = max(shed_peak["chassis"], profile_get(chassis, day, "shed_total"))
                shed_peak["parent"] = max(shed_peak["parent"], profile_get(parent, day, "shed_total"))
                for side, profile in (("parent", parent), ("chassis", chassis)):
                    quadrants = profile_get(profile, day, "quadrants")
                    if quadrants >= 3 and land_days[side] is None:
                        land_days[side] = day
        cash_columns = {}
        for side, field in (("parent", "parent_cash"), ("chassis", "chassis_cash")):
            for scope, window in (("season", False), ("window", True)):
                parts = [cash_totals(record.get(field), window) for record in group]
                merged = {}
                for name, value in parts[0].items():
                    if isinstance(value, dict):
                        names = sorted({item for part in parts for item in part[name]})
                        merged[name] = {item: round(sum(part[name].get(item, 0) for part in parts)
                                                    / len(parts), 2) for item in names}
                    else:
                        merged[name] = round(sum(part[name] for part in parts) / len(parts), 1)
                cash_columns[f"{side}_{scope}"] = merged
        rows.append({
            "seed": seed,
            "margin_parent_minus_chassis": sum(item["parent_reward"] - item["chassis_reward"]
                                               for item in group) / len(group),
            "gain_gap_by_day": {str(day): round(value, 1) for day, value in daily_gain.items()
                                if abs(value) > 0.5},
            "level_gap_by_day": {str(day): round(cumulative_level[day], 0) for day in (2, 5, 9,
                                       12, 15, 20, 25, 29)},
            "verb_class_balance_chassis_minus_parent": {k: round(v, 1) for k, v in sorted(verbs.items())},
            "harvest_balance_chassis_minus_parent": {k: round(v, 2) for k, v in sorted(harvest.items())},
            "plant_balance_chassis_minus_parent": {k: round(v, 2) for k, v in sorted(plants.items())},
            "sell_unit_balance_chassis_minus_parent": {k: round(v, 2) for k, v in sorted(sell_units.items())},
            "sell_quoted_value": {k: round(v, 0) for k, v in sell_quoted.items()},
            "buy_wheat_units": {k: round(v, 1) for k, v in buy_wheat.items()},
            "hires_per_season": {k: round(v, 1) for k, v in hires.items()},
            "shed_peak": dict(shed_peak),
            "day_reaching_three_quadrants": land_days,
            **cash_columns,
        })
    return rows


def instrument_checks(records):
    """Aggregate the coin recorder's own validity gate over every arm in the ledger.

    Each game carries the result of checking the recorded coins against that farm's observed cash
    change, day by day, for both seats. If any arm fails, the split in this report is not usable,
    so the count is published next to the numbers rather than buried in the ledger.
    """
    checks = [record.get("cash_checks") or {} for record in records]
    return {
        "arms": len(records),
        "arms_with_checks": sum(1 for item in checks if item),
        "arms_daily_identity_ok": sum(1 for item in checks if item.get("daily_identity_ok")),
        "seat_days_checked": sum(int(item.get("days_checked", 0) or 0) for item in checks),
        "coin_movements_recorded": sum(int(item.get("rows", 0) or 0) for item in checks),
        "orders_refused": sum(int(item.get("refused_orders", 0) or 0) for item in checks),
        "statuses": sorted({status for record in records for status in record["statuses"]}),
    }


def revenue_against_spending(rows):
    """Split the gap into what each side sold for and what each side bought, per cluster.

    This is the reading A0 was left without. The two components add to the margin, so the check
    that revenue plus spending equals the observed season gap is what makes the split a measurement
    rather than a story: a component that does not add up is reported as broken, not rounded away.
    """
    fields = ("sell_revenue", "spend_total", "units_sold", "orders_refused")
    out = {}
    for scope in ("season", "window"):
        parent_key, chassis_key = f"parent_{scope}", f"chassis_{scope}"
        gaps = {field: sum(row[chassis_key][field] - row[parent_key][field] for row in rows)
                / len(rows) for field in fields}
        out[scope] = {field: round(value, 1) for field, value in gaps.items()}
        out[scope]["clusters_selling_more_revenue"] = sum(
            1 for row in rows if row[chassis_key]["sell_revenue"] > row[parent_key]["sell_revenue"])
        out[scope]["clusters_spending_more"] = sum(
            1 for row in rows
            if row[chassis_key]["spend_total"] < row[parent_key]["spend_total"])
        out[scope]["coins_per_unit_sold"] = {
            side: round(sum(row[f"{side}_{scope}"]["sell_revenue"] for row in rows)
                        / max(sum(row[f"{side}_{scope}"]["units_sold"] for row in rows), 1), 2)
            for side in ("parent", "chassis")}
    for scope in ("season", "window"):
        components = out[scope]["sell_revenue"] + out[scope]["spend_total"]
        if scope == "season":
            observed = -sum(row["margin_parent_minus_chassis"] for row in rows) / len(rows)
            out["identity"] = {"components_coins_per_cluster": round(components, 1),
                               "observed_season_gap_coins_per_cluster": round(observed, 1),
                               "unexplained_coins": round(components - observed, 1)}
        else:
            window_gains = [sum(value for day, value in row["gain_gap_by_day"].items()
                                if int(day) in TERMINAL_WINDOW_DAYS) for row in rows]
            out["identity"]["window_components_coins_per_cluster"] = round(components, 1)
            out["identity"]["window_gain_gap_coins_per_cluster"] = round(
                sum(window_gains) / len(rows), 1)
    return out


def volume_price_and_mix(rows, scope):
    """Split the revenue gap per product into more goods against a better moment on the same goods.

    The two terms are exact by construction, since for each product the revenue change equals the
    unit change at the entry's own realized price plus the package's units times the price change.
    The reconciliation column proves nothing was dropped. Only the second term is a candidate for a
    market-channel layer, and even then the unit price is a shared quantity: the package's better
    moment may be one the entry could not have taken because the package's own selling caused it.
    """
    parents, chassis = {}, {}
    for row in rows:
        for side, target in ((f"parent_{scope}", parents), (f"chassis_{scope}", chassis)):
            for name, field in (("units_by_item", "units"), ("revenue_by_item", "revenue")):
                for item, value in (row[side].get(name) or {}).items():
                    bucket = target.setdefault(item, {"units": 0.0, "revenue": 0.0})
                    bucket[field] += float(value)
    volume = price = revenue_gap = 0.0
    per_item = {}
    for item in sorted(set(parents) | set(chassis)):
        unit_parent, coin_parent = parents.get(item, {}).get("units", 0.0), parents.get(item, {}).get("revenue", 0.0)
        unit_chassis, coin_chassis = chassis.get(item, {}).get("units", 0.0), chassis.get(item, {}).get("revenue", 0.0)
        price_parent = coin_parent / unit_parent if unit_parent else 0.0
        price_chassis = coin_chassis / unit_chassis if unit_chassis else 0.0
        volume += (unit_chassis - unit_parent) * price_parent
        price += unit_chassis * (price_chassis - price_parent)
        revenue_gap += coin_chassis - coin_parent
        per_item[item] = {"units_parent": round(unit_parent / len(rows), 1),
                          "units_chassis": round(unit_chassis / len(rows), 1),
                          "coins_per_unit_parent": round(price_parent, 2),
                          "coins_per_unit_chassis": round(price_chassis, 2),
                          "volume_effect": round((unit_chassis - unit_parent) * price_parent / len(rows), 1),
                          "price_effect": round(unit_chassis * (price_chassis - price_parent) / len(rows), 1)}
    scale = 1.0 / len(rows)
    return {"scope": scope, "per_item": per_item,
            "revenue_gap_coins_per_cluster": round(revenue_gap * scale, 1),
            "volume_effect_coins_per_cluster": round(volume * scale, 1),
            "price_effect_coins_per_cluster": round(price * scale, 1),
            "reconciliation": round((volume + price - revenue_gap) * scale, 2)}


def verdict(rows, funding_line):
    """Where the gap lives and how much of it a displacement-free layer can touch."""
    gain_days = collections.defaultdict(float)
    for row in rows:
        for day, value in row["gain_gap_by_day"].items():
            gain_days[int(day)] += value / len(rows)
    ordered = sorted(gain_days.items(), key=lambda item: -abs(item[1]))
    verbs = collections.defaultdict(float)
    harvest = collections.defaultdict(float)
    sell = collections.defaultdict(float)
    for row in rows:
        for key, value in row["verb_class_balance_chassis_minus_parent"].items():
            verbs[key] += value / len(rows)
        for key, value in row["harvest_balance_chassis_minus_parent"].items():
            harvest[key] += value / len(rows)
        for key, value in row["sell_unit_balance_chassis_minus_parent"].items():
            sell[key] += value / len(rows)
    movement_bound = -verbs.get("needs_different_tile", 0.0)
    return {
        "funding_line_coins_per_cluster": funding_line,
        "mean_gap_coins_per_cluster": round(sum(row["margin_parent_minus_chassis"] for row in rows)
                                            / len(rows), 1),
        "largest_gain_days_chassis_ahead": [{"day": day, "gain_gap": round(value, 1)}
                                            for day, value in ordered[:8]],
        "verb_class_balance": {key: round(value, 1) for key, value in sorted(verbs.items())},
        "harvest_balance": {key: round(value, 2) for key, value in sorted(harvest.items())},
        "sell_unit_balance": {key: round(value, 2) for key, value in sorted(sell.items())},
        "extra_tile_bound_work_units_per_game": round(movement_bound, 1),
        "reading": "the verb balance is a description of where the two programs differ, not a "
                   "price tag. Only a difference that can be produced through the market channel "
                   "or on a tile a worker already stands on counts toward the reachable line.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--funding-line", type=int, default=3000,
                        help="frozen in the preregistration; not retuned after reading")
    args = parser.parse_args()
    records = load(args.ledger)
    rows = per_cluster(records)
    report = {
        "kind": "parent_chassis_gap_report",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/parent_chassis_gap_report.py --ledger {args.ledger}",
        "correction": "attribution.json computed its daily column with a formula that mixed the "
                      "chassis end level with the parent own-day gain; that file stays for the "
                      "audit trail and this report supersedes its daily reading",
        "clusters": len(rows),
        "instrument_checks": instrument_checks(records),
        "per_cluster": rows,
        "terminal_window": window_share(rows),
        "revenue_against_spending": revenue_against_spending(rows),
        "volume_price_and_mix": {scope: volume_price_and_mix(rows, scope)
                                 for scope in ("season", "window")},
        "verdict": verdict(rows, args.funding_line),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    split = report["volume_price_and_mix"]
    print(json.dumps({"instrument_checks": report["instrument_checks"],
                      "revenue_against_spending": report["revenue_against_spending"],
                      "volume_price_and_mix": {scope: {key: value for key, value in item.items()
                                                       if key != "per_item"}
                                               for scope, item in split.items()},
                      "largest_price_effects": {
                          scope: sorted(split[scope]["per_item"].items(),
                                        key=lambda entry: -abs(entry[1]["price_effect"]))[:5]
                          for scope in split},
                      "verdict": report["verdict"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
