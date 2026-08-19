#!/usr/bin/env python3
"""Multi-dimension Observe slices of TOP-N replays.

Outcomes, not causes. Do not clone. Used to size the search grid.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode  # noqa: E402

CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMALS = ("COW", "SHEEP", "GOOSE", "CHICKEN")
PRODUCTS = CROPS + ("EGG", "MILK", "WOOL", "FERTILIZER")


def _farm(obs, seat):
    farms = obs.get("farms") or []
    if seat < len(farms) and isinstance(farms[seat], dict):
        return farms[seat]
    return {}


def _counts(farm):
    crops = Counter()
    animals = Counter()
    weeds = 0
    for row in farm.get("tiles") or []:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "PLANT" and tile.get("crop"):
                crops[str(tile["crop"])] += 1
            elif kind in ("ANIMAL", "PASTURE", "COOP"):
                animals[str(tile.get("animal") or tile.get("type") or "UNK")] += 1
            elif kind == "WEED":
                weeds += 1
    return crops, animals, weeds


def _market_ops(action):
    if not isinstance(action, dict):
        return []
    out = []
    for command in action.get("market") or []:
        if isinstance(command, list) and command:
            out.append(command)
    return out


def slice_episode(path, seat):
    replay = load_episode(path)
    seat = int(seat)
    rewards = replay.get("rewards") or [0, 0]
    land_events = []
    sell_by_product = Counter()
    buy_seed_by_crop = Counter()
    buy_animal = Counter()
    hire_n = 0
    first_sell_day = None
    first_concentrated_sell_day = None
    daily_sell = Counter()
    shops_first = {}
    day_rows = {}
    prev_q = 0
    cash_at_land = {}
    for index, row in enumerate(replay.get("steps") or []):
        if not isinstance(row, list) or seat >= len(row):
            continue
        item = row[seat] or {}
        obs = item.get("observation") or {}
        day = int(obs.get("day") or 0)
        hour = int(obs.get("hour") or 0)
        farm = _farm(obs, seat)
        quads = len(farm.get("unlocked_quadrants") or ["NW"])
        money = farm.get("money")
        if quads > prev_q:
            land_events.append({
                "day": day, "hour": hour, "total_quadrants": quads,
                "cash": money,
            })
            cash_at_land[quads] = money
            prev_q = quads
        town = obs.get("town") or {}
        for shop in town.get("unlocked_shops") or []:
            name = str(shop)
            if name not in shops_first:
                shops_first[name] = day
        action = item.get("action") if isinstance(item.get("action"), dict) else {}
        sold_this = 0
        for op in _market_ops(action):
            head = op[0]
            if head == "SELL" and len(op) >= 2:
                item_name = str(op[1])
                qty = int(op[2]) if len(op) > 2 else 1
                sell_by_product[item_name] += qty
                sold_this += 1
                daily_sell[day] += 1
            elif head == "BUY_SEED" and len(op) >= 2:
                buy_seed_by_crop[str(op[1])] += int(op[2]) if len(op) > 2 else 1
            elif head == "BUY_ANIMAL" and len(op) >= 2:
                buy_animal[str(op[1])] += int(op[2]) if len(op) > 2 else 1
            elif head == "HIRE":
                hire_n += 1
        if sold_this and first_sell_day is None:
            first_sell_day = day
        if hour == 0 or day not in day_rows:
            crops, animals, weeds = _counts(farm)
            hands = len(farm.get("hands") or [])
            day_rows[day] = {
                "day": day,
                "cash": money,
                "quads": quads,
                "hands": hands,
                "crops": dict(crops),
                "animals": dict(animals),
                "weeds": weeds,
                "crop_tiles": sum(crops.values()),
                "herd": sum(animals.values()),
            }
    # concentrated sell: first day with >= 8 SELL ops
    for day in sorted(daily_sell):
        if daily_sell[day] >= 8:
            first_concentrated_sell_day = day
            break
    ours = float(rewards[seat])
    opp = float(rewards[1 - seat])
    d6 = day_rows.get(6) or {}
    d12 = day_rows.get(12) or {}
    land2 = next((e for e in land_events if e["total_quadrants"] >= 2), None)
    land3 = next((e for e in land_events if e["total_quadrants"] >= 3), None)
    return {
        "episode_id": (replay.get("info") or {}).get("EpisodeId"),
        "win": ours > opp,
        "our_reward": ours,
        "opp_reward": opp,
        "land2_day": None if land2 is None else land2["day"],
        "land2_cash": None if land2 is None else land2.get("cash"),
        "land3_day": None if land3 is None else land3["day"],
        "land3_cash": None if land3 is None else land3.get("cash"),
        "first_sell_day": first_sell_day,
        "first_concentrated_sell_day": first_concentrated_sell_day,
        "hire_orders": hire_n,
        "sell_by_product": dict(sell_by_product),
        "buy_seed_by_crop": dict(buy_seed_by_crop),
        "buy_animal": dict(buy_animal),
        "shops_first_day": shops_first,
        "day6": {"cash" : d6.get("cash"), "hands": d6.get("hands"),
                 "crops": d6.get("crops"), "herd": d6.get("herd"),
                 "crop_tiles": d6.get("crop_tiles")},
        "day12": {"cash": d12.get("cash"), "hands": d12.get("hands"),
                  "crops": d12.get("crops"), "herd": d12.get("herd"),
                  "crop_tiles": d12.get("crop_tiles")},
    }


def _median(xs):
    xs = [x for x in xs if x is not None]
    return None if not xs else statistics.median(xs)


def summarize_team(rows):
    def col(key):
        return [r.get(key) for r in rows]

    def nested(day_key, field):
        return [(r.get(day_key) or {}).get(field) for r in rows]

    sell_prod = Counter()
    seed = Counter()
    for r in rows:
        sell_prod.update(r.get("sell_by_product") or {})
        seed.update(r.get("buy_seed_by_crop") or {})
    n = max(1, len(rows))
    return {
        "n": len(rows),
        "wins": sum(1 for r in rows if r.get("win")),
        "losses": sum(1 for r in rows if not r.get("win")),
        "median_land2_day": _median(col("land2_day")),
        "median_land2_cash": _median(col("land2_cash")),
        "median_land3_day": _median(col("land3_day")),
        "median_first_sell_day": _median(col("first_sell_day")),
        "median_concentrated_sell_day": _median(col("first_concentrated_sell_day")),
        "median_hire_orders": _median(col("hire_orders")),
        "median_day6_hands": _median(nested("day6", "hands")),
        "median_day6_herd": _median(nested("day6", "herd")),
        "median_day6_crop_tiles": _median(nested("day6", "crop_tiles")),
        "median_day6_cash": _median(nested("day6", "cash")),
        "median_day12_hands": _median(nested("day12", "hands")),
        "median_day12_herd": _median(nested("day12", "herd")),
        "median_day12_crop_tiles": _median(nested("day12", "crop_tiles")),
        "mean_sell_qty_by_product": {k: v / n for k, v in sorted(sell_prod.items())},
        "mean_buy_seed_by_crop": {k: v / n for k, v in sorted(seed.items())},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--replay-root", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    with open(args.manifest, encoding="utf-8") as fh:
        man = json.load(fh)
    teams = []
    for team in man.get("leaderboard") or []:
        rows = []
        for chosen in team.get("episodes") or []:
            path = os.path.join(args.replay_root, "episode-%s-replay.json" % chosen["episode_id"])
            if not os.path.isfile(path):
                continue
            rec = slice_episode(path, int(chosen["seat"]))
            rec["episode_id"] = chosen["episode_id"]
            rows.append(rec)
            print("sliced", team.get("team_name"), chosen["episode_id"], flush=True)
        teams.append({
            "rank": team.get("rank"),
            "team_name": team.get("team_name"),
            "leaderboard_score": team.get("leaderboard_score"),
            "summary": summarize_team(rows),
            "episodes": rows,
        })
    payload = {
        "kind": "observe_multi_slice",
        "warning": "descriptive slices only; not causal; not teacher labels",
        "captured_at": man.get("captured_at"),
        "teams": teams,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({
        "teams": [
            {"rank": t["rank"], "team": t["team_name"], **t["summary"]}
            for t in teams
        ]
    }, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
