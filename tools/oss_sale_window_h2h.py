#!/usr/bin/env python3
"""Sale-window H2H. Offline IsolatedFileAgent. Does not change root main.py."""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.oss_arena import run_job_queue  # noqa: E402
from tools.oss_lineage import load_json, utc_now, write_json  # noqa: E402
from tools.winrate_gate import classify_verdict, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg" / "oss_sale_window_h2h.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
OUT_DIR = (
    ROOT / "src" / "agent" / "experiments" / "results" / "oss_sale_window_h2h"
)
SEED_BLOCK = "4940-4963"
PLAYERS = {
    "two_coins": ROOT / "tests" / "fixtures" / "opponents" / "oss-two-coins-lb-2650" / "main.py",
    "herd_safe_2700": (
        ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-herd-safe-lb-2700" / "main.py"
    ),
    "high_noon": (
        ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-two-coins-high-noon" / "main.py"
    ),
}


def load_prereg():
    return load_json(PREREG_PATH)


def seeds_for(split_name):
    spec = load_prereg()["splits"][split_name]
    return list(range(int(spec["lo"]), int(spec["hi"]) + 1))


def mark_seeds():
    registry = load_json(SEED_REGISTRY)
    if SEED_BLOCK not in registry.setdefault("do_not_reuse", []):
        registry["do_not_reuse"].append(SEED_BLOCK)
    allocations = registry.setdefault("consumed_allocations", {})
    allocations["oss_sale_window_h2h"] = {
        "card": "CARD-OSS-SALE-WINDOW-H2H",
        "train": {"lo": 4940, "hi": 4947},
        "validation": {"lo": 4948, "hi": 4955, "unread_until_train_pass": True},
        "holdout": {"lo": 4956, "hi": 4963, "sealed": True},
        "status": "RUNNING",
    }
    note = allocations.get("reservation_status", "")
    extra = " CARD-OSS-SALE-WINDOW-H2H reserved 4940-4963; train 4940-4947 first."
    if extra.strip() not in note:
        allocations["reservation_status"] = (note + extra).strip()
    write_json(SEED_REGISTRY, registry)


def planned_jobs(split_name):
    prereg = load_prereg()
    seeds = seeds_for(split_name)
    jobs = []
    for left, right in prereg["pairs"]:
        player_a, player_b = sorted((left, right))
        for seed in seeds:
            for seat in (0, 1):
                jobs.append({
                    "player_a": player_a,
                    "player_b": player_b,
                    "path_a": str(PLAYERS[player_a]),
                    "path_b": str(PLAYERS[player_b]),
                    "seed": int(seed),
                    "seat": int(seat),
                    "board": "sale_window_%s" % split_name,
                })
    return jobs


def pair_games(rows, candidate, control):
    games = []
    crashes = 0
    for row in rows:
        names = {row.get("player_a"), row.get("player_b")}
        if names != {candidate, control}:
            continue
        if row.get("status") == "CRASH" or row.get("infra_crash"):
            crashes += 1
            continue
        if row["player_a"] == candidate:
            cand_reward, ctrl_reward = row["reward_a"], row["reward_b"]
        else:
            cand_reward, ctrl_reward = row["reward_b"], row["reward_a"]
        games.append((row["seed"], cand_reward, ctrl_reward, row.get("status")))
    return games, crashes


def summarize_pair(rows, candidate, control):
    games, crashes = pair_games(rows, candidate, control)
    if not games:
        return {
            "candidate": candidate,
            "control": control,
            "n": 0,
            "crashes": crashes,
            "verdict": "WORSE (crash)" if crashes else "INCONCLUSIVE",
        }
    summary = seed_cluster_summary(games)
    summary["candidate"] = candidate
    summary["control"] = control
    summary["crashes"] = crashes
    summary["verdict"] = classify_verdict(
        summary["ci_low"], summary["ci_high"],
        mean_reward=0.0, min_reward=0.0, crashes=crashes,
        gate_policy="winrate_primary",
    )
    summary.pop("rows", None)
    return summary


def cmd_train(args):
    for arena_id, path in PLAYERS.items():
        if not path.is_file():
            raise SystemExit("missing %s at %s" % (arena_id, path))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mark_seeds()
    jsonl = OUT_DIR / "train.jsonl"
    jobs = planned_jobs("train")
    rows = run_job_queue(
        jobs, jsonl, workers=int(args.workers), board_name="sale-window-train",
    )
    pairs = [summarize_pair(rows, left, right) for left, right in load_prereg()["pairs"]]
    herd = next(item for item in pairs if item["candidate"] == "herd_safe_2700" and item["control"] == "two_coins")
    passed = herd.get("verdict") == "STRICTLY_BETTER" and herd.get("crashes", 0) == 0
    document = {
        "kind": "oss_sale_window_h2h",
        "captured_at": utc_now(),
        "source": "tools/oss_sale_window_h2h.py train; IsolatedFileAgent dual-seat H2H",
        "engine_pin": "kaggle-environments==1.32.7",
        "split": "train",
        "seeds": "4940-4947",
        "games": len(rows),
        "panel_passed": passed,
        "pairs": pairs,
        "stop": None if passed else "train not STRICTLY_BETTER; validation and holdout unread",
        "root_main_py_changed": False,
        "upload": "forbidden",
    }
    write_json(OUT_DIR / "train.json", document)
    print(json.dumps(document, indent=2, ensure_ascii=False))
    return 0 if not any(row.get("status") == "CRASH" for row in rows) else 2


def require_train_pass():
    path = OUT_DIR / "train.json"
    if not path.is_file():
        raise SystemExit("refusing validation: missing train.json")
    report = load_json(path)
    if not report.get("panel_passed"):
        raise SystemExit("refusing validation: train panel did not pass")
    return report


def cmd_validation(args):
    require_train_pass()
    jsonl = OUT_DIR / "validation.jsonl"
    jobs = planned_jobs("validation")
    rows = run_job_queue(
        jobs, jsonl, workers=int(args.workers), board_name="sale-window-validation",
    )
    pairs = [summarize_pair(rows, left, right) for left, right in load_prereg()["pairs"]]
    herd = next(
        item for item in pairs
        if item["candidate"] == "herd_safe_2700" and item["control"] == "two_coins"
    )
    passed = herd.get("verdict") == "STRICTLY_BETTER" and herd.get("crashes", 0) == 0
    document = {
        "kind": "oss_sale_window_h2h",
        "captured_at": utc_now(),
        "source": "tools/oss_sale_window_h2h.py validation; IsolatedFileAgent dual-seat H2H",
        "engine_pin": "kaggle-environments==1.32.7",
        "split": "validation",
        "seeds": "4948-4955",
        "games": len(rows),
        "panel_passed": passed,
        "pairs": pairs,
        "stop": None if passed else "validation not STRICTLY_BETTER; holdout unread",
        "root_main_py_changed": False,
        "upload": "forbidden",
    }
    write_json(OUT_DIR / "validation.json", document)
    print(json.dumps(document, indent=2, ensure_ascii=False))
    return 0 if not any(row.get("status") == "CRASH" for row in rows) else 2


def require_validation_pass():
    path = OUT_DIR / "validation.json"
    if not path.is_file():
        raise SystemExit("refusing holdout: missing validation.json")
    report = load_json(path)
    if not report.get("panel_passed"):
        raise SystemExit("refusing holdout: validation panel did not pass")
    return report


def cmd_holdout(args):
    require_validation_pass()
    jsonl = OUT_DIR / "holdout.jsonl"
    jobs = planned_jobs("holdout")
    rows = run_job_queue(
        jobs, jsonl, workers=int(args.workers), board_name="sale-window-holdout",
    )
    pairs = [summarize_pair(rows, left, right) for left, right in load_prereg()["pairs"]]
    herd = next(
        item for item in pairs
        if item["candidate"] == "herd_safe_2700" and item["control"] == "two_coins"
    )
    passed = herd.get("verdict") == "STRICTLY_BETTER" and herd.get("crashes", 0) == 0
    document = {
        "kind": "oss_sale_window_h2h",
        "captured_at": utc_now(),
        "source": "tools/oss_sale_window_h2h.py holdout; IsolatedFileAgent dual-seat H2H",
        "engine_pin": "kaggle-environments==1.32.7",
        "split": "holdout",
        "seeds": "4956-4963",
        "games": len(rows),
        "panel_passed": passed,
        "pairs": pairs,
        "root_main_py_changed": False,
        "upload": "forbidden",
        "note": "DIAGNOSTIC H2H only. Does not authorize replacing git root main.py or rotating latest-two.",
    }
    write_json(OUT_DIR / "holdout.json", document)
    print(json.dumps(document, indent=2, ensure_ascii=False))
    return 0 if not any(row.get("status") == "CRASH" for row in rows) else 2


def build_parser():
    parser = argparse.ArgumentParser(description="Sale-window H2H (no root change)")
    sub = parser.add_subparsers(dest="command", required=True)
    train = sub.add_parser("train")
    train.add_argument("--workers", type=int, default=8)
    train.set_defaults(func=cmd_train)
    validation = sub.add_parser("validation")
    validation.add_argument("--workers", type=int, default=8)
    validation.set_defaults(func=cmd_validation)
    holdout = sub.add_parser("holdout")
    holdout.add_argument("--workers", type=int, default=8)
    holdout.set_defaults(func=cmd_holdout)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
