#!/usr/bin/env python3
"""Parallel, resumable closed-loop gate for the conservative intent student."""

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
from src.agent import conservative_intent_policy as intent_policy  # noqa: E402
from src.agent import strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.obs_codec import encode_observation, terminal_rewards  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, seed_cluster_summary  # noqa: E402


CARD_ID = "CONSERVATIVE-INTENT-POLICY-DISTILL-001"
PREREG_SHA256 = "47bee33b56b1923c730910db481e8ed0b38bb9f09e1192de0189dedda9a14a60"
SPLITS = {
    "train": tuple(range(23200, 23216)),
    "validation": tuple(range(23216, 23232)),
    "holdout": tuple(range(23232, 23248)),
}
ALLOWED_STATUS = ("DONE", "ACTIVE", "INACTIVE")


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _atomic_json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temporary = path + ".tmp-%s" % os.getpid()
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)


def _rss_mib():
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = Counters()
            counters.cb = ctypes.sizeof(counters)
            get_process = ctypes.windll.kernel32.GetCurrentProcess
            get_process.restype = ctypes.c_void_p
            get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
            get_memory.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), wintypes.DWORD]
            get_memory.restype = wintypes.BOOL
            handle = get_process()
            if get_memory(
                handle, ctypes.byref(counters), counters.cb
            ):
                return counters.WorkingSetSize / (1024 * 1024)
        import resource
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return usage / (1024 if sys.platform != "darwin" else 1024 * 1024)
    except Exception:
        return None


def _copy_action(action):
    if not isinstance(action, dict):
        return {"farmer": ["PASS"], "hands": [], "market": []}
    return {
        "farmer": list(action.get("farmer") or ["PASS"]),
        "hands": [list(row) if isinstance(row, (list, tuple)) else row for row in (action.get("hands") or [])],
        "market": [list(row) if isinstance(row, (list, tuple)) else row for row in (action.get("market") or [])],
    }


def _candidate(observation, configuration):
    with strategy.temporary_overrides(
        layers={strategy.L_CONSERVATIVE_INTENT_POLICY: True}
    ):
        return BASE_AGENT(observation, configuration)


def _run_job(job):
    seed, candidate_seat, run_key, shadow_path = job
    started = time.time()
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    strategy.reset_cache()
    shadow = IsolatedFileAgent(shadow_path)
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    changed = triggers = candidate_turns = 0
    seat_days = {}
    inference_ms = []
    try:
        while not env.done:
            observations = [encode_observation(env.state[index].observation) for index in (0, 1)]
            observations[0]["player"] = 0
            observations[1]["player"] = 1
            actions = []
            for seat, observation in enumerate(observations):
                if seat != candidate_seat:
                    actions.append(_copy_action(BASE_AGENT(observation, env.configuration)))
                    continue
                before = time.perf_counter()
                predicted = intent_policy.predict(observation)
                inference_ms.append((time.perf_counter() - before) * 1000.0)
                candidate_action = _copy_action(_candidate(observation, env.configuration))
                shadow_action = _copy_action(shadow(observation, env.configuration))
                candidate_turns += 1
                changed += candidate_action != shadow_action
                triggers += predicted != intent_policy.PRODUCTION
                day = int(observation.get("day", 0) or 0)
                bucket = seat_days.setdefault(str(day), {"turns": 0, "triggers": 0, "changes": 0})
                bucket["turns"] += 1
                bucket["triggers"] += predicted != intent_policy.PRODUCTION
                bucket["changes"] += candidate_action != shadow_action
                actions.append(candidate_action)
            env.step(actions)
        rewards = terminal_rewards(env)
        statuses = [str(env.state[index].status) for index in (0, 1)]
        return {
            "run_key": run_key,
            "seed": int(seed),
            "candidate_seat": int(candidate_seat),
            "candidate_reward": float(rewards[candidate_seat]),
            "control_reward": float(rewards[1 - candidate_seat]),
            "game_margin": float(rewards[candidate_seat]) - float(rewards[1 - candidate_seat]),
            "candidate_status": statuses[candidate_seat],
            "control_status": statuses[1 - candidate_seat],
            "status_failure": any(status not in ALLOWED_STATUS for status in statuses),
            "candidate_turns": candidate_turns,
            "intent_triggers": triggers,
            "action_changes": changed,
            "fallback_coverage": 1.0 - triggers / candidate_turns if candidate_turns else 1.0,
            "action_change_rate": changed / candidate_turns if candidate_turns else 0.0,
            "seat_day": seat_days,
            "inference_ms": inference_ms,
            "elapsed_seconds": time.time() - started,
            "rss_mib": _rss_mib(),
        }
    finally:
        shadow.close()


def _quantile(values, probability):
    values = sorted(float(value) for value in values)
    if not values:
        return 0.0
    position = (len(values) - 1) * probability
    low, high = int(math.floor(position)), int(math.ceil(position))
    if low == high:
        return values[low]
    return values[low] + (values[high] - values[low]) * (position - low)


def _summarize(rows):
    clusters = seed_cluster_summary([
        (row["seed"], row["candidate_reward"], row["control_reward"], row["candidate_status"])
        for row in rows
    ])
    turns = sum(row["candidate_turns"] for row in rows)
    timings = [value for row in rows for value in row["inference_ms"]]
    status_failures = sum(bool(row["status_failure"]) for row in rows)
    action_change_rate = sum(row["action_changes"] for row in rows) / turns if turns else 0.0
    fallback = 1.0 - sum(row["intent_triggers"] for row in rows) / turns if turns else 1.0
    mean_margin = statistics.mean(row["game_margin"] for row in rows) if rows else 0.0
    seat_floor = {
        str(seat): sum(row["candidate_reward"] == 2999 for row in rows if row["candidate_seat"] == seat)
        for seat in (0, 1)
    }
    health = status_failures == 0 and all(value == 0 for value in seat_floor.values())
    passed = (
        len(rows) == 32 and clusters["ci_low"] > 0.5 and mean_margin > 0
        and health and action_change_rate >= 0.05 and fallback <= 0.80
        and _quantile(timings, 0.99) <= 5.0
    )
    return {
        "verdict": "STRICTLY_BETTER" if passed else "FAIL_TRAIN_GATE",
        "games": len(rows), "mean_game_margin": mean_margin,
        "paired_score": clusters["paired_score"], "ci_low": clusters["ci_low"], "ci_high": clusters["ci_high"],
        "cluster_rows": clusters["rows"], "status_failures": status_failures,
        "action_change_rate": action_change_rate, "fallback_coverage": fallback,
        "candidate_2999_by_seat": seat_floor, "seat_health": health,
        "worker_rss_mib_max": max(
            (float(row["rss_mib"]) for row in rows if row.get("rss_mib") is not None),
            default=None,
        ),
        "inference_ms": {"p50": _quantile(timings, 0.50), "p95": _quantile(timings, 0.95), "p99": _quantile(timings, 0.99)},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=sorted(SPLITS), required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--checkpoint-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seeds", default="")
    parser.add_argument("--allow-fail", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        raise SystemExit("workers must be in [1, 16]")
    allowed = SPLITS[args.split]
    seeds = tuple(int(value) for value in args.seeds.split(",") if value) if args.seeds else allowed
    if any(seed not in allowed for seed in seeds):
        raise SystemExit("requested seed is outside the preregistered split")
    artifact_path = os.path.join(ROOT, "src", "agent", "conservative_intent_artifact.py")
    code_paths = [
        artifact_path, os.path.join(ROOT, "src", "agent", "conservative_intent_policy.py"),
        os.path.abspath(__file__), os.path.join(ROOT, "src", "agent", "policy.py"),
    ]
    context = {
        "card": CARD_ID, "prereg_sha256": PREREG_SHA256, "split": args.split,
        "seeds": list(seeds), "artifact_sha256": _sha256(artifact_path),
        "code_sha256": {os.path.relpath(path, ROOT): _sha256(path) for path in code_paths},
        "control": "same source tree with repository-default conservative_intent_policy=OFF",
    }
    run_key = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()
    jobs, rows = [], []
    for seed in seeds:
        for seat in (0, 1):
            path = os.path.join(args.checkpoint_dir, "%s-seat%s.json" % (seed, seat))
            if os.path.exists(path):
                with open(path, encoding="utf-8") as handle:
                    cached = json.load(handle)
                if cached.get("run_key") != run_key:
                    raise SystemExit("checkpoint run-key mismatch: " + path)
                rows.append(cached)
            else:
                jobs.append(((seed, seat, run_key, os.path.join(ROOT, "main.py")), path))
    started = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_job, job): path for job, path in jobs}
        done = 0
        for future in as_completed(futures):
            row = future.result()
            _atomic_json(futures[future], row)
            rows.append(row)
            done += 1
            elapsed = time.time() - started
            eta = elapsed / done * (len(jobs) - done) if done else 0
            print("completed seed=%s seat=%s elapsed=%.1fs eta=%.1fs rss=%.1fMiB" % (
                row["seed"], row["candidate_seat"], elapsed, eta, _rss_mib() or 0), flush=True)
    rows.sort(key=lambda row: (row["seed"], row["candidate_seat"]))
    summary = _summarize(rows)
    report = {"kind": "conservative_intent_student_gate", "context": context, "run_key": run_key, "summary": summary, "games": rows}
    _atomic_json(args.out, report)
    print(json.dumps(summary, sort_keys=True))
    return 0 if summary["verdict"] == "STRICTLY_BETTER" or args.allow_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
