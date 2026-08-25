#!/usr/bin/env python3
"""Confirmatory EVAL-01 for the frozen conservative intent student."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import math
import os
import statistics
import sys
import time


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as BASE_AGENT  # noqa: E402
from src.agent import conservative_intent_artifact  # noqa: E402
from src.agent import conservative_intent_policy as intent_policy  # noqa: E402
from src.agent import strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.evaluate_conservative_intent_student import (  # noqa: E402
    _atomic_json, _copy_action, _quantile, _rss_mib,
)
from tools.obs_codec import encode_observation, terminal_rewards  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, seed_cluster_summary  # noqa: E402


CARD_ID = "CONSERVATIVE-INTENT-EVAL-CONFIRM-001"
PREREG_SHA256 = "764801240f5df04c3b26ebd8c32c37f02b5f0d447b6f2947db0602c408067f58"
STUDENT_ARTIFACT_SHA256 = "1ecc0d4635e752c50ac787f3bdb5759d575e41de82a864600b1c4bf47520810c"
SEEDS = {
    "production": tuple(range(23300, 23332)),
    "incumbent": tuple(range(23332, 23364)),
    "repaired_yarn14": tuple(range(23364, 23396)),
}
REQUIRED = {
    "production": "STRICTLY_BETTER",
    "incumbent": "STRICTLY_BETTER",
    "repaired_yarn14": "NON_WORSE",
}
ALLOWED_STATUS = ("DONE", "ACTIVE", "INACTIVE")


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _tree_hash(main_path):
    root = os.path.dirname(os.path.abspath(main_path))
    paths = [os.path.abspath(main_path)]
    source = os.path.join(root, "src")
    for current, directories, files in os.walk(source):
        directories[:] = sorted(item for item in directories if item != "__pycache__")
        for name in sorted(files):
            if name.endswith((".py", ".json")):
                paths.append(os.path.join(current, name))
    digest = hashlib.sha256()
    for path in sorted(paths):
        relative = os.path.relpath(path, root).replace(os.sep, "/")
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        with open(path, "rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
    return digest.hexdigest()


def _deep_size(value):
    seen = set()

    def visit(item):
        identity = id(item)
        if identity in seen:
            return 0
        seen.add(identity)
        total = sys.getsizeof(item)
        if isinstance(item, dict):
            total += sum(visit(key) + visit(child) for key, child in item.items())
        elif isinstance(item, (list, tuple, set, frozenset)):
            total += sum(visit(child) for child in item)
        return total

    return visit(value)


def _candidate(observation, configuration):
    with strategy.temporary_overrides(
        layers={strategy.L_CONSERVATIVE_INTENT_POLICY: True}
    ):
        return BASE_AGENT(observation, configuration)


def _run_job(job):
    label, control_path, seed, candidate_seat, run_key, shadow_path = job
    started = time.time()
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    strategy.reset_cache()
    opponent = IsolatedFileAgent(control_path)
    shadow = IsolatedFileAgent(shadow_path) if label == "production" else None
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    candidate_turns = triggers = changes = 0
    inference_ms = []
    seat_days = {}
    try:
        while not env.done:
            observations = [encode_observation(env.state[index].observation) for index in (0, 1)]
            observations[0]["player"] = 0
            observations[1]["player"] = 1
            actions = []
            for seat, observation in enumerate(observations):
                if seat != candidate_seat:
                    actions.append(_copy_action(opponent(observation, env.configuration)))
                    continue
                before = time.perf_counter()
                predicted = intent_policy.predict(observation)
                inference_ms.append((time.perf_counter() - before) * 1000.0)
                action = _copy_action(_candidate(observation, env.configuration))
                candidate_turns += 1
                triggers += predicted != intent_policy.PRODUCTION
                changed = False
                if shadow is not None:
                    changed = action != _copy_action(shadow(observation, env.configuration))
                    changes += changed
                day = str(int(observation.get("day", 0) or 0))
                bucket = seat_days.setdefault(day, {"turns": 0, "triggers": 0, "changes": 0})
                bucket["turns"] += 1
                bucket["triggers"] += predicted != intent_policy.PRODUCTION
                bucket["changes"] += changed
                actions.append(action)
            env.step(actions)
        rewards = terminal_rewards(env)
        statuses = [str(env.state[index].status) for index in (0, 1)]
        return {
            "run_key": run_key, "control": label, "seed": int(seed),
            "candidate_seat": int(candidate_seat),
            "candidate_reward": float(rewards[candidate_seat]),
            "control_reward": float(rewards[1 - candidate_seat]),
            "game_margin": float(rewards[candidate_seat]) - float(rewards[1 - candidate_seat]),
            "candidate_status": statuses[candidate_seat],
            "control_status": statuses[1 - candidate_seat],
            "status_failure": any(status not in ALLOWED_STATUS for status in statuses),
            "candidate_turns": candidate_turns, "intent_triggers": triggers,
            "action_changes": changes,
            "fallback_coverage": 1.0 - triggers / candidate_turns if candidate_turns else 1.0,
            "action_change_rate": changes / candidate_turns if candidate_turns and shadow is not None else None,
            "seat_day": seat_days, "inference_ms": inference_ms,
            "elapsed_seconds": time.time() - started, "rss_mib": _rss_mib(),
        }
    finally:
        opponent.close()
        if shadow is not None:
            shadow.close()


def _summarize(label, rows):
    clusters = seed_cluster_summary([
        (row["seed"], row["candidate_reward"], row["control_reward"], row["candidate_status"])
        for row in rows
    ])
    margins = [float(row["margin_sum"]) for row in clusters["rows"]]
    tail_count = max(1, int(math.ceil(len(margins) * 0.10)))
    cvar10 = statistics.mean(sorted(margins)[:tail_count]) if margins else 0.0
    disaster_rate = sum(value <= -20000 for value in margins) / len(margins) if margins else 1.0
    mean_margin = statistics.mean(row["game_margin"] for row in rows) if rows else 0.0
    timings = [value for row in rows for value in row["inference_ms"]]
    failures = sum(bool(row["status_failure"]) for row in rows)
    candidate_floor = {
        str(seat): sum(row["candidate_reward"] == 2999 for row in rows if row["candidate_seat"] == seat)
        for seat in (0, 1)
    }
    control_floor = {
        str(seat): sum(row["control_reward"] == 2999 for row in rows if 1 - row["candidate_seat"] == seat)
        for seat in (0, 1)
    }
    complete = len(rows) == 64 and clusters["n"] == 32 and all(row["games"] == 2 for row in clusters["rows"])
    health = complete and failures == 0 and not any(candidate_floor.values()) and not any(control_floor.values())
    if clusters["ci_low"] > 0.5 and mean_margin > 0:
        verdict = "STRICTLY_BETTER"
    elif clusters["ci_high"] >= 0.5 and mean_margin >= 0:
        verdict = "NON_WORSE"
    else:
        verdict = "WORSE"
    risk_pass = cvar10 >= -15000 and disaster_rate <= 0.05
    turns = sum(row["candidate_turns"] for row in rows)
    triggers = sum(row["intent_triggers"] for row in rows)
    changes = sum(row["action_changes"] for row in rows)
    return {
        "required_verdict": REQUIRED[label], "verdict": verdict,
        "verdict_pass": verdict == REQUIRED[label] or (REQUIRED[label] == "NON_WORSE" and verdict == "STRICTLY_BETTER"),
        "games": len(rows), "clusters": clusters["n"],
        "wins": clusters["wins"], "draws": clusters["draws"], "losses": clusters["losses"],
        "paired_score": clusters["paired_score"], "ci_low": clusters["ci_low"], "ci_high": clusters["ci_high"],
        "mean_game_margin": mean_margin, "cluster_margin_cvar10": cvar10,
        "disaster_rate": disaster_rate, "risk_pass": risk_pass,
        "health_pass": health, "status_failures": failures,
        "candidate_2999_by_seat": candidate_floor, "control_2999_by_seat": control_floor,
        "fallback_coverage": 1.0 - triggers / turns if turns else 1.0,
        "action_change_rate": changes / turns if turns and label == "production" else None,
        "inference_ms": {"p50": _quantile(timings, 0.50), "p95": _quantile(timings, 0.95), "p99": _quantile(timings, 0.99)},
        "worker_rss_mib_max": max((row["rss_mib"] for row in rows if row.get("rss_mib") is not None), default=None),
        "cluster_rows": clusters["rows"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--checkpoint-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--production", default=os.path.join(ROOT, "main.py"))
    parser.add_argument("--incumbent", required=True)
    parser.add_argument("--repaired-yarn14", required=True)
    parser.add_argument("--controls", default="production,incumbent,repaired_yarn14")
    parser.add_argument("--smoke-seed", type=int)
    parser.add_argument("--allow-fail", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        raise SystemExit("workers must be in [1, 16]")
    labels = tuple(value.strip() for value in args.controls.split(",") if value.strip())
    if not labels or any(label not in SEEDS for label in labels):
        raise SystemExit("controls must be a subset of production,incumbent,repaired_yarn14")
    if args.smoke_seed is not None and len(labels) != 1:
        raise SystemExit("smoke-seed requires exactly one control")
    seed_map = {
        label: ((args.smoke_seed,) if args.smoke_seed is not None else SEEDS[label])
        for label in labels
    }
    controls = {
        "production": os.path.abspath(args.production),
        "incumbent": os.path.abspath(args.incumbent),
        "repaired_yarn14": os.path.abspath(args.repaired_yarn14),
    }
    if _sha256(controls["repaired_yarn14"]) != "21cbdfaa14332d0f99605487f15d55118c70cce88c8e2ec4334f34c02ec0c9dd":
        raise SystemExit("repaired yarn14 main hash mismatch")
    artifact_json = os.path.join(ROOT, "src", "agent", "experiments", "results", "conservative_intent_policy_distill", "student_artifact.json")
    if _sha256(artifact_json) != STUDENT_ARTIFACT_SHA256:
        raise SystemExit("student artifact hash mismatch")
    student_ram_mib = _deep_size(conservative_intent_artifact.ARTIFACT) / (1024 * 1024)
    control_context = {
        label: {"main": path, "main_sha256": _sha256(path), "tree_sha256": _tree_hash(path), "seeds": list(seed_map[label])}
        for label, path in controls.items() if label in labels
    }
    code_paths = [
        os.path.abspath(__file__), os.path.join(ROOT, "src", "agent", "conservative_intent_policy.py"),
        os.path.join(ROOT, "src", "agent", "conservative_intent_artifact.py"), os.path.join(ROOT, "src", "agent", "policy.py"),
    ]
    context = {
        "card": CARD_ID, "prereg_sha256": PREREG_SHA256,
        "student_artifact_sha256": _sha256(artifact_json),
        "student_code_sha256": {os.path.relpath(path, ROOT): _sha256(path) for path in code_paths},
        "controls": control_context, "smoke_only": args.smoke_seed is not None,
    }
    run_key = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()
    rows, jobs = [], []
    for label in labels:
        for seed in seed_map[label]:
            for seat in (0, 1):
                checkpoint = os.path.join(args.checkpoint_dir, "%s-%s-seat%s.json" % (label, seed, seat))
                if os.path.exists(checkpoint):
                    with open(checkpoint, encoding="utf-8") as handle:
                        row = json.load(handle)
                    if row.get("run_key") != run_key:
                        raise SystemExit("checkpoint run-key mismatch: " + checkpoint)
                    rows.append(row)
                else:
                    jobs.append(((label, controls[label], seed, seat, run_key, controls["production"]), checkpoint))
    started = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_job, job): checkpoint for job, checkpoint in jobs}
        for completed, future in enumerate(as_completed(futures), 1):
            row = future.result()
            _atomic_json(futures[future], row)
            rows.append(row)
            elapsed = time.time() - started
            eta = elapsed / completed * (len(jobs) - completed)
            print("completed control=%s seed=%s seat=%s elapsed=%.1fs eta=%.1fs rss=%.1fMiB" % (
                row["control"], row["seed"], row["candidate_seat"], elapsed, eta, _rss_mib() or 0), flush=True)
    rows.sort(key=lambda row: (row["control"], row["seed"], row["candidate_seat"]))
    summaries = {label: _summarize(label, [row for row in rows if row["control"] == label]) for label in labels}
    production = summaries.get("production", {})
    behavior_pass = (
        "production" not in labels
        or production.get("action_change_rate", 0) >= 0.05
        and production.get("fallback_coverage", 1) <= 0.80
    )
    p99 = max((summary["inference_ms"]["p99"] for summary in summaries.values()), default=0.0)
    performance_pass = p99 <= 5.0 and student_ram_mib <= 16.0
    overall_pass = (
        args.smoke_seed is None and len(labels) == 3
        and all(summary["verdict_pass"] and summary["risk_pass"] and summary["health_pass"] for summary in summaries.values())
        and behavior_pass and performance_pass
    )
    report = {
        "kind": "conservative_intent_eval_confirm", "context": context, "run_key": run_key,
        "summaries": summaries,
        "budgets": {"student_deep_size_mib": student_ram_mib, "inference_p99_ms_max": p99, "behavior_pass": behavior_pass, "performance_pass": performance_pass},
        "overall": "EVAL_01_PASS" if overall_pass else "EVAL_01_FAIL",
        "games": rows,
    }
    _atomic_json(args.out, report)
    print(json.dumps({"overall": report["overall"], "summaries": summaries, "budgets": report["budgets"]}, sort_keys=True))
    return 0 if overall_pass or args.allow_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
