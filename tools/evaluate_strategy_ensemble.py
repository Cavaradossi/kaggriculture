#!/usr/bin/env python3
"""Parallel closed-loop gates for the frozen ensemble-intent student."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import math
import os
import statistics
import sys
import time
from contextlib import contextmanager


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as BASE_AGENT  # noqa: E402
from src.agent import conservative_intent_policy as intent_policy  # noqa: E402
from src.agent import strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from src.agent.safety_layer import sanitize  # noqa: E402
from src.agent.state_parser import GameState  # noqa: E402
from tools.obs_codec import encode_observation, terminal_rewards  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, seed_cluster_summary  # noqa: E402


CARD_ID = "STRATEGY-ENSEMBLE-DISTILL-001"
PREREG_SHA256 = "d5318732df216dbcf8504f6b583e6e880a7aaaf9d2ec018eca78849ba71d2111"
MODEL = intent_policy.DEFAULT_ARTIFACT.get("primary")
VARIANTS = (
    "control_repaired_yarn14",
    "conservative_intent",
    "per_intent_calibrated",
    "crop_capacity",
    "full_state_gated_ensemble",
)
SPLITS = {
    "closed_loop_train": tuple(range(24100, 24132)),
    "validation": tuple(range(24132, 24164)),
    "holdout": tuple(range(24164, 24196)),
    "eval_reserve": tuple(range(24196, 24228)),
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


def _load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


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
            get_memory.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(Counters), wintypes.DWORD
            ]
            get_memory.restype = wintypes.BOOL
            if get_memory(get_process(), ctypes.byref(counters), counters.cb):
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
        "hands": [
            list(row) if isinstance(row, (list, tuple)) else row
            for row in (action.get("hands") or [])
        ],
        "market": [
            list(row) if isinstance(row, (list, tuple)) else row
            for row in (action.get("market") or [])
        ],
    }


def _schema_valid(action):
    return (
        isinstance(action, dict)
        and isinstance(action.get("farmer"), list)
        and isinstance(action.get("hands"), list)
        and isinstance(action.get("market"), list)
    )


def _action_valid(action, observation):
    if not _schema_valid(action):
        return False
    copied = _copy_action(action)
    return sanitize(copied, GameState(observation)) == copied


def _feature_gate(features):
    return (
        9 <= int(features.get("day", 0)) <= 18
        and float(features.get("self_cash", 0)) >= 1900
        and int(features.get("self_animal_total", 0)) >= 8
        and int(features.get("self_crop_total", 0)) >= 32
        and int(features.get("self_paid_land", 0)) < 2
    )


def _selected_intent(observation):
    details = intent_policy.predict_details(observation, model_name=MODEL)
    return details.get("intent", intent_policy.PRODUCTION), details


@contextmanager
def _arm_context(variant, observation):
    """Apply one proposal arm without voting on raw stateful actions."""
    intent = intent_policy.PRODUCTION
    details = {}
    if variant in ("conservative_intent", "per_intent_calibrated",
                   "full_state_gated_ensemble"):
        intent, details = _selected_intent(observation)
    if variant == "full_state_gated_ensemble" and intent == intent_policy.PRODUCTION:
        intent = "crop_capacity" if _feature_gate(details.get("features", {})) else intent
    if variant == "crop_capacity":
        intent = "crop_capacity"
    if intent == "crop_capacity":
        with strategy.temporary_overrides(
            layers={strategy.L_OPTION_CONSUMER: True},
            params_by_layer={},
        ):
            yield "crop_capacity", details
        return
    if variant in ("conservative_intent", "per_intent_calibrated") or (
        variant == "full_state_gated_ensemble"
        and intent != intent_policy.PRODUCTION
    ):
        with strategy.temporary_overrides(
            layers={strategy.L_CONSERVATIVE_INTENT_POLICY: True},
            params_by_layer={},
        ):
            yield "conservative_intent", details
        return
    yield intent_policy.PRODUCTION, details


def _candidate(observation, configuration, variant, agent_fn):
    with _arm_context(variant, observation) as (intent, details):
        action = agent_fn(observation, configuration)
        return action, intent, details


def _run_job(job):
    variant, seed, candidate_seat, run_key, shadow_path = job
    started = time.time()
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    strategy.reset_cache()
    shadow = IsolatedFileAgent(shadow_path)
    control_agent = (
        IsolatedFileAgent(shadow_path)
        if variant == "control_repaired_yarn14" else None
    )
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    changed = triggers = candidate_turns = 0
    schema_failures = illegal_actions = 0
    seat_days = {}
    intent_counts = {}
    inference_ms = []
    diagnostic_day = -1
    effective = intent_policy.PRODUCTION
    try:
        while not env.done:
            observations = [
                encode_observation(env.state[index].observation)
                for index in (0, 1)
            ]
            observations[0]["player"] = 0
            observations[1]["player"] = 1
            actions = []
            for seat, observation in enumerate(observations):
                if seat != candidate_seat:
                    raw_control = shadow(observation, env.configuration)
                    schema_failures += not _schema_valid(raw_control)
                    illegal_actions += not _action_valid(raw_control, observation)
                    actions.append(_copy_action(raw_control))
                    continue
                day = int(observation.get("day", 0) or 0)
                diagnostic_day = day
                before = time.perf_counter()
                candidate_fn = control_agent or BASE_AGENT
                raw_candidate, effective, details = _candidate(
                    observation, env.configuration, variant, candidate_fn
                )
                inference_ms.append((time.perf_counter() - before) * 1000.0)
                raw_shadow = BASE_AGENT(observation, env.configuration)
                schema_failures += not _schema_valid(raw_candidate)
                schema_failures += not _schema_valid(raw_shadow)
                illegal_actions += not _action_valid(raw_candidate, observation)
                illegal_actions += not _action_valid(raw_shadow, observation)
                candidate_action = _copy_action(raw_candidate)
                shadow_action = _copy_action(raw_shadow)
                action_changed = candidate_action != shadow_action
                candidate_turns += 1
                changed += action_changed
                triggers += effective != intent_policy.PRODUCTION
                counts = intent_counts.setdefault(
                    effective, {"turns": 0, "action_changes": 0}
                )
                counts["turns"] += 1
                counts["action_changes"] += action_changed
                bucket = seat_days.setdefault(
                    str(day), {"turns": 0, "triggers": 0, "changes": 0}
                )
                bucket["turns"] += 1
                bucket["triggers"] += effective != intent_policy.PRODUCTION
                bucket["changes"] += action_changed
                actions.append(candidate_action)
            env.step(actions)
        rewards = terminal_rewards(env)
        statuses = [str(env.state[index].status) for index in (0, 1)]
        return {
            "run_key": run_key,
            "variant": variant,
            "seed": int(seed),
            "candidate_seat": int(candidate_seat),
            "candidate_reward": float(rewards[candidate_seat]),
            "control_reward": float(rewards[1 - candidate_seat]),
            "game_margin": (
                float(rewards[candidate_seat]) - float(rewards[1 - candidate_seat])
            ),
            "candidate_status": statuses[candidate_seat],
            "control_status": statuses[1 - candidate_seat],
            "status_failure": any(
                status not in ALLOWED_STATUS for status in statuses
            ),
            "schema_failures": schema_failures,
            "illegal_actions": illegal_actions,
            "candidate_turns": candidate_turns,
            "intent_triggers": triggers,
            "action_changes": changed,
            "seat_day": seat_days,
            "intent_counts": intent_counts,
            "inference_ms": inference_ms,
            "elapsed_seconds": time.time() - started,
            "rss_mib": _rss_mib(),
        }
    finally:
        if control_agent is not None:
            control_agent.close()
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


def _summarize(rows, expected_clusters):
    clusters = seed_cluster_summary([
        (row["seed"], row["candidate_reward"], row["control_reward"],
         row["candidate_status"])
        for row in rows
    ])
    turns = sum(row["candidate_turns"] for row in rows)
    timings = [value for row in rows for value in row["inference_ms"]]
    status_failures = sum(bool(row["status_failure"]) for row in rows)
    schema_failures = sum(int(row.get("schema_failures", 0)) for row in rows)
    illegal_actions = sum(int(row.get("illegal_actions", 0)) for row in rows)
    action_change_rate = (
        sum(row["action_changes"] for row in rows) / turns if turns else 0.0
    )
    fallback = (
        1.0 - sum(row["intent_triggers"] for row in rows) / turns
        if turns else 1.0
    )
    mean_margin = statistics.mean(
        row["game_margin"] for row in rows
    ) if rows else 0.0
    candidate_floor = {
        str(seat): sum(
            row["candidate_reward"] <= 3000
            for row in rows if row["candidate_seat"] == seat
        ) for seat in (0, 1)
    }
    control_floor = {
        str(seat): sum(
            row["control_reward"] <= 3000
            for row in rows if 1 - row["candidate_seat"] == seat
        ) for seat in (0, 1)
    }
    complete = (
        len(rows) == expected_clusters * 2
        and clusters["n"] == expected_clusters
        and all(row["games"] == 2 for row in clusters["rows"])
    )
    health = (
        complete and status_failures == 0 and schema_failures == 0
        and illegal_actions == 0
        and not any(candidate_floor.values()) and not any(control_floor.values())
    )
    passed = (
        clusters["ci_low"] > 0.5 and mean_margin > 0 and health
        and action_change_rate >= 0.01 and fallback <= 0.95
        and _quantile(timings, 0.99) <= 5.0
    )
    verdict = "STRICTLY_BETTER" if passed else "FAIL_STRICT_GATE"
    intent_counts = {}
    for row in rows:
        for name, counts in row.get("intent_counts", {}).items():
            target = intent_counts.setdefault(
                name, {"turns": 0, "action_changes": 0}
            )
            target["turns"] += int(counts.get("turns", 0))
            target["action_changes"] += int(counts.get("action_changes", 0))
    return {
        "verdict": verdict,
        "games": len(rows),
        "mean_game_margin": mean_margin,
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "cluster_rows": clusters["rows"],
        "status_failures": status_failures,
        "schema_failures": schema_failures,
        "illegal_actions": illegal_actions,
        "action_change_rate": action_change_rate,
        "fallback_coverage": fallback,
        "candidate_floor_by_seat": candidate_floor,
        "control_floor_by_seat": control_floor,
        "seat_health": health,
        "intent_counts": intent_counts,
        "worker_rss_mib_max": max(
            (float(row["rss_mib"]) for row in rows if row.get("rss_mib") is not None),
            default=None,
        ),
        "inference_ms": {
            "p50": _quantile(timings, 0.50),
            "p95": _quantile(timings, 0.95),
            "p99": _quantile(timings, 0.99),
        },
    }


def _validate_prior(path, expected_stage, artifact_sha256):
    payload = _load_json(path)
    if payload.get("stage") != expected_stage:
        raise SystemExit("prior gate stage mismatch")
    if payload.get("verdict") != "STRICTLY_BETTER":
        raise SystemExit("prior gate did not pass")
    if payload.get("context", {}).get("artifact_sha256") != artifact_sha256:
        raise SystemExit("prior gate artifact mismatch")
    return _sha256(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=sorted(SPLITS), required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--checkpoint-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--yarn14", required=True)
    parser.add_argument("--seeds", default="")
    parser.add_argument("--prior-gate")
    parser.add_argument("--allow-fail", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        raise SystemExit("workers must be in [1, 16]")
    allowed_seeds = SPLITS[args.stage]
    seeds = (
        tuple(int(value) for value in args.seeds.split(",") if value)
        if args.seeds else allowed_seeds
    )
    if not seeds or any(seed not in allowed_seeds for seed in seeds):
        raise SystemExit("requested seed is outside the preregistered split")

    if not MODEL:
        raise SystemExit("offline model selection did not freeze a primary model")
    variants = VARIANTS

    artifact_path = os.path.join(
        ROOT, "src", "agent", "conservative_intent_artifact.py"
    )
    code_paths = [
        artifact_path,
        os.path.join(ROOT, "src", "agent", "conservative_intent_policy.py"),
        os.path.abspath(__file__),
        os.path.join(ROOT, "src", "agent", "policy.py"),
        os.path.join(ROOT, "src", "agent", "strategy.py"),
        os.path.join(ROOT, "src", "agent", "params", "strategy.json"),
        os.path.join(ROOT, "main.py"),
    ]
    artifact_sha256 = _sha256(artifact_path)
    prior_sha256 = None
    expected_prior = {
        "validation": "closed_loop_train",
        "holdout": "validation",
    }.get(args.stage)
    if expected_prior:
        if not args.prior_gate:
            raise SystemExit("this stage requires --prior-gate")
        prior_sha256 = _validate_prior(
            args.prior_gate, expected_prior, artifact_sha256
        )
    context = {
        "card": CARD_ID,
        "prereg_sha256": PREREG_SHA256,
        "stage": args.stage,
        "seeds": list(seeds),
        "variants": list(variants),
        "yarn14": os.path.abspath(args.yarn14),
        "yarn14_sha256": _sha256(args.yarn14),
        "artifact_sha256": artifact_sha256,
        "code_sha256": {
            os.path.relpath(path, ROOT): _sha256(path) for path in code_paths
        },
        "prior_gate_sha256": prior_sha256,
        "control": (
            "control_repaired_yarn14 runs the isolated repaired-yarn14 artifact "
            "against an independent instance of the same artifact; other arms "
            "run local BASE_AGENT proposals against repaired-yarn14"
        ),
    }
    run_key = hashlib.sha256(
        json.dumps(context, sort_keys=True).encode()
    ).hexdigest()
    jobs, rows = [], []
    for variant in variants:
        for seed in seeds:
            for seat in (0, 1):
                path = os.path.join(
                    args.checkpoint_dir,
                    "%s-%s-seat%s.json" % (variant, seed, seat),
                )
                if os.path.exists(path):
                    cached = _load_json(path)
                    if cached.get("run_key") != run_key:
                        raise SystemExit("checkpoint run-key mismatch: " + path)
                    rows.append(cached)
                else:
                    jobs.append((
                        (variant, seed, seat, run_key,
                         os.path.abspath(args.yarn14)),
                        path,
                    ))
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
            print(
                "completed stage=%s variant=%s seed=%s seat=%s "
                "elapsed=%.1fs eta=%.1fs rss=%.1fMiB" % (
                    args.stage, row["variant"], row["seed"],
                    row["candidate_seat"], elapsed, eta, _rss_mib() or 0,
                ),
                flush=True,
            )
    rows.sort(key=lambda row: (
        row["variant"], row["seed"], row["candidate_seat"]
    ))
    summaries = {
        variant: _summarize(
            [row for row in rows if row["variant"] == variant],
            expected_clusters=len(seeds),
        ) for variant in variants
    }
    formal = seeds == allowed_seeds
    eligible = None
    verdict = summaries[MODEL]["verdict"] if formal else "SMOKE_ONLY"
    report = {
        "kind": "strategy_ensemble_student_gate",
        "stage": args.stage,
        "formal": formal,
        "context": context,
        "run_key": run_key,
        "verdict": verdict,
        "eligible_intents": eligible,
        "summaries": summaries,
        "games": rows,
    }
    _atomic_json(args.out, report)
    print(json.dumps({
        "stage": args.stage,
        "verdict": verdict,
        "eligible_intents": eligible,
        "summaries": summaries,
    }, sort_keys=True))
    passed = (
        verdict in ("SMOKE_ONLY", "STRICTLY_BETTER")
    )
    return 0 if passed or args.allow_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
