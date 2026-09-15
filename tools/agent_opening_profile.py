#!/usr/bin/env python3
"""Profile early actions of isolated file agents against PASS.

The output is descriptive: it compares opening behavior, land timing, and early
asset footprints. It is not a win-rate gate and does not authorize upload.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402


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


def parse_named_path(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected NAME=PATH")
    name, path = value.split("=", 1)
    name = name.strip()
    path = path.strip()
    if not name or not path:
        raise argparse.ArgumentTypeError("expected NAME=PATH")
    return name, path


def resolve_path(path: str) -> Path:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    return candidate


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def iter_commands(action):
    if not isinstance(action, dict):
        return
    farmer = action.get("farmer")
    if isinstance(farmer, list) and farmer:
        yield "farmer", farmer
    for source in ("hands", "market"):
        commands = action.get(source)
        if isinstance(commands, list):
            for command in commands:
                if isinstance(command, list) and command:
                    yield source, command


def crop_and_animal_counts(farm):
    crops = Counter()
    animals = Counter()
    structures = Counter()
    weeds = 0
    for row in farm.get("tiles") or []:
        if not isinstance(row, list):
            continue
        for tile in row:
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
            for key, value in inventory.items():
                if isinstance(value, (int, float)):
                    backpack[str(key)] += int(value)
    return (
        {product: int(shed.get(product, 0) or 0) for product in PRODUCTS},
        {product: int(backpack.get(product, 0) or 0) for product in PRODUCTS},
    )


def profile_episode(env, agent_name, seed):
    early_actions = []
    first_market_orders = []
    first_purchase_step = {}
    first_sell_step = {}
    market_totals = defaultdict(Counter)
    operation_counts = Counter()
    land_unlocks = []
    day_samples = []
    peak_crops = Counter()
    peak_animals = Counter()
    peak_structures = Counter()
    previous_quadrants = None

    for index, step_row in enumerate(env.steps):
        item = step_row[0]
        observation = item.observation
        action = item.action
        farm = observation["farms"][0]
        day = observation.get("day")
        hour = observation.get("hour")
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
        if day <= 11 and hour in {0, 12, 23}:
            day_samples.append({
                "step": index,
                "day": day,
                "hour": hour,
                "money": farm.get("money"),
                "quadrants": quadrants,
                "hands": len(farm.get("hands") or []),
                "crops": dict(sorted(crops.items())),
                "animals": dict(sorted(animals.items())),
                "structures": dict(sorted(structures.items())),
                "weeds": weeds,
                "shed": {key: value for key, value in shed.items() if value},
                "backpack": {key: value for key, value in backpack.items() if value},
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
            if index < 48:
                first_market_orders.append({"step": index, "day": day, "hour": hour, "command": command})
            if verb.startswith("BUY") and key not in first_purchase_step:
                first_purchase_step[key] = {"step": index, "day": day, "hour": hour, "command": command}
            if verb == "SELL" and key not in first_sell_step:
                first_sell_step[key] = {"step": index, "day": day, "hour": hour, "command": command}

    return {
        "agent": agent_name,
        "seed": seed,
        "status": str(env.state[0].status),
        "reward": float(env.state[0].reward or 0.0),
        "opponent_reward": float(env.state[1].reward or 0.0),
        "land_unlocks": land_unlocks,
        "first_market_orders": first_market_orders,
        "first_purchase_step": first_purchase_step,
        "first_sell_step": first_sell_step,
        "market_totals": {verb: dict(sorted(counter.items())) for verb, counter in sorted(market_totals.items())},
        "operation_counts": dict(sorted(operation_counts.items())),
        "peak_crops": dict(sorted(peak_crops.items())),
        "peak_animals": dict(sorted(peak_animals.items())),
        "peak_structures": dict(sorted(peak_structures.items())),
        "day_samples": day_samples,
        "early_actions": early_actions,
    }


def summarize(rows):
    by_agent = {}
    for row in rows:
        name = row["agent"]
        group = by_agent.setdefault(name, {
            "games": 0,
            "done": 0,
            "rewards": [],
            "land_unlock_count_histogram": Counter(),
            "opening_market_prefixes": Counter(),
            "peak_crops": Counter(),
            "peak_animals": Counter(),
        })
        group["games"] += 1
        group["done"] += int(row["status"] == "DONE")
        group["rewards"].append(row["reward"])
        group["land_unlock_count_histogram"][str(len(row["land_unlocks"]))] += 1
        prefix = json.dumps(row["first_market_orders"][:10], sort_keys=True)
        group["opening_market_prefixes"][prefix] += 1
        group["peak_crops"] |= Counter(row["peak_crops"])
        group["peak_animals"] |= Counter(row["peak_animals"])
    out = {}
    for name, group in by_agent.items():
        rewards = group.pop("rewards")
        out[name] = {
            "games": group["games"],
            "done": group["done"],
            "reward_min": min(rewards) if rewards else None,
            "reward_mean": sum(rewards) / len(rewards) if rewards else None,
            "reward_max": max(rewards) if rewards else None,
            "land_unlock_count_histogram": dict(sorted(group["land_unlock_count_histogram"].items())),
            "opening_market_prefixes": [
                {"count": count, "prefix": json.loads(prefix)}
                for prefix, count in group["opening_market_prefixes"].most_common()
            ],
            "max_peak_crops": dict(sorted(group["peak_crops"].items())),
            "max_peak_animals": dict(sorted(group["peak_animals"].items())),
        }
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", action="append", type=parse_named_path, required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    seeds = [int(item) for item in args.seeds.split(",") if item]
    agents = [(name, resolve_path(path)) for name, path in args.agent]
    for name, path in agents:
        if not path.is_file():
            raise FileNotFoundError(f"agent {name}: {path}")

    rows = []
    agent_info = []
    for name, path in agents:
        digest = sha256_file(path)
        agent_info.append({
            "name": name,
            "path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "sha256": digest,
        })
        with IsolatedFileAgent(path, startup_timeout=90.0, action_timeout=120.0) as agent:
            for seed in seeds:
                agent.reset()
                env = make("kaggriculture", configuration={"seed": seed})
                env.run([agent, "pass"])
                rows.append(profile_episode(env, name, seed))

    payload = {
        "schema_version": 1,
        "kind": "agent_opening_profile",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": (
            "python tools/agent_opening_profile.py "
            + " ".join(f"--agent {name}={path}" for name, path in args.agent)
            + f" --seeds {args.seeds}"
        ),
        "opponent": "pass",
        "seeds": seeds,
        "agents": agent_info,
        "summary": summarize(rows),
        "rows": rows,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "summary": payload["summary"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
