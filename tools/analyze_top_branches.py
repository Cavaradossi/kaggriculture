#!/usr/bin/env python3
"""Measure action trunks and branch complexity in a dynamic top replay set."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import sys
from collections import Counter, defaultdict


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode


SEGMENTS = ((0, 49), (49, 96), (96, 161), (161, 213),
            (213, 240), (240, 480), (480, 720))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def macro_action(action):
    """Keep operation and item semantics while masking coordinate choices."""
    if not isinstance(action, dict):
        return action
    result = {}
    for channel in ("farmer", "hands", "market"):
        value = action.get(channel)
        commands = value if channel != "farmer" else [value]
        normalized = []
        for command in commands or []:
            if not isinstance(command, list) or not command:
                continue
            op = command[0]
            # Movement direction is geometry-specific; retain MOVE as intent.
            if op in {"NORTH", "SOUTH", "EAST", "WEST"}:
                normalized.append(["MOVE"])
            else:
                # Arguments naming products/animals matter; numeric coordinates do not.
                normalized.append([op] + [arg for arg in command[1:]
                                           if not isinstance(arg, (int, float))])
        result[channel] = normalized
    return result


def state_signature(observation, seat):
    farms = observation.get("farms") or []
    farm = farms[seat] if len(farms) > seat else {}
    private = observation.get("private") or {}
    tiles = farm.get("tiles") or []
    tile_kinds = Counter()
    crops = Counter()
    for row in tiles:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            tile_kinds[tile.get("kind")] += 1
            if tile.get("crop"):
                crops[tile["crop"]] += 1
    inventories = private.get("inventories") or []
    return canonical({
        "day": observation.get("day"), "hour": observation.get("hour"),
        "money_bucket": int((farm.get("money") or 0) // 250),
        "quadrants": farm.get("unlocked_quadrants") or [],
        "hands": len(farm.get("hands") or []),
        "tile_kinds": sorted(tile_kinds.items()), "crops": sorted(crops.items()),
        "shed": private.get("shed") or {}, "inventories": inventories,
    })


def load_sequences(manifest_path, replay_root):
    with open(manifest_path, encoding="utf-8") as source:
        manifest = json.load(source)
    records = {row["episode_id"]: row for row in manifest["episodes"]}
    sequences = []
    for team in manifest["leaderboard"]:
        for chosen in team["episodes"]:
            record = records[chosen["episode_id"]]
            replay = load_episode(os.path.join(replay_root, record["raw_path"]))
            seat = chosen["seat"]
            exact, macro, states = [], [], []
            for step in replay["steps"]:
                if not isinstance(step, list) or len(step) <= seat:
                    continue
                seat_step = step[seat] or {}
                action = seat_step.get("action")
                observation = seat_step.get("observation") or {}
                exact.append(canonical(action))
                macro.append(canonical(macro_action(action)))
                states.append(state_signature(observation, seat))
            sequences.append({
                "rank": team["rank"], "team": team["team_name"],
                "submission_id": team["submission_id"],
                "episode_id": chosen["episode_id"], "seat": seat,
                "exact": exact, "macro": macro, "states": states,
            })
    return manifest, sequences


def common_prefix(sequences, key):
    if not sequences:
        return 0
    for index, values in enumerate(zip(*(row[key] for row in sequences))):
        if len(set(values)) != 1:
            return index
    return min(len(row[key]) for row in sequences)


def pairwise_segment(sequences, key, start, end):
    rates = []
    for left, right in itertools.combinations(sequences, 2):
        stop = min(end, len(left[key]), len(right[key]))
        if stop <= start:
            continue
        rates.append(sum(left[key][i] == right[key][i]
                         for i in range(start, stop)) / (stop - start))
    if not rates:
        return None
    ordered = sorted(rates)
    return {"min": ordered[0], "median": ordered[len(ordered) // 2],
            "max": ordered[-1], "pairs": len(rates)}


def branch_stats(sequences, action_key):
    branches = defaultdict(set)
    visits = Counter()
    for sequence in sequences:
        for state, action in zip(sequence["states"], sequence[action_key]):
            branches[state].add(action)
            visits[state] += 1
    repeated = {state: actions for state, actions in branches.items()
                if visits[state] > 1}
    histogram = Counter(len(actions) for actions in repeated.values())
    return {"repeated_states": len(repeated),
            "branch_count_histogram": dict(sorted(histogram.items())),
            "max_branches": max(histogram, default=0)}


def prefix_clusters(sequences, key, length):
    clusters = defaultdict(list)
    for sequence in sequences:
        prefix = sequence[key][:length]
        digest = hashlib.sha256("\n".join(prefix).encode()).hexdigest()[:16]
        clusters[digest].append({name: sequence[name] for name in
                                 ("rank", "team", "episode_id", "seat")})
    ordered = sorted(clusters.items(), key=lambda item: (-len(item[1]), item[0]))
    return [{"sha256_prefix": digest, "size": len(members), "members": members}
            for digest, members in ordered]


def analyze(manifest_path, replay_root):
    manifest, sequences = load_sequences(manifest_path, replay_root)
    report = {
        "captured_at": manifest.get("captured_at"),
        "teams": len({row["team"] for row in sequences}),
        "sequences": len(sequences),
        "common_prefix": {key: common_prefix(sequences, key)
                          for key in ("exact", "macro")},
        "segments": {},
        "state_branches": {key: branch_stats(sequences, key)
                           for key in ("exact", "macro")},
        "prefix_clusters": {
            str(length): {key: prefix_clusters(sequences, key, length)
                          for key in ("exact", "macro")}
            for length in (49, 96, 161, 213)
        },
    }
    for start, end in SEGMENTS:
        report["segments"][f"{start}-{end - 1}"] = {
            key: pairwise_segment(sequences, key, start, end)
            for key in ("exact", "macro")
        }
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="replay_catalog/references/top-live.json")
    parser.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    parser.add_argument("--output")
    args = parser.parse_args()
    report = analyze(args.manifest, args.replay_root)
    rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
    print(rendered)
    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as destination:
            destination.write(rendered + "\n")


if __name__ == "__main__":
    main()
