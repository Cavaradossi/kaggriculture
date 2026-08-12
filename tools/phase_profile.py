#!/usr/bin/env python3
"""Phase-aware replay profiling and milestone-transition analysis.

This is descriptive evidence, not a causal oracle. It combines labour use,
crop/market flow, animals, land and cash in one report, then measures how each
metric correlates with terminal reward across the selected top-live seats.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.labour_audit import classify_turn
from tools.replay_io import load_episode

PHASES = (
    ("opening", 0, 5),
    ("expansion", 5, 12),
    ("production", 12, 27),
    ("liquidation", 27, 30),
)
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")


def phase_for_day(day):
    for name, start, end in PHASES:
        if start <= day < end:
            return name
    return None


def commands(action):
    if not isinstance(action, dict):
        return []
    result = []
    farmer = action.get("farmer")
    if isinstance(farmer, list) and farmer:
        result.append(farmer)
    for channel in ("hands", "market"):
        result.extend(command for command in (action.get(channel) or [])
                      if isinstance(command, list) and command)
    return result


def farm_from(observation, seat):
    farms = observation.get("farms") or []
    return farms[seat] if seat < len(farms) else {}


def tile_profile(farm):
    crops, animals = Counter(), Counter()
    weeds = 0
    for row in farm.get("tiles") or []:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "PLANT" and tile.get("crop"):
                crops[tile["crop"]] += 1
            elif tile.get("kind") in ("ANIMAL", "PASTURE"):
                animals[tile.get("animal", tile.get("type", "UNKNOWN"))] += 1
            elif tile.get("kind") == "WEED":
                weeds += 1
    return crops, animals, weeds


def _milestones(day, farm, crops, animals, verbs):
    events = []
    quadrants = len(farm.get("unlocked_quadrants") or ["NW"])
    hands = len(farm.get("hands") or [])
    planted, herd = sum(crops.values()), sum(animals.values())
    for threshold in range(2, quadrants + 1):
        events.append((f"LAND_{threshold}", day))
    for threshold in (4, 8, 10, 12):
        if hands >= threshold:
            events.append((f"CREW_{threshold}", day))
    for threshold in (5, 10):
        if herd >= threshold:
            events.append((f"HERD_{threshold}", day))
    for threshold in (20, 40, 60):
        if planted >= threshold:
            events.append((f"CROPS_{threshold}", day))
    if day >= 27 and verbs.get("SELL", 0):
        events.append(("LIQUIDATE", day))
    return events


def profile_sequence(sequence):
    replay, seat = sequence["replay"], sequence["seat"]
    phases = defaultdict(Counter)
    first_event = {}
    daily_last = {}
    for index, step in enumerate(replay.get("steps") or []):
        if not isinstance(step, list) or seat >= len(step):
            continue
        seat_step = step[seat] or {}
        observation = seat_step.get("observation") or {}
        day = int(observation.get("day", index // 24) or 0)
        phase = phase_for_day(day)
        if phase is None:
            continue
        farm = farm_from(observation, seat)
        capacity = 1 + len(farm.get("hands") or [])
        action = seat_step.get("action")
        labour = classify_turn(action, capacity)
        phases[phase].update({key: labour.get(key, 0)
                              for key in ("slots", "work", "move", "idle", "wasted")})
        phases[phase]["turns"] += 1
        if not isinstance(action, dict) or all(
                command[0] == "PASS" for command in commands(action)):
            phases[phase]["pass_turns"] += 1
        verbs = Counter()
        for command in commands(action):
            verb = command[0]
            verbs[verb] += 1
            phases[phase][f"verb:{verb}"] += 1
            if verb in ("SELL", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"):
                item = command[1] if len(command) > 1 else "UNKNOWN"
                try:
                    quantity = int(command[2]) if len(command) > 2 else 1
                except (TypeError, ValueError):
                    quantity = 1
                phases[phase][f"{verb.lower()}:{item}"] += quantity
        crops, animals, weeds = tile_profile(farm)
        daily_last[day] = (farm, crops, animals, weeds)
        for event, event_day in _milestones(day, farm, crops, animals, verbs):
            first_event.setdefault(event, event_day)

    for day, (farm, crops, animals, weeds) in daily_last.items():
        phase = phase_for_day(day)
        phases[phase]["day_snapshots"] += 1
        phases[phase]["cash_sum"] += float(farm.get("money", 0) or 0)
        phases[phase]["quadrants_sum"] += len(farm.get("unlocked_quadrants") or ["NW"])
        phases[phase]["hands_sum"] += len(farm.get("hands") or [])
        phases[phase]["crops_sum"] += sum(crops.values())
        phases[phase]["animals_sum"] += sum(animals.values())
        phases[phase]["weeds_sum"] += weeds

    ordered_events = sorted(first_event.items(), key=lambda item: (item[1], item[0]))
    return {"reward": sequence["reward"], "team": sequence["team"],
            "episode_id": sequence["episode_id"], "seat": seat,
            "phases": {name: dict(phases[name]) for name, _, _ in PHASES},
            "milestones": [{"event": event, "day": day}
                           for event, day in ordered_events]}


def load_top_sequences(manifest_path, replay_root):
    with open(manifest_path, encoding="utf-8") as source:
        manifest = json.load(source)
    records = {row["episode_id"]: row for row in manifest["episodes"]}
    result = []
    for team in manifest["leaderboard"]:
        for chosen in team["episodes"]:
            record = records[chosen["episode_id"]]
            replay = load_episode(os.path.join(replay_root, record["raw_path"]))
            seat = chosen["seat"]
            rewards = replay.get("rewards") or [None, None]
            result.append({"team": team["team_name"],
                           "episode_id": chosen["episode_id"], "seat": seat,
                           "reward": rewards[seat], "replay": replay})
    return manifest, result


def pearson(xs, ys):
    if len(xs) < 3 or len(xs) != len(ys):
        return None
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    numerator = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    if dx <= 0 or dy <= 0:
        return None
    return numerator / math.sqrt(dx * dy)


def phase_metrics(raw):
    slots = raw.get("slots", 0)
    turns = raw.get("turns", 0)
    days = raw.get("day_snapshots", 0)
    result = {
        "slot_utilization": (slots - raw.get("idle", 0)) / slots if slots else 0.0,
        "work_share": raw.get("work", 0) / slots if slots else 0.0,
        "move_share": raw.get("move", 0) / slots if slots else 0.0,
        "idle_share": raw.get("idle", 0) / slots if slots else 0.0,
        "pass_turn_rate": raw.get("pass_turns", 0) / turns if turns else 0.0,
        "cash_mean": raw.get("cash_sum", 0) / days if days else 0.0,
        "quadrants_mean": raw.get("quadrants_sum", 0) / days if days else 0.0,
        "hands_mean": raw.get("hands_sum", 0) / days if days else 0.0,
        "crops_mean": raw.get("crops_sum", 0) / days if days else 0.0,
        "animals_mean": raw.get("animals_sum", 0) / days if days else 0.0,
        "weeds_mean": raw.get("weeds_sum", 0) / days if days else 0.0,
    }
    for key, value in raw.items():
        if key.startswith(("verb:", "sell:", "buy_seed:", "buy_product:",
                           "buy_animal:")):
            result[key] = value
    return result


def build_report(manifest_path, replay_root):
    manifest, sequences = load_top_sequences(manifest_path, replay_root)
    profiles = [profile_sequence(sequence) for sequence in sequences]
    aggregate, correlations = {}, {}
    rewards = [float(row["reward"]) for row in profiles]
    for phase, _, _ in PHASES:
        rows = [phase_metrics(profile["phases"][phase]) for profile in profiles]
        keys = sorted(set().union(*(row.keys() for row in rows)))
        aggregate[phase] = {key: statistics.fmean(row.get(key, 0) for row in rows)
                            for key in keys}
        correlations[phase] = {key: pearson(
            [float(row.get(key, 0)) for row in rows], rewards) for key in keys}

    edges = Counter()
    state_visits = Counter()
    event_days = defaultdict(list)
    for profile in profiles:
        events = profile["milestones"]
        for event in events:
            event_days[event["event"]].append(event["day"])
        by_day = defaultdict(list)
        for event in events:
            by_day[event["day"]].append(event["event"])
        states = ["+".join(sorted(by_day[day])) for day in sorted(by_day)]
        state_visits.update(states)
        path = ["START"] + states + ["END"]
        edges.update(zip(path, path[1:]))
    graph = {
        "events": [{"event": event, "count": len(days),
                    "median_day": statistics.median(days)}
                   for event, days in sorted(event_days.items())],
        "states": [{"state": state, "count": count}
                   for state, count in state_visits.most_common()],
        "edges": [{"source": source, "target": target, "count": count}
                  for (source, target), count in edges.most_common()],
    }
    return {"captured_at": manifest.get("captured_at"),
            "scope": "selected top-live seats", "sequences": len(profiles),
            "phase_definition": [{"name": name, "start_day": start,
                                  "end_day_exclusive": end}
                                 for name, start, end in PHASES],
            "warning": "descriptive correlations; not causal estimates",
            "aggregate": aggregate, "reward_correlations": correlations,
            "milestone_graph": graph, "profiles": profiles}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="replay_catalog/references/top-live.json")
    parser.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    parser.add_argument("--output")
    args = parser.parse_args()
    report = build_report(args.manifest, args.replay_root)
    rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
    print(rendered)
    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as destination:
            destination.write(rendered + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
