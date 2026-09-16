#!/usr/bin/env python3
"""Compare phase-level behavior across submission and top-loss replay catalogs.

This is descriptive replay evidence. It does not estimate counterfactual value
or authorize promotion. The goal is to turn public replay seats into compact
phase profiles that can seed falsifiable planning hypotheses.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.phase_profile import commands, phase_for_day, tile_profile  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402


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


def _mean(values):
    return statistics.fmean(values) if values else None


def _safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _farm(observation, seat):
    farms = observation.get("farms") or []
    if seat < len(farms) and isinstance(farms[seat], dict):
        return farms[seat]
    return {}


def _private(observation):
    private = observation.get("private")
    return private if isinstance(private, dict) else {}


def _inventory_totals(private):
    shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
    inventories = private.get("inventories")
    backpack = Counter()
    if isinstance(inventories, list):
        for inventory in inventories:
            if isinstance(inventory, dict):
                for product, value in inventory.items():
                    backpack[str(product)] += _safe_int(value)
    return (
        Counter({product: _safe_int(shed.get(product)) for product in PRODUCTS}),
        Counter({product: backpack.get(product, 0) for product in PRODUCTS}),
    )


def _raw_path(root, raw_path):
    root = Path(root)
    plain = root / raw_path
    if plain.exists():
        return plain
    gz = root / f"{raw_path}.gz"
    if gz.exists():
        return gz
    raise FileNotFoundError(f"missing replay {plain} or {gz}")


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def seats_from_submission(catalog_path, raw_root, team):
    catalog = _load(catalog_path)
    result = []
    skipped_self_play = 0
    for episode in catalog.get("episodes") or []:
        if episode.get("self_play"):
            skipped_self_play += 1
            continue
        replay = load_episode(str(_raw_path(raw_root, episode["raw_path"])))
        teams = replay.get("info", {}).get("TeamNames") or episode.get("teams") or []
        for seat in episode.get("seats") or []:
            if team and seat.get("team") != team:
                continue
            seat_index = int(seat["seat"])
            opponent = teams[1 - seat_index] if len(teams) > 1 else None
            result.append({
                "group": Path(catalog_path).stem,
                "role": "submission_team",
                "team": seat.get("team"),
                "opponent": opponent,
                "episode_id": int(episode["episode_id"]),
                "seat": seat_index,
                "raw_path": episode["raw_path"],
                "replay": replay,
            })
    catalog["_phase_compare_skipped_self_play"] = skipped_self_play
    return catalog, result


def seats_from_top_loss(catalog_path, raw_root):
    catalog = _load(catalog_path)
    result = []
    for team in catalog.get("leaderboard") or []:
        for loss in team.get("losses") or []:
            replay = load_episode(str(_raw_path(raw_root, loss["raw_path"])))
            teams = replay.get("info", {}).get("TeamNames") or []
            for role, seat_key in (
                ("top_loss_seat", "seat"),
                ("loss_winner_seat", "winner_seat"),
            ):
                seat_index = int(loss[seat_key])
                opponent = teams[1 - seat_index] if len(teams) > 1 else None
                result.append({
                    "group": "top_loss",
                    "role": role,
                    "rank": team.get("rank"),
                    "leaderboard_score": team.get("leaderboard_score"),
                    "team": teams[seat_index] if seat_index < len(teams) else (
                        team.get("team_name") if role == "top_loss_seat" else loss.get("winner_name")
                    ),
                    "opponent": opponent,
                    "episode_id": int(loss["episode_id"]),
                    "seat": seat_index,
                    "raw_path": loss["raw_path"],
                    "replay": replay,
                })
    return catalog, result


def _profile_row(row):
    replay = row["replay"]
    seat = row["seat"]
    opponent = 1 - seat
    phase_counts = defaultdict(Counter)
    day_end = {}
    land_unlocks = []
    previous_quadrants = None
    peak_crops = Counter()
    peak_animals = Counter()
    peak_shed = Counter()
    peak_backpack = Counter()

    for step_index, step in enumerate(replay.get("steps") or []):
        if not isinstance(step, list) or seat >= len(step):
            continue
        seat_step = step[seat] or {}
        observation = seat_step.get("observation") or {}
        day = _safe_int(observation.get("day"), step_index // 24)
        hour = _safe_int(observation.get("hour"), step_index % 24)
        phase = phase_for_day(day)
        farm = _farm(observation, seat)
        crops, animals, weeds = tile_profile(farm)
        peak_crops |= crops
        peak_animals |= animals
        private = _private(observation)
        shed, backpack = _inventory_totals(private)
        peak_shed |= shed
        peak_backpack |= backpack
        quadrants = len(farm.get("unlocked_quadrants") or ["NW"])
        if previous_quadrants is None:
            previous_quadrants = quadrants
        elif quadrants > previous_quadrants:
            land_unlocks.append({"step": step_index, "day": day, "hour": hour, "quadrants": quadrants})
            previous_quadrants = quadrants
        if hour == 23:
            day_end[day] = {
                "step": step_index,
                "money": _safe_float(farm.get("money")),
                "quadrants": quadrants,
                "hands": len(farm.get("hands") or []),
                "crops": sum(crops.values()),
                "animals": sum(animals.values()),
                "weeds": weeds,
                "shed_total": sum(shed.values()),
                "backpack_total": sum(backpack.values()),
            }
        if phase is None:
            continue
        action = seat_step.get("action")
        if not isinstance(action, dict):
            continue
        phase_counts[phase]["turns"] += 1
        for command in commands(action):
            verb = str(command[0])
            phase_counts[phase][f"verb:{verb}"] += 1
            if verb in {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL"}:
                item = str(command[1]) if len(command) > 1 else "UNKNOWN"
                quantity = _safe_int(command[2] if len(command) > 2 else 1, 1)
                phase_counts[phase][f"{verb.lower()}:{item}"] += quantity

    rewards = replay.get("rewards") or []
    reward = _safe_float(rewards[seat]) if seat < len(rewards) else None
    opponent_reward = _safe_float(rewards[opponent]) if opponent < len(rewards) else None
    return {
        **{key: value for key, value in row.items() if key != "replay"},
        "reward": reward,
        "opponent_reward": opponent_reward,
        "margin": reward - opponent_reward if reward is not None and opponent_reward is not None else None,
        "land_unlocks": land_unlocks,
        "peak_crops": dict(sorted(peak_crops.items())),
        "peak_animals": dict(sorted(peak_animals.items())),
        "peak_shed": {key: value for key, value in sorted(peak_shed.items()) if value},
        "peak_backpack": {key: value for key, value in sorted(peak_backpack.items()) if value},
        "day_end": {str(day): value for day, value in sorted(day_end.items())},
        "phase_counts": {phase: dict(counter) for phase, counter in sorted(phase_counts.items())},
    }


def _phase_value(row, phase, key):
    return _safe_float((row.get("phase_counts") or {}).get(phase, {}).get(key))


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row.get("group"), row.get("role"))].append(row)
    summaries = []
    for (group, role), items in sorted(groups.items()):
        margins = [row["margin"] for row in items if row.get("margin") is not None]
        rewards = [row["reward"] for row in items if row.get("reward") is not None]
        land_counts = [len(row.get("land_unlocks") or []) for row in items]
        terminal_sell = [_phase_value(row, "liquidation", "verb:SELL") for row in items]
        production_sell = [_phase_value(row, "production", "verb:SELL") for row in items]
        peak_crops = Counter()
        peak_animals = Counter()
        for row in items:
            peak_crops |= Counter(row.get("peak_crops") or {})
            peak_animals |= Counter(row.get("peak_animals") or {})
        summaries.append({
            "group": group,
            "role": role,
            "rows": len(items),
            "wins": sum(1 for margin in margins if margin > 0),
            "losses": sum(1 for margin in margins if margin < 0),
            "draws": sum(1 for margin in margins if margin == 0),
            "reward_mean": _mean(rewards),
            "margin_mean": _mean(margins),
            "land_unlocks_mean": _mean(land_counts),
            "production_sell_commands_mean": _mean(production_sell),
            "liquidation_sell_commands_mean": _mean(terminal_sell),
            "max_peak_crops": dict(sorted(peak_crops.items())),
            "max_peak_animals": dict(sorted(peak_animals.items())),
        })
    return summaries


def build(args):
    sources = []
    all_rows = []
    for spec in args.submission or []:
        catalog_path, raw_root, team = spec.split("=", 2)
        catalog, seats = seats_from_submission(catalog_path, raw_root, team)
        sources.append({
            "kind": "submission",
            "catalog": catalog_path,
            "raw_root": raw_root,
            "team": team,
            "captured_at": (catalog.get("submission_snapshot") or {}).get("captured_at") or catalog.get("captured_at"),
            "source": catalog.get("source") or (catalog.get("submission_snapshot") or {}).get("description"),
            "skipped_self_play": catalog.get("_phase_compare_skipped_self_play", 0),
        })
        all_rows.extend(_profile_row(row) for row in seats)
    for spec in args.top_loss or []:
        catalog_path, raw_root = spec.split("=", 1)
        catalog, seats = seats_from_top_loss(catalog_path, raw_root)
        sources.append({
            "kind": "top_loss_sample",
            "catalog": catalog_path,
            "raw_root": raw_root,
            "captured_at": catalog.get("captured_at"),
            "source": catalog.get("source"),
        })
        all_rows.extend(_profile_row(row) for row in seats)
    return {
        "schema_version": 1,
        "kind": "replay_phase_compare",
        "source": "python tools/replay_phase_compare.py " + " ".join(sys.argv[1:]),
        "warning": "descriptive replay profile; not counterfactual value or promotion evidence",
        "sources": sources,
        "summary": summarize(all_rows),
        "rows": all_rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--submission",
        action="append",
        help="catalog=raw_root=team, e.g. replay_catalog/submissions/1.json=replay/submissions/1/episodes=OnlyFarms",
    )
    parser.add_argument(
        "--top-loss",
        action="append",
        help="catalog=raw_root for sync_top_replays --losses-per-team output",
    )
    parser.add_argument("--output")
    args = parser.parse_args()
    report = build(args)
    rendered = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
