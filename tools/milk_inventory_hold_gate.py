"""Paired gate for CARD-MILK-INVENTORY-HOLD.

The candidate differs from hire-then-land production control only by enabling
``milk_inventory_hold``. Control keeps ``intraday_buy_land`` true. Train is
adjudicated first; validation is not inspected until train passes; holdout
starts only after validation passes.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import multiprocessing as mp
import os
import statistics
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as imported_candidate  # noqa: E402
from src.agent import strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.winrate_gate import cvar10, seed_cluster_summary  # noqa: E402

CARD = "CARD-MILK-INVENTORY-HOLD"
RESULT_BASENAME = "milk_inventory_hold"
TRAIN = list(range(1400, 1464))
VALIDATION = list(range(1464, 1528))
HOLDOUT = list(range(1528, 1592))
DEFAULT_WORKERS = min(max(1, (mp.cpu_count() or 2) - 2), 8)
LAYERS = {"milk_inventory_hold": True}
CONTROL_LAYERS = {"milk_inventory_hold": False, "intraday_buy_land": True}
LIQUIDATE_FROM_DAY = 28


def _candidate_agent(observation, configuration):
    with strategy.temporary_overrides(layers=LAYERS):
        return imported_candidate(observation, configuration)


def _control_agent(observation, configuration):
    with strategy.temporary_overrides(layers=CONTROL_LAYERS):
        return imported_candidate(observation, configuration)


def _seat_metrics(env, seat):
    first_milk_inventory = None
    milk_sells_before_liquidation = 0
    for _step_index, row in enumerate(env.steps):
        if not isinstance(row, list) or len(row) <= seat or not isinstance(row[seat], dict):
            continue
        payload = row[seat]
        observation = payload.get("observation") or {}
        action = payload.get("action") or {}
        try:
            day = int(observation.get("day", -1))
        except (TypeError, ValueError):
            day = -1
        if day >= 9 and first_milk_inventory is None:
            inventory = ((observation.get("market") or {}).get("inventory") or {})
            first_milk_inventory = inventory.get("MILK")
        if 9 <= day < LIQUIDATE_FROM_DAY:
            market_orders = action.get("market") or []
            if any(
                isinstance(order, list)
                and len(order) >= 2
                and order[0] == "SELL"
                and order[1] == "MILK"
                for order in market_orders
            ):
                milk_sells_before_liquidation += 1
    return {
        "first_day9_milk_inventory": first_milk_inventory,
        "milk_sells_before_liquidation": milk_sells_before_liquidation,
    }


def _run_game(seed, candidate_first):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    agents = (_candidate_agent, _control_agent) if candidate_first else (
        _control_agent, _candidate_agent
    )
    try:
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(list(agents))
    except BaseException as exc:
        return {
            "seed": int(seed),
            "candidate_first": bool(candidate_first),
            "candidate_reward": 0.0,
            "control_reward": 0.0,
            "candidate_status": "CRASH",
            "control_status": "CRASH",
            "candidate_metrics": {"error": repr(exc)},
            "control_metrics": {"error": repr(exc)},
            "status": "CRASH",
        }

    cand_seat = 0 if candidate_first else 1
    ctrl_seat = 1 - cand_seat
    cand_state = env.state[cand_seat]
    ctrl_state = env.state[ctrl_seat]
    status = "DONE" if cand_state.status == ctrl_state.status == "DONE" else "CRASH"
    return {
        "seed": int(seed),
        "candidate_first": bool(candidate_first),
        "candidate_reward": float(cand_state.reward or 0.0),
        "control_reward": float(ctrl_state.reward or 0.0),
        "candidate_status": cand_state.status,
        "control_status": ctrl_state.status,
        "candidate_metrics": _seat_metrics(env, cand_seat),
        "control_metrics": _seat_metrics(env, ctrl_seat),
        "status": status,
    }


def _run_seed_cluster(seed):
    return [_run_game(seed, True), _run_game(seed, False)]


def _flatten(cluster_rows):
    rows = []
    for entry in cluster_rows:
        rows.extend(entry)
    return rows


def _mean_or_none(values):
    values = list(values)
    return statistics.fmean(values) if values else None


def _summarize(rows, split_name):
    games = [
        (row["seed"], row["candidate_reward"], row["control_reward"], row["status"])
        for row in rows
    ]
    clusters = seed_cluster_summary(games)
    cand_rewards = [row["candidate_reward"] for row in rows]
    ctrl_rewards = [row["control_reward"] for row in rows]
    cand_statuses = [row["candidate_status"] for row in rows]
    ctrl_statuses = [row["control_status"] for row in rows]
    cand_metrics = [row["candidate_metrics"] for row in rows]
    ctrl_metrics = [row["control_metrics"] for row in rows]
    candidate_summary = {
        "mean_reward": _mean_or_none(cand_rewards),
        "min_reward": min(cand_rewards) if cand_rewards else None,
        "cvar10": cvar10(cand_rewards),
        "statuses": dict(Counter(cand_statuses)),
        "milk_sells_before_liquidation": sum(
            int(m.get("milk_sells_before_liquidation", 0) or 0) for m in cand_metrics
        ),
    }
    control_summary = {
        "mean_reward": _mean_or_none(ctrl_rewards),
        "min_reward": min(ctrl_rewards) if ctrl_rewards else None,
        "cvar10": cvar10(ctrl_rewards),
        "statuses": dict(Counter(ctrl_statuses)),
        "milk_sells_before_liquidation": sum(
            int(m.get("milk_sells_before_liquidation", 0) or 0) for m in ctrl_metrics
        ),
    }
    paired = {
        "games": len(games),
        "clusters": clusters,
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "candidate_mean_reward": candidate_summary["mean_reward"],
        "control_mean_reward": control_summary["mean_reward"],
        "candidate_cvar10": candidate_summary["cvar10"],
        "control_cvar10": control_summary["cvar10"],
        "candidate_min_reward": candidate_summary["min_reward"],
        "control_min_reward": control_summary["min_reward"],
        "candidate_statuses": dict(candidate_summary["statuses"]),
        "control_statuses": dict(control_summary["statuses"]),
        "non_done_count": sum(
            1 for status in cand_statuses + ctrl_statuses if status != "DONE"
        ),
    }
    gate_pass = (
        paired["ci_low"] > 0.5
        and candidate_summary["mean_reward"] is not None
        and control_summary["mean_reward"] is not None
        and candidate_summary["mean_reward"] >= control_summary["mean_reward"]
        and candidate_summary["cvar10"] >= control_summary["cvar10"]
        and paired["non_done_count"] == 0
    )
    decision = "STRICTLY_BETTER" if gate_pass else "DECIDED_REJECT"
    return {
        "card": CARD,
        "split": split_name,
        "seeds": [row["seed"] for row in rows[::2]],
        "rows": rows,
        "paired": paired,
        "candidate": candidate_summary,
        "control": control_summary,
        "diagnostics": {
            "candidate_first_day9_milk_inventory": [
                m.get("first_day9_milk_inventory") for m in cand_metrics
            ],
            "control_first_day9_milk_inventory": [
                m.get("first_day9_milk_inventory") for m in ctrl_metrics
            ],
        },
        "gate": {
            "train": "Wilson low > 0.5; mean and CVaR10 must be non-regressing vs control; 0 crash/illegal/non-DONE.",
            "validation": "same gate, read once only after train passes",
            "holdout": "same gate, read once only after validation passes",
            "raw_minimum": "diagnostic_only",
        },
        "decision": decision,
    }


def _write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    return _sha256(path)


def _sha256(path):
    import hashlib

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sealed_pointer(split_name, output_dir=None):
    path = _result_path(split_name, sealed=True, output_dir=output_dir)
    payload = {
        "status": "SEALED_NOT_COMPUTED",
        "artifact_path": path,
        "artifact_exists": os.path.exists(path),
    }
    if os.path.exists(path):
        payload["status"] = "SEALED_COMPUTED_NOT_ADJUDICATED"
        payload["artifact_sha256"] = _sha256(path)
    return payload


def _evaluate_split(split_name, seeds, workers):
    seeds = [int(seed) for seed in seeds]
    workers = max(1, int(workers))
    if workers == 1 or len(seeds) <= 1:
        cluster_rows = [_run_seed_cluster(seed) for seed in seeds]
    else:
        with cf.ProcessPoolExecutor(max_workers=min(workers, len(seeds))) as pool:
            cluster_rows = list(pool.map(_run_seed_cluster, seeds))
    rows = _flatten(cluster_rows)
    return _summarize(rows, split_name)


def _default_output_dir():
    return os.path.join(
        ROOT, "src", "agent", "experiments", "results", RESULT_BASENAME
    )


def _result_path(split_name, sealed=False, output_dir=None):
    output_dir = output_dir or _default_output_dir()
    if split_name == "validation" and sealed:
        return os.path.join(output_dir, "validation.sealed.json")
    if split_name == "holdout" and sealed:
        return os.path.join(output_dir, "holdout.sealed.json")
    return os.path.join(output_dir, f"{split_name}.json")


def _summary_path(output_dir=None):
    output_dir = output_dir or _default_output_dir()
    return os.path.join(output_dir, f"{RESULT_BASENAME}.json")


def _run_and_write(split_name, seeds, workers, output_dir=None):
    report = _evaluate_split(split_name, seeds, workers)
    path = _result_path(split_name, sealed=(split_name != "train"), output_dir=output_dir)
    digest = _write_json(path, report)
    report["artifact_path"] = path
    report["artifact_sha256"] = digest
    return report


def _main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["train", "validation", "holdout", "all"],
                        default="all")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--output-dir", default=_default_output_dir())
    parser.add_argument("--train-seeds", default=",".join(map(str, TRAIN)))
    parser.add_argument("--validation-seeds", default=",".join(map(str, VALIDATION)))
    parser.add_argument("--holdout-seeds", default=",".join(map(str, HOLDOUT)))
    args = parser.parse_args()

    train_seeds = [int(s) for s in args.train_seeds.split(",") if s.strip()]
    validation_seeds = [int(s) for s in args.validation_seeds.split(",") if s.strip()]
    holdout_seeds = [int(s) for s in args.holdout_seeds.split(",") if s.strip()]

    if args.split == "train":
        report = _run_and_write("train", train_seeds, args.workers, args.output_dir)
    elif args.split == "validation":
        report = _run_and_write("validation", validation_seeds, args.workers, args.output_dir)
    elif args.split == "holdout":
        report = _run_and_write("holdout", holdout_seeds, args.workers, args.output_dir)
    else:
        train_report = _run_and_write("train", train_seeds, args.workers, args.output_dir)
        if train_report["decision"] != "STRICTLY_BETTER":
            report = {
                "card": CARD,
                "split": "all",
                "decision": train_report["decision"],
                "train": train_report,
                "validation": _sealed_pointer("validation", args.output_dir),
            }
            digest = _write_json(_summary_path(args.output_dir), report)
            report["artifact_path"] = _summary_path(args.output_dir)
            report["artifact_sha256"] = digest
            print(json.dumps({
                key: report[key] for key in report if key != "train"
            } | {
                "train": {
                    "decision": train_report["decision"],
                    "paired": train_report["paired"],
                    "candidate": train_report["candidate"],
                    "control": train_report["control"],
                    "artifact_sha256": train_report.get("artifact_sha256"),
                }
            }, indent=2, sort_keys=True))
            return 1
        validation_report = _run_and_write(
            "validation", validation_seeds, args.workers, args.output_dir
        )
        report = {
            "card": CARD,
            "split": "all",
            "train": train_report,
            "validation": validation_report,
        }
        if validation_report["decision"] == "STRICTLY_BETTER":
            holdout_report = _run_and_write(
                "holdout", holdout_seeds, args.workers, args.output_dir
            )
            report["holdout"] = holdout_report
            report["decision"] = holdout_report["decision"]
        else:
            report["decision"] = validation_report["decision"]
        digest = _write_json(_summary_path(args.output_dir), report)
        report["artifact_path"] = _summary_path(args.output_dir)
        report["artifact_sha256"] = digest
    print(json.dumps({
        "card": report.get("card"),
        "split": report.get("split"),
        "decision": report.get("decision"),
        "paired": report.get("paired"),
        "candidate": report.get("candidate"),
        "control": report.get("control"),
        "artifact_sha256": report.get("artifact_sha256"),
        "train_decision": (report.get("train") or {}).get("decision"),
        "validation_decision": (report.get("validation") or {}).get("decision"),
        "holdout_decision": (report.get("holdout") or {}).get("decision"),
    }, indent=2, sort_keys=True))
    return 0 if report["decision"] == "STRICTLY_BETTER" else 1


if __name__ == "__main__":
    raise SystemExit(_main())
