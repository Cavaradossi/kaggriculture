#!/usr/bin/env python3
"""Stage C of CARD-TOP-TIER-CASH-PROVENANCE-20260919: rank the measured differences.

Reads the per-seat profiles written by tools/replay_seat_provenance.py and reports,
for each team, what it actually issued and what it ended with. Only quantities that
are read directly off the recorded steps are used here: rewards, market orders by
verb and item, worker commands by verb, and the resource state in the final
observation. The money-bucket attribution is carried along for reference but is not
used for ranking, because it is the one part of the instrument that needs an
assumption about which step an order was charged in.
"""
from __future__ import annotations

import argparse
import io
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone

ORDER_VERBS = ("SELL", "HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL")
WORK_VERBS = ("PLANT", "WATER", "HARVEST", "FERTILIZE", "COLLECT_FERTILIZER",
              "PICKUP", "DROP", "PLACE", "PASS")


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def margin_by_episode(document):
    """Own reward minus the other seat's reward, keyed to each profile row."""
    by_episode = defaultdict(dict)
    for row in document["profiles"]:
        by_episode[row["episode_id"]][row["seat"]] = row
    margins = {}
    for episode_id, seats in by_episode.items():
        if len(seats) < 2:
            continue
        for seat, row in seats.items():
            other = seats[1 - seat]
            margins[(episode_id, seat)] = row["reward"] - other["reward"]
    return margins


def team_rows(document, ranks):
    margins = margin_by_episode(document)
    groups = defaultdict(list)
    for row in document["profiles"]:
        team = row["team_name"]
        if not team or team == row["opponent_name"]:
            continue
        groups[team].append((row, margins.get((row["episode_id"], row["seat"]))))
    rows = []
    for team, items in groups.items():
        usable = [item for item in items if item[1] is not None]
        if not usable:
            continue
        entry = {"team": team, "rank": ranks.get(team), "episodes": len(usable),
                 "reward_mean": round(statistics.fmean(row["reward"] for row, _ in usable), 1),
                 "margin_mean": round(statistics.fmean(margin for _, margin in usable), 1),
                 "wins": sum(1 for _, margin in usable if margin > 0)}
        for verb in ORDER_VERBS:
            entry[f"order_{verb}"] = round(statistics.fmean(
                row["orders_issued"].get(verb, 0) for row, _ in usable), 1)
        for verb in WORK_VERBS:
            entry[f"work_{verb}"] = round(statistics.fmean(
                row["worker_actions"].get(verb, 0) for row, _ in usable), 1)
        for key in ("quadrants", "workers", "planted_tiles", "fertilised_tiles",
                    "shed_units", "animals"):
            values = [row["final_state"].get(key) for row, _ in usable]
            if key == "animals":
                entry["final_animals"] = round(statistics.fmean(
                    sum((row["final_state"].get("animals") or {}).values()) for row, _ in usable), 2)
            elif all(isinstance(value, (int, float)) for value in values):
                entry[f"final_{key}"] = round(statistics.fmean(values), 2)
        units = defaultdict(list)
        for row, _ in usable:
            for key, value in (row["units_issued"] or {}).items():
                units[key].append(value)
        entry["sell_units_by_product"] = {
            key.split(" ", 1)[1]: round(statistics.fmean(values), 1)
            for key, values in sorted(units.items()) if key.startswith("SELL ")}
        entry["provenance_reference"] = {
            key: round(statistics.fmean(row["provenance"][key] for row, _ in usable), 1)
            for key in ("sell_credit", "purchase_cost", "hire_spend", "land_spend",
                        "mixed_trade_net")}
        entry["ambiguous_money_steps_mean"] = round(statistics.fmean(
            row["ambiguous_money_steps"] for row, _ in usable), 1)
        rows.append(entry)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("census", nargs="+", help="census JSON files to merge")
    parser.add_argument("--selection", help="top-team selection JSON, for ranks")
    parser.add_argument("--ours", default="OnlyFarms", help="team name to mark as ours")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    ranks = {}
    if args.selection:
        selection = load(args.selection)
        ranks = {row["team_name"]: row["rank"] for row in selection.get("leaderboard", [])}
    rows = []
    for path in args.census:
        rows.extend(team_rows(load(path), ranks))
    rows.sort(key=lambda row: (row["rank"] is None, row["rank"] or 0, -row["margin_mean"]))

    report = {
        "schema_version": 1,
        "kind": "top_tier_cash_provenance_report",
        "card": "CARD-TOP-TIER-CASH-PROVENANCE-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(["tools/top_tier_census_report.py", *args.census]),
        "ranking_basis": "recorded rewards, issued orders, issued worker commands and final state only",
        "teams": rows,
    }
    text = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")

    out = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    columns = ("rank", "team", "episodes", "wins", "reward_mean", "margin_mean",
               "order_SELL", "order_HIRE", "order_BUY_LAND", "order_BUY_SEED",
               "work_FERTILIZE", "work_COLLECT_FERTILIZER", "work_PLANT", "work_WATER",
               "work_HARVEST", "final_quadrants", "final_workers", "final_animals")
    out.write(" ".join(f"{name:>13}" for name in columns) + "\n")
    for row in rows:
        out.write(" ".join(f"{str(row.get(name, ''))[:13]:>13}" for name in columns) + "\n")
    out.flush()
    print(json.dumps({"teams": len(rows), "out": args.out}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
