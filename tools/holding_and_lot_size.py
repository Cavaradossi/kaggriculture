#!/usr/bin/env python3
"""Do the field's winners sell in bigger lots, or do they hold stock and release it later?

The divergence ruler showed that in 67 decisive third-party games the eventual winner posts about a third
fewer sell orders than the loser during the two windows where the cash separates (season days 15-21 and
25-30), with farm work, movement and hiring matching to within 2%. Fewer orders can mean two opposite
programmes, so this separates them with quantities a replay states outright:

  * units per sell order - the same goods in fewer, larger lots, or
  * units actually held in the shed and on the workers during the window - stock being carried.

Shape read off the files: `observation.private.shed` is an `item -> count` dict and
`observation.private.inventories` is one such dict per worker unit; a market order is
`["SELL", item, count]`. Seeds are not goods for sale and are excluded from holdings.

Offline and read-only: 0 engine games, no network.

Run:  python tools/holding_and_lot_size.py --episode-list <paths> [--windows 15-21,25-30] [--out <json>]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_WINDOWS = "1-9,15-21,25-30"
STEPS_PER_DAY = 24


def units_held(record):
    """Goods this seat is sitting on: shed plus whatever its workers are carrying. Seeds excluded."""
    private = (record.get("observation") or {}).get("private") or {}
    held = sum(int(count) for count in (private.get("shed") or {}).values())
    for slot in (private.get("inventories") or []):
        held += sum(int(count) for count in (slot or {}).values())
    return held


def _is_count(value):
    try:
        return int(value) > 0
    except (TypeError, ValueError):
        return False


def sell_order_sizes(record):
    action = record.get("action") or {}
    return [int(order[2]) for order in (action.get("market") or [])
            if isinstance(order, (list, tuple)) and len(order) > 2
            and order[0] == "SELL" and _is_count(order[2])]


def sold_items(record):
    """Item -> units for this step's sell orders. An order without a count is not a posted lot."""
    action = record.get("action") or {}
    out = {}
    for order in (action.get("market") or []):
        if isinstance(order, (list, tuple)) and len(order) > 2 and order[0] == "SELL" and _is_count(order[2]):
            out[str(order[1])] = out.get(str(order[1]), 0) + int(order[2])
    return out


def summarise(games):
    sizes, holdings, orders, posted = [], [], 0, 0
    items = {}
    for game in games:
        boundaries = game["boundaries"]
        holdings += [b["units_held"] for b in boundaries]
        sizes += [size for b in boundaries for size in b["sell_order_sizes"]]
        orders += sum(len(b["sell_order_sizes"]) for b in boundaries)
        posted += sum(sum(b["sell_order_sizes"]) for b in boundaries)
        for boundary in boundaries:
            for item, count in (boundary.get("sold_items") or {}).items():
                items[item] = items.get(item, 0) + count
    games_count = len(games) or 1
    return {"games": len(games),
            "mean_units_held": round(statistics.fmean(holdings), 1) if holdings else None,
            "median_lot_units": round(statistics.median(sizes), 1) if sizes else None,
            "sell_orders_per_game": round(orders / games_count, 2),
            "units_posted_per_game": round(posted / games_count, 1),
            "units_posted_per_item_per_game": {item: round(count / games_count, 1)
                                              for item, count in sorted(items.items(),
                                                                        key=lambda kv: -kv[1])}}


def seat_window(game, seat, first_day, last_day):
    """Sample the last step of each season day in the window, from that seat's own point of view."""
    steps = game["steps"]
    boundaries = []
    for day in range(first_day - 1, last_day):
        index = (day + 1) * STEPS_PER_DAY - 1
        if index >= len(steps):
            index = len(steps) - 1
        record = steps[index][seat]
        boundaries.append({"units_held": units_held(record), "sell_order_sizes": sell_order_sizes(record),
                           "sold_items": sold_items(record)})
    return {"boundaries": boundaries}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode-list", required=True)
    parser.add_argument("--our-team", default=None,
                        help="set when the games include our package; otherwise winner is by result")
    parser.add_argument("--windows", default=DEFAULT_WINDOWS, help="1-based season-day windows, e.g. 15-21,25-30")
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results/action-divergence-in-thin-losses/holding_and_lot_size.json"))
    args = parser.parse_args()

    windows = [tuple(int(v) for v in part.split("-")) for part in args.windows.split(",")]
    paths = [line.strip() for line in
             pathlib.Path(args.episode_list).read_text(encoding="utf-8").splitlines() if line.strip()]

    games = []
    for path in paths:
        episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        rewards = episode.get("rewards") or [None, None]
        names = episode.get("info", {}).get("TeamNames") or []
        if rewards[0] is None or len(episode["steps"]) < STEPS_PER_DAY:
            continue
        if args.our_team and args.our_team in names:
            ours, theirs = names.index(args.our_team), 1 - names.index(args.our_team)
        else:
            ours, theirs = (0, 1) if rewards[0] >= rewards[1] else (1, 0)
        games.append({"file": pathlib.Path(path).name, "teams": names, "rewards": rewards,
                      "steps": episode["steps"], "winner_seat": ours, "loser_seat": theirs,
                      "decisive": rewards[0] != rewards[1]})
        print("  read", pathlib.Path(path).name, flush=True)

    decisive = [game for game in games if game["decisive"]]
    document = {"kind": "holding-and-lot-size",
                "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": " ".join([sys.executable, "tools/holding_and_lot_size.py"] + sys.argv[1:]),
                "games": len(games), "decisive_games": len(decisive), "windows": args.windows,
                "by_window": {}, "caveats": [
                    "holdings are read from each seat's own private view at the last step of a day, so "
                    "goods sold during that day are already gone from the number",
                    "a lot's size is what the order asked for, not what filled: refusals are counted at "
                    "the posted size, which is the behaviour a programme controls",
                    "winner and loser are labelled by the result of the same game, so this is a paired "
                    "comparison inside a game, not a comparison between opponents",
                ]}
    for first_day, last_day in windows:
        label = "days_%d_%d" % (first_day, last_day)
        winners = [seat_window(g, g["winner_seat"], first_day, last_day) for g in decisive]
        losers = [seat_window(g, g["loser_seat"], first_day, last_day) for g in decisive]
        document["by_window"][label] = {"winner": summarise(winners), "loser": summarise(losers)}
        w, l = document["by_window"][label]["winner"], document["by_window"][label]["loser"]
        print("  %-12s winner: held %6s  lot %6s  orders %6s  posted %7s | loser: held %6s  lot %6s  "
              "orders %6s  posted %7s" % (label, w["mean_units_held"], w["median_lot_units"],
                                          w["sell_orders_per_game"], w["units_posted_per_game"],
                                          l["mean_units_held"], l["median_lot_units"],
                                          l["sell_orders_per_game"], l["units_posted_per_game"]), flush=True)

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
