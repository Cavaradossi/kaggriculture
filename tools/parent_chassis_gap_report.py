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
        })
    return rows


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
        "per_cluster": rows,
        "terminal_window": window_share(rows),
        "verdict": verdict(rows, args.funding_line),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["verdict"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
