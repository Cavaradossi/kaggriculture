#!/usr/bin/env python3
"""Summarize our uploaded 0909 public matches. Offline catalog/raw only.

Not a paired gate. Cannot promote. License review is not involved.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from tools.own_schedule_leftover import (  # noqa: E402
    empty_last_day_stats,
    last_day_symptom,
    harvestable_yield_units,
    inventory_unit_count,
    shed_nonseed_count,
    SHED_CAPACITY,
    LAST_DAY,
)
from tools.replay_io import load_episode  # noqa: E402
from tools.tape_ood import cash_wdl, classify_route  # noqa: E402

DEFAULT_CATALOG = ROOT / "replay_catalog" / "submissions" / "56146840.json"
DEFAULT_RAW = ROOT / "replay" / "submissions" / "56146840" / "episodes"
OUR_TEAM = "Hoo Woo"


def wdl_from_record(record):
    if record.get("self_play") or record.get("our_seat") is None:
        return None
    seat = int(record["our_seat"])
    rewards = record["rewards"]
    return cash_wdl(rewards[seat], rewards[1 - seat])


def opponent_name(record, team=OUR_TEAM):
    names = list(record.get("teams") or [])
    others = [name for name in names if name != team]
    if not others:
        return "self_play"
    return others[0]


def summarize_catalog(document, team=OUR_TEAM):
    by_opp = defaultdict(lambda: {"W": 0, "D": 0, "L": 0, "self_play": 0, "n": 0})
    losses = []
    for record in document.get("episodes", []):
        wdl = wdl_from_record(record)
        opp = opponent_name(record, team)
        bucket = by_opp[opp]
        bucket["n"] += 1
        if record.get("self_play") or record.get("our_seat") is None:
            bucket["self_play"] += 1
            continue
        if wdl in ("W", "D", "L"):
            bucket[wdl] += 1
        if wdl == "L":
            seat = int(record["our_seat"])
            losses.append({
                "episode_id": record["episode_id"],
                "opponent": opp,
                "seed": record.get("seed"),
                "our_reward": record["rewards"][seat],
                "opp_reward": record["rewards"][1 - seat],
                "our_seat": seat,
                "raw_path": record.get("raw_path"),
            })
    public = {k: v for k, v in by_opp.items() if k != "self_play"}
    n_public = sum(v["W"] + v["D"] + v["L"] for v in public.values())
    return {
        "team": team,
        "episodes": len(document.get("episodes") or []),
        "public_games": n_public,
        "public_W": sum(v["W"] for v in public.values()),
        "public_D": sum(v["D"] for v in public.values()),
        "public_L": sum(v["L"] for v in public.values()),
        "by_opponent": dict(sorted(by_opp.items(), key=lambda item: (
            -(item[1]["L"]), item[0]))),
        "losses": losses,
        "snapshot": document.get("submission_snapshot") or {},
        "summary": document.get("summary") or {},
    }


def _obs(step_seat):
    if not isinstance(step_seat, dict):
        return {}
    obs = step_seat.get("observation") or step_seat
    if hasattr(obs, "toDict"):
        return obs.toDict()
    return obs if isinstance(obs, dict) else {}


def leftover_from_replay(path, our_seat):
    replay = load_episode(path)
    steps = replay.get("steps") or []
    stats = empty_last_day_stats()
    shops = None
    last_obs = {}
    for row in steps:
        if not isinstance(row, list) or our_seat >= len(row):
            continue
        obs = _obs(row[our_seat])
        if not obs:
            continue
        last_obs = obs
        if int(obs.get("day") or -1) != LAST_DAY:
            continue
        stats["last_day_steps"] += 1
        private = obs.get("private") or {}
        farm = (obs.get("farms") or [{}])[our_seat] if isinstance(obs.get("farms"), list) else {}
        backpack = inventory_unit_count(private.get("inventories"))
        shed_count = shed_nonseed_count(private.get("shed"))
        stats["backpack_units_max_last_day"] = max(
            stats["backpack_units_max_last_day"], backpack)
        stats["shed_nonseed_max_last_day"] = max(
            stats["shed_nonseed_max_last_day"], shed_count)
        if shed_count >= SHED_CAPACITY:
            stats["shed_at_capacity_last_day"] = True
        stats["harvestable_yield_final"] = harvestable_yield_units(
            farm.get("tiles") if isinstance(farm, dict) else [])
        shops = list((obs.get("town") or {}).get("unlocked_shops") or shops or [])
        action = row[our_seat].get("action") if isinstance(row[our_seat], dict) else {}
        market = action.get("market") if isinstance(action, dict) else None
        if market:
            stats["unfilled_sell_orders"] = stats.get("unfilled_sell_orders") or 0
    route = classify_route(shops or list(
        (last_obs.get("town") or {}).get("unlocked_shops") or []))
    stats["last_day_symptom"] = last_day_symptom(stats)
    return {"last_day": stats, "route": route, "shops": shops}


def cmd_summarize(args):
    catalog = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
    report = summarize_catalog(document=catalog, team=args.team)
    if args.leftover:
        raw_root = Path(args.raw_root)
        for row in report["losses"]:
            path = raw_root / row["raw_path"]
            if not path.is_file():
                row["leftover_error"] = "missing raw"
                continue
            extra = leftover_from_replay(path, row["our_seat"])
            row.update(extra)
    out = Path(args.out) if args.out else ROOT / "src" / "agent" / "experiments" / "results" / "own_0909_schedule" / "public_losses.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "public_W": report["public_W"],
        "public_D": report["public_D"],
        "public_L": report["public_L"],
        "loss_opponents": sorted({row["opponent"] for row in report["losses"]}),
        "out": str(out),
    }, indent=2, ensure_ascii=False))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="0909 public match summary")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    parser.add_argument("--raw-root", default=str(DEFAULT_RAW))
    parser.add_argument("--team", default=OUR_TEAM)
    parser.add_argument("--leftover", action="store_true")
    parser.add_argument("--out", default=None)
    parser.set_defaults(func=cmd_summarize)
    args = parser.parse_args(argv)
    return cmd_summarize(args)


if __name__ == "__main__":
    raise SystemExit(main())
