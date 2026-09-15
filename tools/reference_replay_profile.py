#!/usr/bin/env python3
"""Build compact descriptive profiles from reference replay seats.

This reads recorded episodes and summarizes what a target team actually did:
opening market orders, land timing, crop and animal footprint, hires, purchases,
sales, cash path, and action mix. It is descriptive replay evidence only.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


PRODUCTS = (
    "WHEAT",
    "CARROT",
    "TOMATO",
    "STRAWBERRY",
    "MELON",
    "EGG",
    "MILK",
    "WOOL",
    "FERTILIZER",
)


def read_json(path: Path):
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        text = gzip.decompress(raw).decode("utf-8")
    else:
        text = raw.decode("utf-8")
    return json.loads(text), hashlib.sha256(raw).hexdigest()


def replay_path(root: Path, raw_path: str) -> Path:
    plain = root / raw_path
    if plain.exists():
        return plain
    gz = root / f"{raw_path}.gz"
    if gz.exists():
        return gz
    raise FileNotFoundError(f"missing replay {plain} or {gz}")


def iter_commands(action):
    if not isinstance(action, dict):
        return
    for name in ("farmer",):
        command = action.get(name)
        if isinstance(command, list) and command:
            yield name, command
    for name in ("hands", "market"):
        commands = action.get(name)
        if isinstance(commands, list):
            for command in commands:
                if isinstance(command, list) and command:
                    yield name, command


def crop_and_animal_counts(farm):
    crops = Counter()
    animals = Counter()
    structures = Counter()
    weeds = 0
    for tile_row in farm.get("tiles") or []:
        if not isinstance(tile_row, list):
            continue
        for tile in tile_row:
            if not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "PLANT":
                crops[str(tile.get("crop"))] += 1
            elif kind == "WEED":
                weeds += 1
            elif kind in {"COOP", "PASTURE"}:
                structures[kind] += 1
                animal = tile.get("animal")
                if animal:
                    animals[str(animal)] += 1
    return crops, animals, structures, weeds


def private_totals(observation):
    private = observation.get("private") or {}
    shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
    inventories = private.get("inventories") if isinstance(private.get("inventories"), list) else []
    backpack = Counter()
    for inventory in inventories:
        if isinstance(inventory, dict):
            backpack.update({str(k): int(v) for k, v in inventory.items() if isinstance(v, (int, float))})
    return (
        {product: int(shed.get(product, 0) or 0) for product in PRODUCTS},
        {product: int(backpack.get(product, 0) or 0) for product in PRODUCTS},
    )


def profile_seat(replay, raw_path, raw_sha256, seat, target_team):
    teams = replay.get("info", {}).get("TeamNames") or []
    rows = replay.get("steps") or []
    market_totals = defaultdict(Counter)
    operation_counts = Counter()
    first_market_orders = []
    early_actions = []
    land_unlocks = []
    daily = []
    peak_crops = Counter()
    peak_animals = Counter()
    peak_structures = Counter()
    previous_quadrants = None
    cash_series = []
    first_purchase_step = {}
    first_sell_step = {}

    for index, step_row in enumerate(rows):
        if not isinstance(step_row, list) or len(step_row) <= seat:
            continue
        item = step_row[seat] or {}
        observation = item.get("observation") or {}
        action = item.get("action") or {}
        farms = observation.get("farms") or []
        if len(farms) <= seat or not isinstance(farms[seat], dict):
            continue
        farm = farms[seat]
        day = observation.get("day")
        hour = observation.get("hour")
        money = farm.get("money")
        if isinstance(money, (int, float)):
            cash_series.append(float(money))
        quadrants = len(farm.get("unlocked_quadrants") or [])
        if previous_quadrants is None:
            previous_quadrants = quadrants
        elif quadrants > previous_quadrants:
            land_unlocks.append({
                "step": index,
                "day": day,
                "hour": hour,
                "quadrants": quadrants,
            })
            previous_quadrants = quadrants

        crops, animals, structures, weeds = crop_and_animal_counts(farm)
        peak_crops |= crops
        peak_animals |= animals
        peak_structures |= structures
        shed, backpack = private_totals(observation)

        if hour in {0, 12, 23}:
            daily.append({
                "step": index,
                "day": day,
                "hour": hour,
                "money": money,
                "quadrants": quadrants,
                "hands": len(farm.get("hands") or []),
                "crops": dict(sorted(crops.items())),
                "animals": dict(sorted(animals.items())),
                "structures": dict(sorted(structures.items())),
                "weeds": weeds,
                "shed": {k: v for k, v in shed.items() if v},
                "backpack": {k: v for k, v in backpack.items() if v},
            })

        for source, command in iter_commands(action):
            verb = str(command[0])
            operation_counts[verb] += 1
            if index < 48:
                early_actions.append({"step": index, "source": source, "command": command})
            if source != "market":
                continue
            quantity = 1
            if len(command) >= 3 and isinstance(command[2], (int, float)):
                quantity = int(command[2])
            key = str(command[1]) if len(command) >= 2 else "_"
            market_totals[verb][key] += quantity
            if len(first_market_orders) < 30:
                first_market_orders.append({"step": index, "day": day, "hour": hour, "command": command})
            if verb.startswith("BUY") and key not in first_purchase_step:
                first_purchase_step[key] = {"step": index, "day": day, "hour": hour, "command": command}
            if verb == "SELL" and key not in first_sell_step:
                first_sell_step[key] = {"step": index, "day": day, "hour": hour, "command": command}

    rewards = replay.get("rewards") or []
    opponent_seat = 1 - seat
    margin = None
    if len(rewards) > opponent_seat and len(rewards) > seat:
        margin = float(rewards[seat] or 0.0) - float(rewards[opponent_seat] or 0.0)
    return {
        "episode_id": int(replay.get("info", {}).get("EpisodeId")),
        "seed": replay.get("info", {}).get("seed"),
        "raw_path": raw_path,
        "raw_sha256": raw_sha256,
        "module_version": replay.get("module_version"),
        "seat": seat,
        "team": target_team,
        "opponent": teams[opponent_seat] if len(teams) > opponent_seat else None,
        "reward": rewards[seat] if len(rewards) > seat else None,
        "opponent_reward": rewards[opponent_seat] if len(rewards) > opponent_seat else None,
        "margin": margin,
        "land_unlocks": land_unlocks,
        "first_market_orders": first_market_orders,
        "first_purchase_step": first_purchase_step,
        "first_sell_step": first_sell_step,
        "market_totals": {verb: dict(sorted(counter.items())) for verb, counter in sorted(market_totals.items())},
        "operation_counts": dict(sorted(operation_counts.items())),
        "peak_crops": dict(sorted(peak_crops.items())),
        "peak_animals": dict(sorted(peak_animals.items())),
        "peak_structures": dict(sorted(peak_structures.items())),
        "cash_summary": {
            "min": min(cash_series) if cash_series else None,
            "max": max(cash_series) if cash_series else None,
            "final": cash_series[-1] if cash_series else None,
        },
        "daily_samples": daily,
        "early_actions": early_actions,
    }


def build_profile(catalog_path, raw_root, team_name):
    catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    raw_root = Path(raw_root)
    rows = []
    for episode in catalog.get("episodes") or []:
        path = replay_path(raw_root, episode["raw_path"])
        replay, raw_sha256 = read_json(path)
        for seat in episode.get("seats") or []:
            if seat.get("team") == team_name:
                rows.append(profile_seat(replay, episode["raw_path"], raw_sha256, int(seat["seat"]), team_name))
    return catalog, rows


def summarize(rows):
    margins = [row["margin"] for row in rows if row.get("margin") is not None]
    wins = sum(1 for margin in margins if margin > 0)
    losses = sum(1 for margin in margins if margin < 0)
    draws = len(margins) - wins - losses
    all_market = defaultdict(Counter)
    peak_crops = Counter()
    peak_animals = Counter()
    operation_counts = Counter()
    land_hist = Counter()
    for row in rows:
        land_hist[len(row.get("land_unlocks") or [])] += 1
        operation_counts.update(row.get("operation_counts") or {})
        peak_crops |= Counter(row.get("peak_crops") or {})
        peak_animals |= Counter(row.get("peak_animals") or {})
        for verb, values in (row.get("market_totals") or {}).items():
            all_market[verb].update(values)
    return {
        "rows": len(rows),
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "margin_min": min(margins) if margins else None,
        "margin_max": max(margins) if margins else None,
        "margin_mean": sum(margins) / len(margins) if margins else None,
        "land_unlock_count_histogram": dict(sorted(land_hist.items())),
        "aggregate_market_totals": {verb: dict(sorted(counter.items())) for verb, counter in sorted(all_market.items())},
        "aggregate_operation_counts": dict(sorted(operation_counts.items())),
        "max_peak_crops": dict(sorted(peak_crops.items())),
        "max_peak_animals": dict(sorted(peak_animals.items())),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--raw-root", required=True)
    parser.add_argument("--team-name", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    catalog, rows = build_profile(args.catalog, args.raw_root, args.team_name)
    payload = {
        "schema_version": 1,
        "kind": "reference_replay_profile",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": (
            "python tools/reference_replay_profile.py "
            f"--catalog {args.catalog} --raw-root {args.raw_root} "
            f"--team-name {args.team_name}"
        ),
        "input_catalog": {
            "path": args.catalog,
            "kind": catalog.get("kind"),
            "captured_at": catalog.get("captured_at"),
            "source": catalog.get("source"),
        },
        "team_name": args.team_name,
        "summary": summarize(rows),
        "rows": rows,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "summary": payload["summary"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
