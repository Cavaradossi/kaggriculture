#!/usr/bin/env python3
"""Audit sale throughput and inventory pressure in submission replays.

The replay stores an action beside the observation produced by that action.
For a SELL, the preceding observation therefore contains the conservative
pre-market shed balance and initial quote.  When every requested unit is
already present there, the conservative fulfilled-unit count is exact; a
same-turn DROP can only increase fulfillment.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.operator_identity import team_name_aliases  # noqa: E402
from tools.replay_io import discover_episode_files, load_episode, team_seats  # noqa: E402


SELLABLE = (
    "WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
    "EGG", "MILK", "WOOL", "FERTILIZER",
)


def _mean(records, key):
    values = [float(record[key]) for record in records]
    return statistics.mean(values) if values else None


def _summarize(records):
    if not records:
        return {"matches": 0}
    products = {}
    for item in SELLABLE:
        products[item] = {
            "fulfilled_lower_bound_mean": statistics.mean(
                record["fulfilled_lower_bound"].get(item, 0) for record in records
            ),
            "initial_quote_weighted_mean": statistics.mean(
                record["initial_quote_weighted"].get(item, 0.0) for record in records
            ),
        }
    return {
        "matches": len(records),
        "wins": sum(record["won"] for record in records),
        "mean_margin": _mean(records, "margin"),
        "mean_reward": _mean(records, "reward"),
        "mean_fulfilled_lower_bound": _mean(records, "fulfilled_total_lower_bound"),
        "mean_sell_orders": _mean(records, "sell_orders"),
        "mean_max_shed_units": _mean(records, "max_shed_units"),
        "mean_shed_90_steps": _mean(records, "shed_90_steps"),
        "mean_final_sellable_units": _mean(records, "final_sellable_units"),
        "total_pre_market_shortfall": sum(
            record["pre_market_shortfall"] for record in records
        ),
        "products": products,
    }


def audit_episode(path, team):
    replay = load_episode(path)
    seats = team_seats(replay, team)
    if len(seats) != 1:
        return None
    seat = seats[0]
    other = 1 - seat
    fulfilled = Counter()
    requested = Counter()
    quote_numerator = Counter()
    quote_denominator = Counter()
    sell_orders = 0
    shortfall = 0
    max_shed = 0
    shed_90_steps = 0
    final_shed = {}
    previous_observation = None

    for row in replay["steps"]:
        if not isinstance(row, list) or len(row) <= seat:
            continue
        record = row[seat]
        observation = record.get("observation") or {}
        shed = (observation.get("private") or {}).get("shed") or {}
        shed_units = sum(int(value or 0) for value in shed.values())
        max_shed = max(max_shed, shed_units)
        shed_90_steps += int(shed_units >= 90)
        final_shed = dict(shed)

        if previous_observation is not None:
            prior_shed = (
                (previous_observation.get("private") or {}).get("shed") or {}
            )
            prior_prices = (
                (previous_observation.get("market") or {}).get("prices") or {}
            )
            action = record.get("action") or {}
            for order in action.get("market") or []:
                if not (isinstance(order, list) and len(order) >= 3
                        and order[0] == "SELL"):
                    continue
                item = order[1]
                quantity = int(order[2])
                available = int(prior_shed.get(item, 0) or 0)
                lower_bound = min(quantity, available)
                requested[item] += quantity
                fulfilled[item] += lower_bound
                shortfall += max(0, quantity - available)
                quote_numerator[item] += lower_bound * float(
                    prior_prices.get(item, 0) or 0
                )
                quote_denominator[item] += lower_bound
                sell_orders += 1
        previous_observation = observation

    rewards = replay["rewards"]
    return {
        "episode_id": int(replay["info"]["EpisodeId"]),
        "seat": seat,
        "reward": float(rewards[seat]),
        "opponent_reward": float(rewards[other]),
        "margin": float(rewards[seat] - rewards[other]),
        "won": bool(rewards[seat] > rewards[other]),
        "sell_orders": sell_orders,
        "requested": dict(sorted(requested.items())),
        "fulfilled_lower_bound": dict(sorted(fulfilled.items())),
        "fulfilled_total_lower_bound": sum(fulfilled.values()),
        "pre_market_shortfall": shortfall,
        "initial_quote_weighted": {
            item: quote_numerator[item] / quote_denominator[item]
            for item in sorted(quote_denominator)
            if quote_denominator[item]
        },
        "max_shed_units": max_shed,
        "shed_90_steps": shed_90_steps,
        "final_sellable_units": sum(
            int(final_shed.get(item, 0) or 0) for item in SELLABLE
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("replay_root")
    parser.add_argument("--team", default=",".join(team_name_aliases()),
                        help="Team name(s) that count as ours, comma-separated. "
                             "Default: every operator alias (OnlyFarms + former "
                             "Hoo Woo) — a submission outlives the rename, so a "
                             "single literal would abort the whole audit.")
    parser.add_argument("--close-loss", type=float, default=6000.0)
    parser.add_argument("--output")
    args = parser.parse_args()
    args.team = tuple(part.strip() for part in args.team.split(",") if part.strip())

    episodes = []
    for path in discover_episode_files(args.replay_root, strict=True):
        record = audit_episode(path, args.team)
        if record is not None:
            episodes.append(record)
    episodes.sort(key=lambda record: record["episode_id"])
    wins = [record for record in episodes if record["won"]]
    losses = [record for record in episodes if not record["won"]]
    close_losses = [
        record for record in losses if record["margin"] >= -args.close_loss
    ]
    result = {
        "schema_version": 1,
        "team": args.team,
        "method": {
            "fulfilled": "min(requested, preceding_observation_shed)",
            "quote": "preceding_observation_initial_market_price",
            "boundary": (
                "Fulfillment is a conservative lower bound when a same-turn "
                "DROP adds stock before market processing. It is exact for a "
                "collection when total_pre_market_shortfall is zero."
            ),
        },
        "summary": {
            "all": _summarize(episodes),
            "wins": _summarize(wins),
            "losses": _summarize(losses),
            "close_losses": _summarize(close_losses),
        },
        "episodes": episodes,
    }
    payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as target:
            target.write(payload)
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
