#!/usr/bin/env python3
"""Summarize V45 public losses into candidate offline-teacher windows.

This is descriptive replay evidence.  It creates a compact table of repeated
loss states so a later card can choose one observable window and generate
counterfactual rollout labels.  It does not estimate causal value.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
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
CHECK_DAYS = (12, 18, 23, 27, 29)


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def mean(values):
    return statistics.fmean(values) if values else None


def raw_path(raw_root, catalog_record):
    root = Path(raw_root)
    path = root / catalog_record["raw_path"]
    if path.exists():
        return path
    gz_path = root / f"{catalog_record['raw_path']}.gz"
    if gz_path.exists():
        return gz_path
    raise FileNotFoundError(f"missing replay raw for {catalog_record['episode_id']}")


def farm_at(observation, seat):
    farms = observation.get("farms") or []
    if 0 <= seat < len(farms) and isinstance(farms[seat], dict):
        return farms[seat]
    return {}


def private_shed(observation):
    private = observation.get("private")
    shed = private.get("shed") if isinstance(private, dict) else {}
    return Counter({product: safe_int(shed.get(product)) for product in PRODUCTS})


def seat_action(step, seat):
    if not isinstance(step, list) or seat >= len(step):
        return {}
    action = (step[seat] or {}).get("action")
    return action if isinstance(action, dict) else {}


def canonical_action(action):
    return json.dumps(action if isinstance(action, dict) else {}, sort_keys=True, separators=(",", ":"))


def action_similarity(replay, seat):
    total = 0
    same = 0
    first_divergence = None
    for step_index, step in enumerate(replay.get("steps") or []):
        if not isinstance(step, list) or len(step) < 2:
            continue
        own = canonical_action(seat_action(step, seat))
        other = canonical_action(seat_action(step, 1 - seat))
        total += 1
        if own == other:
            same += 1
        elif first_divergence is None:
            first_divergence = step_index
    return {
        "action_match_rate": same / total if total else None,
        "first_action_divergence_step": first_divergence,
        "first_action_divergence_day": None if first_divergence is None else first_divergence // 24,
    }


def market_counts(action):
    counts = Counter()
    for command in commands(action):
        verb = str(command[0])
        counts[f"verb:{verb}"] += 1
        if verb in {"SELL", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"}:
            item = str(command[1]) if len(command) > 1 else "UNKNOWN"
            quantity = safe_int(command[2] if len(command) > 2 else 1, 1)
            counts[f"{verb.lower()}:{item}"] += quantity
    return counts


def profile_seat(replay, seat):
    daily = {}
    phase_counts = defaultdict(Counter)
    land_unlock_days = {}
    previous_quadrants = None
    for step_index, step in enumerate(replay.get("steps") or []):
        if not isinstance(step, list) or seat >= len(step):
            continue
        seat_step = step[seat] or {}
        observation = seat_step.get("observation") or {}
        day = safe_int(observation.get("day"), step_index // 24)
        hour = safe_int(observation.get("hour"), step_index % 24)
        farm = farm_at(observation, seat)
        opponent_farm = farm_at(observation, 1 - seat)
        quadrants = len(farm.get("unlocked_quadrants") or ["NW"])
        if previous_quadrants is None:
            previous_quadrants = quadrants
        elif quadrants > previous_quadrants:
            for count in range(previous_quadrants + 1, quadrants + 1):
                land_unlock_days.setdefault(str(count), day)
            previous_quadrants = quadrants
        phase = phase_for_day(day)
        if phase is not None:
            phase_counts[phase].update(market_counts(seat_action(step, seat)))
        if hour == 23 or step_index == len(replay.get("steps") or []) - 1:
            crops, animals, weeds = tile_profile(farm)
            opponent_crops, opponent_animals, opponent_weeds = tile_profile(opponent_farm)
            shed = private_shed(observation)
            daily[str(day)] = {
                "money": safe_float(farm.get("money")),
                "opponent_money": safe_float(opponent_farm.get("money")),
                "money_gap": safe_float(farm.get("money")) - safe_float(opponent_farm.get("money")),
                "quadrants": quadrants,
                "opponent_quadrants": len(opponent_farm.get("unlocked_quadrants") or ["NW"]),
                "hands": len(farm.get("hands") or []),
                "opponent_hands": len(opponent_farm.get("hands") or []),
                "crops": dict(sorted(crops.items())),
                "opponent_crops": dict(sorted(opponent_crops.items())),
                "animals": dict(sorted(animals.items())),
                "opponent_animals": dict(sorted(opponent_animals.items())),
                "weeds": weeds,
                "opponent_weeds": opponent_weeds,
                "shed": {key: value for key, value in sorted(shed.items()) if value},
            }
    return {
        "daily": daily,
        "phase_counts": {phase: dict(counter) for phase, counter in phase_counts.items()},
        "land_unlock_days": dict(sorted(land_unlock_days.items())),
    }


def selected_daily(profile):
    daily = profile["daily"]
    result = {}
    for day in CHECK_DAYS:
        key = str(day)
        if key in daily:
            result[key] = daily[key]
    return result


def classify_loss(profile):
    daily = profile["daily"]
    tags = []
    day18 = daily.get("18") or {}
    day23 = daily.get("23") or {}
    day27 = daily.get("27") or {}
    if day18 and day18.get("money_gap", 0) < -2500:
        tags.append("cash_gap_by_day18")
    if day23 and day23.get("money_gap", 0) < -5000:
        tags.append("cash_gap_by_day23")
    if day27 and day27.get("money_gap", 0) < -8000:
        tags.append("cash_gap_by_day27")
    if day23 and day23.get("quadrants", 0) < day23.get("opponent_quadrants", 0):
        tags.append("land_deficit_day23")
    own_tomato = safe_int((day23.get("crops") or {}).get("TOMATO"))
    opp_tomato = safe_int((day23.get("opponent_crops") or {}).get("TOMATO"))
    if day23 and own_tomato + 6 <= opp_tomato:
        tags.append("tomato_deficit_day23")
    own_animals = sum(safe_int(value) for value in (day23.get("animals") or {}).values())
    opp_animals = sum(safe_int(value) for value in (day23.get("opponent_animals") or {}).values())
    if day23 and own_animals + 4 <= opp_animals:
        tags.append("animal_deficit_day23")
    production_sell = profile.get("phase_counts", {}).get("production", {}).get("verb:SELL", 0)
    liquidation_sell = profile.get("phase_counts", {}).get("liquidation", {}).get("verb:SELL", 0)
    if production_sell < 180:
        tags.append("low_production_sell_count")
    if liquidation_sell > 180:
        tags.append("heavy_terminal_liquidation")
    return tags or ["unclassified_loss"]


def read_catalog(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def loss_rows(catalog, raw_root, min_margin):
    rows = []
    for episode in catalog.get("episodes") or []:
        if episode.get("self_play"):
            continue
        replay = load_episode(str(raw_path(raw_root, episode)))
        teams = replay.get("info", {}).get("TeamNames") or episode.get("teams") or []
        for seat in episode.get("seats") or []:
            team = seat.get("team")
            seat_index = safe_int(seat.get("seat"))
            if team not in set(catalog.get("team_aliases") or [catalog.get("team")]):
                continue
            reward = safe_float(seat.get("reward"))
            opponent_reward = safe_float((episode.get("seats") or [])[1 - seat_index].get("reward"))
            margin = reward - opponent_reward
            if margin >= -abs(min_margin):
                continue
            profile = profile_seat(replay, seat_index)
            rows.append({
                "episode_id": episode["episode_id"],
                "seat": seat_index,
                "team": team,
                "opponent": teams[1 - seat_index] if len(teams) > 1 else None,
                "reward": reward,
                "opponent_reward": opponent_reward,
                "margin": margin,
                "loss_tags": classify_loss(profile),
                **action_similarity(replay, seat_index),
                "selected_daily": selected_daily(profile),
                "phase_counts": profile["phase_counts"],
                "land_unlock_days": profile["land_unlock_days"],
                "raw_path": episode["raw_path"],
            })
    return sorted(rows, key=lambda row: row["margin"])


def summarize(rows):
    tag_counts = Counter(tag for row in rows for tag in row["loss_tags"])
    margins = [row["margin"] for row in rows]
    day_gap = defaultdict(list)
    production_sells = []
    for row in rows:
        for day in CHECK_DAYS:
            snapshot = (row.get("selected_daily") or {}).get(str(day))
            if snapshot:
                day_gap[str(day)].append(safe_float(snapshot.get("money_gap")))
        production_sells.append(
            safe_int((row.get("phase_counts") or {}).get("production", {}).get("verb:SELL"))
        )
    return {
        "losses": len(rows),
        "margin_mean": mean(margins),
        "margin_min": min(margins) if margins else None,
        "margin_median": statistics.median(margins) if margins else None,
        "tag_counts": dict(tag_counts.most_common()),
        "money_gap_mean_by_day": {
            day: mean(values) for day, values in sorted(day_gap.items())
        },
        "production_sell_count_mean": mean(production_sells),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", default="replay_catalog/submissions/56266203.json")
    parser.add_argument("--raw-root", default="replay/submissions/56266203/episodes")
    parser.add_argument("--min-margin", type=float, default=2500.0)
    parser.add_argument(
        "--output",
        default="src/agent/experiments/results/v45_offline_teacher/loss_windows.json",
    )
    args = parser.parse_args()

    catalog = read_catalog(args.catalog)
    rows = loss_rows(catalog, args.raw_root, args.min_margin)
    document = {
        "kind": "v45_loss_window_sampler",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": (
            "python tools/v45_loss_window_sampler.py "
            f"--catalog {args.catalog} --raw-root {args.raw_root} "
            f"--min-margin {args.min_margin} --output {args.output}"
        ),
        "catalog": args.catalog,
        "raw_root": args.raw_root,
        "min_margin": args.min_margin,
        "catalog_snapshot": catalog.get("snapshot", {}),
        "summary": summarize(rows),
        "losses": rows,
        "warning": "Descriptive replay evidence only; not counterfactual value or promotion evidence.",
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(document["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
