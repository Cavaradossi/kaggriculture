#!/usr/bin/env python3
"""Derived market audit from raw submission replays (not a win-rate oracle).

Reads catalog + raw episode JSON and writes a JSON report. Hypotheses must be
checked against these numbers AND the original files, never document summaries.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode, team_seats  # noqa: E402

SELLABLE = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")
FOCUS = ("STRAWBERRY", "WOOL", "WHEAT", "MELON", "MILK")


def _mean(values):
    return float(statistics.mean(values)) if values else 0.0


def _median(values):
    return float(statistics.median(values)) if values else 0.0


def audit_episode(path, team):
    replay = load_episode(path)
    seats = team_seats(replay, team)
    self_play = seats == [0, 1] or len(seats) != 1
    our = None if self_play else seats[0]
    rewards = [float(x) for x in replay["rewards"][:2]]
    row = {
        "episode_id": int(replay["info"]["EpisodeId"]),
        "teams": list(replay.get("info", {}).get("TeamNames") or []),
        "self_play": bool(self_play),
        "rewards": rewards,
        "sold": {item: 0 for item in SELLABLE},
        "opp_sold": {item: 0 for item in SELLABLE},
        "final_sellable": {item: 0 for item in SELLABLE},
        "final_prices": {},
        "mean_prices": {item: [] for item in FOCUS},
        "animals_bought": {"COW": 0, "SHEEP": 0, "GOOSE": 0},
    }
    if our is None:
        row["outcome"] = "self_play"
        row["margin"] = 0.0
        return row
    opp = 1 - our
    row["our_seat"] = our
    row["our_reward"] = rewards[our]
    row["opp_reward"] = rewards[opp]
    row["margin"] = rewards[our] - rewards[opp]
    if row["margin"] > 0:
        row["outcome"] = "win"
    elif row["margin"] < 0:
        row["outcome"] = "loss"
    else:
        row["outcome"] = "draw"

    for step in replay["steps"]:
        if not isinstance(step, list) or len(step) < 2:
            continue
        obs = (step[0].get("observation") or {}) if isinstance(step[0], dict) else {}
        prices = ((obs.get("market") or {}).get("prices")) or {}
        for item in FOCUS:
            if item in prices:
                row["mean_prices"][item].append(float(prices[item]))
        for seat, bucket in ((our, "sold"), (opp, "opp_sold")):
            action = step[seat].get("action") if isinstance(step[seat], dict) else None
            market = (action or {}).get("market") if isinstance(action, dict) else None
            if not isinstance(market, list):
                continue
            for order in market:
                if not isinstance(order, list) or len(order) < 3:
                    continue
                if order[0] == "SELL" and order[1] in SELLABLE:
                    row[bucket][order[1]] += int(order[2] or 0)
                elif order[0] == "BUY_ANIMAL" and order[1] in row["animals_bought"]:
                    if seat == our:
                        row["animals_bought"][order[1]] += int(order[2] or 0)

    last = replay["steps"][-1][our]
    last_obs = last.get("observation") or {}
    priv = last_obs.get("private") or {}
    shed = priv.get("shed") or {}
    for item in SELLABLE:
        row["final_sellable"][item] = int(shed.get(item, 0) or 0)
    invs = priv.get("inventories") or []
    for inv in invs:
        if not isinstance(inv, dict):
            continue
        for item in SELLABLE:
            row["final_sellable"][item] += int(inv.get(item, 0) or 0)
    last_prices = ((last_obs.get("market") or {}).get("prices")) or {}
    row["final_prices"] = {item: float(last_prices.get(item) or 0) for item in FOCUS}
    row["mean_prices"] = {item: _mean(vals) for item, vals in row["mean_prices"].items()}
    row["sold_total"] = sum(row["sold"].values())
    row["opp_sold_total"] = sum(row["opp_sold"].values())
    row["final_sellable_total"] = sum(row["final_sellable"].values())
    return row


def _group_means(rows, key, nested=None):
    wins = [r for r in rows if r.get("outcome") == "win"]
    losses = [r for r in rows if r.get("outcome") == "loss"]

    def avg(group, item=None):
        if item is None:
            return _mean([r[key] for r in group])
        return _mean([r[key].get(item, 0) for r in group])

    if nested:
        return {
            "win": {item: avg(wins, item) for item in nested},
            "loss": {item: avg(losses, item) for item in nested},
        }
    return {"win": avg(wins), "loss": avg(losses)}


def summarize(rows):
    real = [r for r in rows if not r.get("self_play")]
    wins = [r for r in real if r.get("outcome") == "win"]
    losses = [r for r in real if r.get("outcome") == "loss"]
    draws = [r for r in real if r.get("outcome") == "draw"]
    margins = [r["margin"] for r in real]
    return {
        "episodes_raw": len(rows),
        "self_play": sum(1 for r in rows if r.get("self_play")),
        "public_or_completed": len(real),
        "wins": len(wins),
        "losses": len(losses),
        "draws": len(draws),
        "win_rate": (len(wins) / len(real)) if real else None,
        "mean_margin": _mean(margins),
        "median_margin": _median(margins),
        "mean_our_reward": _mean([r["our_reward"] for r in real]),
        "mean_opp_reward": _mean([r["opp_reward"] for r in real]),
        "sold_throughput": _group_means(real, "sold", SELLABLE),
        "sold_total": _group_means(real, "sold_total"),
        "final_sellable_total": {
            "win": _mean([r["final_sellable_total"] for r in wins]),
            "loss": _mean([r["final_sellable_total"] for r in losses]),
            "all": _mean([r["final_sellable_total"] for r in real]),
            "max": max((r["final_sellable_total"] for r in real), default=0),
        },
        "mean_prices": _group_means(real, "mean_prices", FOCUS),
        "final_prices": _group_means(real, "final_prices", FOCUS),
        "animals_bought": _group_means(real, "animals_bought", ("COW", "SHEEP", "GOOSE")),
    }


def hypotheses(summary):
    sold = summary["sold_throughput"]
    notes = []
    notes.append(
        "Win/loss sold totals: win=%.1f loss=%.1f (similar iff |delta|/max < 0.15)"
        % (summary["sold_total"]["win"], summary["sold_total"]["loss"])
    )
    notes.append(
        "Final sellable inventory mean=%.2f max=%s"
        % (summary["final_sellable_total"]["all"], summary["final_sellable_total"]["max"])
    )
    for item in ("STRAWBERRY", "WOOL"):
        notes.append(
            "%s mean quote win=%.1f loss=%.1f; sold win=%.1f loss=%.1f"
            % (item,
               summary["mean_prices"]["win"].get(item, 0),
               summary["mean_prices"]["loss"].get(item, 0),
               sold["win"].get(item, 0),
               sold["loss"].get(item, 0))
        )
    return notes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("submission_id")
    parser.add_argument("--team", default="Hoo Woo")
    parser.add_argument("--raw-root", default=None)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    sid = str(args.submission_id)
    raw_root = args.raw_root or os.path.join(
        ROOT, "replay", "submissions", sid, "episodes"
    )
    output = args.output or os.path.join(
        ROOT, "replay_catalog", "submissions", f"{sid}-market-audit.json"
    )
    rows = []
    for name in sorted(os.listdir(raw_root)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(raw_root, name)
        rows.append(audit_episode(path, args.team))
    summary = summarize(rows)
    document = {
        "schema_version": 1,
        "kind": "market_audit",
        "submission_id": sid,
        "team": args.team,
        "summary": summary,
        "hypotheses": hypotheses(summary),
        "episodes": [
            {k: v for k, v in row.items() if k != "mean_prices"}
            for row in rows
        ],
    }
    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"output": output, **summary,
                      "hypotheses": document["hypotheses"]}, indent=2))


if __name__ == "__main__":
    main()
