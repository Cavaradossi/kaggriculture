#!/usr/bin/env python3
"""Build day0-15 top-tier replay forecast labels.

The output is descriptive training/evaluation data, not a strategy decision.
It derives compact labels from tracked replay catalogs and raw replay files:
future 6/12/24-turn sell volumes, cash deltas, land changes, current market
state, and visible mature-crop reachability.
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

from src.agent.constants import CROPS, PRODUCTS  # noqa: E402
from tools.phase_profile import commands  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402

DEFAULT_PRODUCTS = ("MELON", "STRAWBERRY", "WOOL", "MILK", "WHEAT", "FERTILIZER")
WINDOWS = (6, 12, 24)
SHED_ACCESS = ((4, 3), (3, 4), (5, 4), (4, 5))


def _safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _farm(observation, seat):
    farms = observation.get("farms") or []
    if seat < len(farms) and isinstance(farms[seat], dict):
        return farms[seat]
    return {}


def _market(observation):
    market = observation.get("market")
    return market if isinstance(market, dict) else {}


def _sell_volumes(action, products):
    out = Counter()
    if not isinstance(action, dict):
        return out
    for command in action.get("market") or []:
        if not isinstance(command, list):
            continue
        if len(command) >= 2 and command[0] == "SELL" and command[1] in products:
            out[command[1]] += _safe_int(command[2] if len(command) > 2 else 1, 1)
    return out


def _land_count(farm):
    return len(farm.get("unlocked_quadrants") or ["NW"])


def _animal_counts(farm):
    out = Counter()
    for row in farm.get("tiles") or []:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") in ("COOP", "PASTURE"):
                animal = tile.get("animal")
                if animal:
                    out[animal] += 1
    return out


def _crop_counts(farm):
    out = Counter()
    for row in farm.get("tiles") or []:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                crop = tile.get("crop")
                if crop:
                    out[crop] += 1
    return out


def _distance_to_shed(x, y):
    return min(abs(x - sx) + abs(y - sy) for sx, sy in SHED_ACCESS)


def _mature_reachable(farm, windows):
    by_window = {window: Counter() for window in windows}
    tiles = farm.get("tiles") or []
    for y, row in enumerate(tiles):
        if not isinstance(row, list):
            continue
        for x, tile in enumerate(row):
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            crop = tile.get("crop")
            if crop not in CROPS:
                continue
            units = _safe_int(tile.get("yield_units"), 0)
            if units <= 0:
                continue
            # Approximate HARVEST -> move to shed access -> DROP. A same-tile
            # harvest consumes one turn; reaching an access tile and dropping
            # consumes the Manhattan distance plus one more turn.
            turns_needed = 1 + _distance_to_shed(x, y) + 1
            for window in windows:
                if turns_needed <= window:
                    by_window[window][crop] += units
    return {
        str(window): {crop: by_window[window].get(crop, 0) for crop in CROPS}
        for window in windows
    }


def _load_manifest(path):
    with open(path, encoding="utf-8") as source:
        manifest = json.load(source)
    records = {int(row["episode_id"]): row for row in manifest.get("episodes", [])}
    chosen = []
    for team in manifest.get("leaderboard", []):
        for episode in team.get("episodes", []):
            episode_id = int(episode["episode_id"])
            if episode_id in records:
                chosen.append({
                    "team": team.get("team_name"),
                    "episode_id": episode_id,
                    "seat": int(episode["seat"]),
                    "record": records[episode_id],
                })
    return manifest, chosen


def _future_sells(sell_series, start, window, products):
    out = Counter()
    end = min(len(sell_series), start + window + 1)
    for index in range(start + 1, end):
        out.update(sell_series[index])
    return {product: out.get(product, 0) for product in products}


def _cash_delta(money_series, start, window):
    if not money_series:
        return 0.0
    end = min(len(money_series) - 1, start + window)
    return money_series[end] - money_series[start]


def _land_delta(land_series, start, window):
    if not land_series:
        return 0
    end = min(len(land_series) - 1, start + window)
    return land_series[end] - land_series[start]


def _sequence_labels(replay, meta, products, max_day):
    seat = meta["seat"]
    opponent = 1 - seat
    steps = replay.get("steps") or []
    self_sells, opp_sells = [], []
    self_money, opp_money = [], []
    self_land, opp_land = [], []
    observations = []
    for row in steps:
        self_step = row[seat] if isinstance(row, list) and seat < len(row) else {}
        opp_step = row[opponent] if isinstance(row, list) and opponent < len(row) else {}
        obs = (self_step or {}).get("observation") or {}
        observations.append(obs)
        self_sells.append(_sell_volumes((self_step or {}).get("action"), products))
        opp_sells.append(_sell_volumes((opp_step or {}).get("action"), products))
        self_farm = _farm(obs, seat)
        opp_farm = _farm(obs, opponent)
        self_money.append(_safe_float(self_farm.get("money"), 0.0))
        opp_money.append(_safe_float(opp_farm.get("money"), 0.0))
        self_land.append(_land_count(self_farm))
        opp_land.append(_land_count(opp_farm))

    labels = []
    for index, obs in enumerate(observations):
        day = _safe_int(obs.get("day"), index // 24)
        if day > max_day:
            continue
        hour = _safe_int(obs.get("hour"), index % 24)
        self_farm = _farm(obs, seat)
        opp_farm = _farm(obs, opponent)
        market = _market(obs)
        prices = market.get("prices") if isinstance(market.get("prices"), dict) else {}
        inventory = market.get("inventory") if isinstance(market.get("inventory"), dict) else {}
        row = {
            "step": index,
            "day": day,
            "hour": hour,
            "money": {
                "self": self_money[index],
                "opponent": opp_money[index],
                "lead": self_money[index] - opp_money[index],
            },
            "land": {
                "self_quadrants": self_land[index],
                "opponent_quadrants": opp_land[index],
            },
            "market": {
                product: {
                    "price": _safe_float(prices.get(product), 0.0),
                    "inventory": _safe_float(inventory.get(product), 0.0),
                }
                for product in products
            },
            "current_counts": {
                "self_crops": dict(_crop_counts(self_farm)),
                "opponent_crops": dict(_crop_counts(opp_farm)),
                "self_animals": dict(_animal_counts(self_farm)),
                "opponent_animals": dict(_animal_counts(opp_farm)),
            },
            "mature_reachable_units": {
                "self": _mature_reachable(self_farm, WINDOWS),
                "opponent": _mature_reachable(opp_farm, WINDOWS),
            },
            "labels": {},
        }
        for window in WINDOWS:
            row["labels"][str(window)] = {
                "self_sell_volume": _future_sells(self_sells, index, window, products),
                "opponent_sell_volume": _future_sells(opp_sells, index, window, products),
                "cash_delta": {
                    "self": _cash_delta(self_money, index, window),
                    "opponent": _cash_delta(opp_money, index, window),
                },
                "land_delta": {
                    "self": _land_delta(self_land, index, window),
                    "opponent": _land_delta(opp_land, index, window),
                },
            }
        labels.append(row)
    return labels


def _summarize_labels(sequences, products):
    by_window = {str(window): {product: [] for product in products} for window in WINDOWS}
    land_events = []
    cash_jumps = []
    for sequence in sequences:
        for row in sequence["labels"]:
            for window in WINDOWS:
                key = str(window)
                labels = row["labels"][key]
                for product in products:
                    by_window[key][product].append(labels["opponent_sell_volume"][product])
                cash_jumps.append(labels["cash_delta"]["opponent"])
                if labels["land_delta"]["opponent"] > 0:
                    land_events.append({
                        "team": sequence["team"],
                        "episode_id": sequence["episode_id"],
                        "seat": sequence["seat"],
                        "day": row["day"],
                        "hour": row["hour"],
                        "window": window,
                        "land_delta": labels["land_delta"]["opponent"],
                    })
    sell_summary = {}
    for window, product_values in by_window.items():
        sell_summary[window] = {}
        for product, values in product_values.items():
            sell_summary[window][product] = {
                "mean": statistics.fmean(values) if values else 0.0,
                "p90": sorted(values)[int(0.9 * (len(values) - 1))] if values else 0,
                "max": max(values) if values else 0,
            }
    return {
        "opponent_future_sell_volume": sell_summary,
        "opponent_cash_delta": {
            "mean": statistics.fmean(cash_jumps) if cash_jumps else 0.0,
            "min": min(cash_jumps) if cash_jumps else 0.0,
            "max": max(cash_jumps) if cash_jumps else 0.0,
        },
        "opponent_land_events_in_windows": land_events[:200],
    }


def build_report(manifest_path, replay_root, products=DEFAULT_PRODUCTS, max_day=15):
    manifest, chosen = _load_manifest(manifest_path)
    sequences = []
    for meta in chosen:
        path = os.path.join(replay_root, meta["record"]["raw_path"])
        replay = load_episode(path)
        labels = _sequence_labels(replay, meta, products, max_day)
        sequences.append({
            "team": meta["team"],
            "episode_id": meta["episode_id"],
            "seat": meta["seat"],
            "reward": (replay.get("rewards") or [None, None])[meta["seat"]],
            "raw_path": meta["record"]["raw_path"],
            "raw_sha256": meta["record"].get("sha256"),
            "labels": labels,
        })
    return {
        "schema_version": 1,
        "captured_at": manifest.get("captured_at"),
        "source_manifest": os.path.relpath(os.path.abspath(manifest_path), ROOT),
        "scope": "top-tier replay diagnostic labels; descriptive only",
        "max_day_inclusive": max_day,
        "forecast_windows_turns": list(WINDOWS),
        "products": list(products),
        "sequences": sequences,
        "summary": _summarize_labels(sequences, products),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="replay_catalog/references/top-live.json")
    parser.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-day", type=int, default=15)
    parser.add_argument("--products", default=",".join(DEFAULT_PRODUCTS))
    args = parser.parse_args()
    products = tuple(p for p in args.products.split(",") if p in PRODUCTS)
    report = build_report(args.manifest, args.replay_root, products, args.max_day)
    rendered = json.dumps(
        report, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as destination:
        destination.write(rendered + "\n")
    print(
        "diagnostics sequences={seq} labels={labels} output={out}".format(
            seq=len(report["sequences"]),
            labels=sum(len(row["labels"]) for row in report["sequences"]),
            out=args.output,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
