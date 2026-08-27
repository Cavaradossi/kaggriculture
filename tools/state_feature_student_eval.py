#!/usr/bin/env python3
"""Parallel mirrored-seat closed-loop gates for the high-capacity student."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import importlib.metadata
import inspect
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
from kaggle_environments.envs.kaggriculture import kaggriculture as engine_module  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from src.agent.safety_layer import sanitize  # noqa: E402
from src.agent.state_parser import GameState  # noqa: E402
from src.agent.state_feature_student import PRODUCTION, predict_details  # noqa: E402
from tools.day_boundary_compiler import _intent_by_name, act_with_intent  # noqa: E402
from tools.obs_codec import encode_observation, terminal_rewards  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, seed_cluster_summary  # noqa: E402

CARD_ID = "HIGH-CAPACITY-STATE-DISTILL-002"
MODELS = ("structured_table", "shallow_cart")
SPLITS = {
    "development": tuple(range(26990, 26994)),
    "train": tuple(range(27000, 27032)),
    "validation": tuple(range(27032, 27064)),
    "holdout": tuple(range(27064, 27096)),
    "eval_reserve": tuple(range(27096, 27128)),
}
ALLOWED_STATUS = ("DONE", "ACTIVE", "INACTIVE")


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _agent_tree_sha256(entry_path):
    base = os.path.dirname(os.path.abspath(entry_path))
    digest = hashlib.sha256()
    paths = [os.path.abspath(entry_path)]
    agent_root = os.path.join(base, "src", "agent")
    if os.path.isdir(agent_root):
        for directory, names, files in os.walk(agent_root):
            names[:] = sorted(
                name for name in names
                if name not in ("__pycache__", "experiments")
            )
            paths.extend(
                os.path.join(directory, name) for name in files
                if name.endswith((".py", ".json"))
            )
    for path in sorted(set(paths)):
        relative = os.path.relpath(path, base).replace(os.sep, "/")
        digest.update(relative.encode())
        digest.update(b"\0")
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
    return digest.hexdigest()


def _load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _validate_engine_pin(prereg):
    expected = prereg.get("engine") or {}
    version = importlib.metadata.version("kaggle-environments")
    source_hash = _sha256(inspect.getfile(engine_module))
    if expected.get("package") != "kaggle-environments==%s" % version:
        raise SystemExit("engine package version mismatch")
    if expected.get("kaggriculture_py_sha256") != source_hash:
        raise SystemExit("engine source hash mismatch")
    return version, source_hash


def _load_checkpoint(path, run_key):
    cached = _load(path)
    if cached.get("run_key") != run_key:
        raise SystemExit("checkpoint run-key mismatch: " + path)
    return cached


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
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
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
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            get_current_process = kernel32.GetCurrentProcess
            get_current_process.restype = wintypes.HANDLE
            get_process_memory_info = psapi.GetProcessMemoryInfo
            get_process_memory_info.argtypes = [
                wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD
            ]
            get_process_memory_info.restype = wintypes.BOOL
            process = get_current_process()
            if get_process_memory_info(process, ctypes.byref(counters), counters.cb):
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
        "hands": [list(value) if isinstance(value, (list, tuple)) else value
                  for value in (action.get("hands") or [])],
        "market": [list(value) if isinstance(value, (list, tuple)) else value
                   for value in (action.get("market") or [])],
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


def _run_job(job):
    (model_name, opponent_label, opponent_path, artifact_path, seed,
     candidate_seat, run_key) = job
    started = time.time()
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    artifact = _load(artifact_path)
    opponent = IsolatedFileAgent(opponent_path)
    shadow = IsolatedFileAgent(os.path.join(ROOT, "main.py"))
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    effective_option = PRODUCTION
    inference_ms = []
    turns = triggers = changes = fallback = 0
    schema_failures = illegal_actions = 0
    seat_day = {}
    option_counts = {}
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
                    raw = opponent(observation, env.configuration)
                    schema_failures += not _schema_valid(raw)
                    illegal_actions += not _action_valid(raw, observation)
                    actions.append(_copy_action(raw))
                    continue
                day = int(observation.get("day", 0) or 0)
                hour = int(observation.get("hour", 0) or 0)
                if hour == 0:
                    before = time.perf_counter()
                    details = predict_details(observation, artifact, model_name)
                    inference_ms.append((time.perf_counter() - before) * 1000.0)
                    effective_option = details["option"]
                try:
                    intent = _intent_by_name(effective_option)
                except ValueError:
                    intent = _intent_by_name(PRODUCTION)
                    effective_option = PRODUCTION
                raw_candidate = act_with_intent(
                    observation, env.configuration, intent, player=seat
                )
                raw_shadow = shadow(observation, env.configuration)
                schema_failures += not _schema_valid(raw_candidate)
                schema_failures += not _schema_valid(raw_shadow)
                illegal_actions += not _action_valid(raw_candidate, observation)
                illegal_actions += not _action_valid(raw_shadow, observation)
                candidate_action = _copy_action(raw_candidate)
                shadow_action = _copy_action(raw_shadow)
                changed = candidate_action != shadow_action
                turns += 1
                triggers += effective_option != PRODUCTION
                changes += changed
                fallback += effective_option == PRODUCTION
                bucket = seat_day.setdefault(
                    str(day), {"turns": 0, "triggers": 0, "changes": 0}
                )
                bucket["turns"] += 1
                bucket["triggers"] += effective_option != PRODUCTION
                bucket["changes"] += changed
                counts = option_counts.setdefault(
                    effective_option, {"turns": 0, "changes": 0}
                )
                counts["turns"] += 1
                counts["changes"] += changed
                actions.append(candidate_action)
            env.step(actions)
        rewards = terminal_rewards(env)
        statuses = [str(env.state[index].status) for index in (0, 1)]
        return {
            "run_key": run_key,
            "model": model_name,
            "opponent": opponent_label,
            "seed": int(seed),
            "candidate_seat": int(candidate_seat),
            "candidate_reward": float(rewards[candidate_seat]),
            "opponent_reward": float(rewards[1 - candidate_seat]),
            "game_margin": float(rewards[candidate_seat]) - float(rewards[1 - candidate_seat]),
            "candidate_status": statuses[candidate_seat],
            "opponent_status": statuses[1 - candidate_seat],
            "status_failure": any(status not in ALLOWED_STATUS for status in statuses),
            "schema_failures": schema_failures,
            "illegal_actions": illegal_actions,
            "turns": turns,
            "triggers": triggers,
            "changes": changes,
            "fallback": fallback,
            "seat_day": seat_day,
            "option_counts": option_counts,
            "inference_ms": inference_ms,
            "elapsed_seconds": time.time() - started,
            "rss_mib": _rss_mib(),
        }
    finally:
        shadow.close()
        opponent.close()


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
        (row["seed"], row["candidate_reward"], row["opponent_reward"],
         row["candidate_status"])
        for row in rows
    ])
    turns = sum(row["turns"] for row in rows)
    timings = [value for row in rows for value in row["inference_ms"]]
    margins = [row["game_margin"] for row in rows]
    complete = (
        len(rows) == expected_clusters * 2
        and clusters["n"] == expected_clusters
        and all(row["games"] == 2 for row in clusters["rows"])
    )
    candidate_floor = {
        str(seat): sum(row["candidate_reward"] <= 3000 for row in rows
                       if row["candidate_seat"] == seat)
        for seat in (0, 1)
    }
    opponent_floor = {
        str(seat): sum(row["opponent_reward"] <= 3000 for row in rows
                       if 1 - row["candidate_seat"] == seat)
        for seat in (0, 1)
    }
    status_failures = sum(bool(row["status_failure"]) for row in rows)
    schema_failures = sum(int(row["schema_failures"]) for row in rows)
    illegal_actions = sum(int(row["illegal_actions"]) for row in rows)
    health = (
        complete and status_failures == 0 and schema_failures == 0
        and illegal_actions == 0 and not any(candidate_floor.values())
        and not any(opponent_floor.values())
    )
    mean_margin = statistics.mean(margins) if margins else 0.0
    action_change = sum(row["changes"] for row in rows) / turns if turns else 0.0
    fallback = sum(row["fallback"] for row in rows) / turns if turns else 1.0
    p99 = _quantile(timings, 0.99)
    passed = (
        health and mean_margin > 0 and clusters["ci_low"] > 0.5
        and action_change >= 0.05 and fallback <= 0.50 and p99 <= 5.0
    )
    return {
        "verdict": "STRICTLY_BETTER" if passed else "FAIL_STRICT_GATE",
        "games": len(rows),
        "mean_candidate_vs_opponent_margin": mean_margin,
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "cluster_rows": clusters["rows"],
        "cvar_20_game_margin": statistics.mean(sorted(margins)[:max(1, math.ceil(len(margins) * 0.2))]) if margins else 0.0,
        "status_failures": status_failures,
        "schema_failures": schema_failures,
        "illegal_actions": illegal_actions,
        "action_change_rate": action_change,
        "fallback_coverage": fallback,
        "candidate_floor_by_seat": candidate_floor,
        "opponent_floor_by_seat": opponent_floor,
        "seat_health": health,
        "inference_ms": {
            "p50": _quantile(timings, 0.50),
            "p95": _quantile(timings, 0.95),
            "p99": p99,
        },
        "worker_rss_mib_max": max(
            (row["rss_mib"] for row in rows if row.get("rss_mib") is not None),
            default=None,
        ),
    }


def _validate_prior(path, expected_stage, artifact_sha256, selected_model):
    payload = _load(path)
    if payload.get("stage") != expected_stage or payload.get("verdict") != "STRICTLY_BETTER":
        raise SystemExit("prior gate did not pass expected stage")
    context = payload.get("context") or {}
    if context.get("artifact_sha256") != artifact_sha256:
        raise SystemExit("prior gate artifact mismatch")
    if payload.get("selected_model") != selected_model:
        raise SystemExit("prior gate selected-model mismatch")
    return _sha256(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=sorted(SPLITS), required=True)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--prereg", required=True)
    parser.add_argument("--yarn14", required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--checkpoint-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--seeds", default="")
    parser.add_argument("--models", default=",".join(MODELS))
    parser.add_argument("--selected-model", default="")
    parser.add_argument("--prior-gate")
    parser.add_argument("--allow-fail", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        raise SystemExit("workers must be in [1, 16]")
    allowed_seeds = SPLITS[args.stage]
    seeds = tuple(int(value) for value in args.seeds.split(",") if value) if args.seeds else allowed_seeds
    if not seeds or any(seed not in allowed_seeds for seed in seeds):
        raise SystemExit("requested seed is outside preregistered split")
    models = tuple(value for value in args.models.split(",") if value)
    if any(model not in MODELS for model in models):
        raise SystemExit("unknown model")
    if args.stage in ("validation", "holdout", "eval_reserve"):
        if not args.selected_model or args.selected_model not in MODELS:
            raise SystemExit("post-train stage requires --selected-model")
        models = (args.selected_model,)
    artifact_sha256 = _sha256(args.artifact)
    artifact = _load(args.artifact)
    prereg = _load(args.prereg)
    engine_version, engine_source_sha256 = _validate_engine_pin(prereg)
    prereg_sha256 = _sha256(args.prereg)
    formal = args.stage != "development" and seeds == allowed_seeds
    if formal and (
        artifact.get("formal_training") is not True
        or artifact.get("card_id") != CARD_ID
        or artifact.get("prereg_sha256") != prereg_sha256
    ):
        raise SystemExit("formal gate requires a matching formal train artifact")
    prior_sha256 = None
    expected_prior = {"validation": "train", "holdout": "validation"}.get(args.stage)
    if expected_prior:
        if not args.prior_gate:
            raise SystemExit("this stage requires --prior-gate")
        prior_sha256 = _validate_prior(
            args.prior_gate, expected_prior, artifact_sha256, args.selected_model
        )
    opponents = {
        "production": os.path.join(ROOT, "main.py"),
        "repaired_yarn14": os.path.abspath(args.yarn14),
    }
    context = {
        "card_id": CARD_ID,
        "engine_package_version": engine_version,
        "engine_source_sha256": engine_source_sha256,
        "stage": args.stage,
        "seeds": list(seeds),
        "models": list(models),
        "artifact_sha256": artifact_sha256,
        "prereg_sha256": prereg_sha256,
        "runner_sha256": _sha256(__file__),
        "student_code_sha256": _sha256(os.path.join(ROOT, "src", "agent", "state_feature_student.py")),
        "opponents": {
            label: {
                "path": path,
                "entry_sha256": _sha256(path),
                "tree_sha256": _agent_tree_sha256(path),
            }
            for label, path in opponents.items()
        },
        "prior_gate_sha256": prior_sha256,
    }
    run_key = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()
    rows, jobs = [], []
    for model in models:
        for opponent_label, opponent_path in opponents.items():
            for seed in seeds:
                for seat in (0, 1):
                    checkpoint = os.path.join(
                        args.checkpoint_dir,
                        "%s-%s-%s-seat%s.json" % (model, opponent_label, seed, seat),
                    )
                    if os.path.exists(checkpoint):
                        rows.append(_load_checkpoint(checkpoint, run_key))
                    else:
                        jobs.append(((model, opponent_label, opponent_path,
                                      os.path.abspath(args.artifact), seed, seat, run_key), checkpoint))
    started = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(_run_job, job): checkpoint for job, checkpoint in jobs}
        done = 0
        for future in as_completed(futures):
            row = future.result()
            _atomic_json(futures[future], row)
            rows.append(row)
            done += 1
            elapsed = time.time() - started
            eta = elapsed / done * (len(jobs) - done) if done else 0.0
            print(
                "completed stage=%s model=%s opponent=%s seed=%s seat=%s elapsed=%.1fs eta=%.1fs rss=%.1fMiB"
                % (args.stage, row["model"], row["opponent"], row["seed"],
                   row["candidate_seat"], elapsed, eta, _rss_mib() or 0.0),
                flush=True,
            )
    summaries = {}
    eligible = []
    for model in models:
        summaries[model] = {}
        for opponent in opponents:
            selected = [row for row in rows if row["model"] == model and row["opponent"] == opponent]
            summaries[model][opponent] = _summarize(selected, len(seeds))
        if all(summary["verdict"] == "STRICTLY_BETTER" for summary in summaries[model].values()):
            eligible.append(model)
    selected_model = args.selected_model or None
    if args.stage == "train" and formal and eligible:
        selected_model = sorted(
            eligible,
            key=lambda model: (
                -min(summary["ci_low"] for summary in summaries[model].values()),
                -min(summary["mean_game_margin"] for summary in summaries[model].values()),
                max(summary["fallback_coverage"] for summary in summaries[model].values()),
                model,
            ),
        )[0]
    verdict = "SMOKE_ONLY"
    if formal:
        verdict = "STRICTLY_BETTER" if selected_model and selected_model in eligible else "FAIL_STRICT_GATE"
    report = {
        "kind": "high_capacity_state_student_gate",
        "stage": args.stage,
        "formal": formal,
        "context": context,
        "run_key": run_key,
        "eligible_models": eligible,
        "selected_model": selected_model,
        "summaries": summaries,
        "games": sorted(rows, key=lambda row: (row["model"], row["opponent"], row["seed"], row["candidate_seat"])),
        "verdict": verdict,
    }
    _atomic_json(args.out, report)
    print(json.dumps({
        "stage": args.stage,
        "verdict": verdict,
        "eligible_models": eligible,
        "selected_model": selected_model,
        "summaries": summaries,
    }, sort_keys=True))
    return 0 if verdict in ("SMOKE_ONLY", "STRICTLY_BETTER") or args.allow_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
