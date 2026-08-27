#!/usr/bin/env python3
"""Parallel engine-DP teacher dataset generator with auditable utilities."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import importlib.metadata
import inspect
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.abspath(os.path.join(ROOT, ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture import kaggriculture as engine_module  # noqa: E402
from tools.d1_teacher_gap_eval import compile_teacher_with_factory  # noqa: E402
from tools.obs_codec import terminal_rewards  # noqa: E402
from tools.time_expanded_plan_compiler import run_engine_plan  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent  # noqa: E402

SEEDS = (19100, 19101, 19102, 19103)
YARN14 = os.path.join(PARENT, ".wt_yarn_herd14", "dist", "yarn-herd14-on", "main.py")


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _tree_sha256(root):
    digest = hashlib.sha256()
    base = os.path.dirname(os.path.abspath(root))
    for directory, names, files in os.walk(base):
        names[:] = sorted(name for name in names if name != "__pycache__")
        for name in sorted(files):
            if name.endswith((".pyc", ".tmp")):
                continue
            path = os.path.join(directory, name)
            relative = os.path.relpath(path, base).replace(os.sep, "/")
            digest.update(relative.encode())
            digest.update(b"\0")
            with open(path, "rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(chunk)
    return digest.hexdigest()


def _source_tree_sha256():
    digest = hashlib.sha256()
    roots = (
        os.path.join(ROOT, "main.py"),
        os.path.join(ROOT, "src", "agent"),
        os.path.join(ROOT, "tools", "d1_teacher_gap_eval.py"),
        os.path.join(ROOT, "tools", "day_boundary_compiler.py"),
        os.path.join(ROOT, "tools", "engine_plan_teacher.py"),
        os.path.join(ROOT, "tools", "obs_codec.py"),
        os.path.join(ROOT, "tools", "score_dp_teacher_vs_yarn14.py"),
        os.path.join(ROOT, "tools", "time_expanded_plan_compiler.py"),
        os.path.join(ROOT, "tools", "winrate_gate.py"),
    )
    paths = []
    for root in roots:
        if os.path.isdir(root):
            for directory, names, files in os.walk(root):
                names[:] = sorted(
                    name for name in names
                    if name not in ("__pycache__", "experiments")
                )
                paths.extend(
                    os.path.join(directory, name) for name in files
                    if name.endswith((".py", ".json"))
                )
        else:
            paths.append(root)
    for path in sorted(set(paths)):
        relative = os.path.relpath(path, ROOT).replace(os.sep, "/")
        digest.update(relative.encode())
        digest.update(b"\0")
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
    return digest.hexdigest()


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
            if get_process_memory_info(
                get_current_process(), ctypes.byref(counters), counters.cb
            ):
                return counters.WorkingSetSize / (1024 * 1024)
        import resource
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return usage / (1024 if sys.platform != "darwin" else 1024 * 1024)
    except Exception:
        return None


def _validate_engine_pin(prereg, package_version, source_sha256):
    expected = prereg.get("engine") or {}
    failures = []
    if expected.get("package") != "kaggle-environments==%s" % package_version:
        failures.append("package version")
    if expected.get("kaggriculture_py_sha256") != source_sha256:
        failures.append("engine source hash")
    if failures:
        raise SystemExit("engine provenance failed: " + ", ".join(failures))


def _day_option_evidence(frontier, options, reference_plan=None):
    """Return values conditioned on the traced plan prefix at each day."""
    reference = {int(day): str(option) for day, option in (reference_plan or [])}
    by_day = {}
    for node in frontier or []:
        score = float(node.get("margin", node.get("score", 0.0)))
        plan = [(int(day), str(option)) for day, option in (node.get("plan") or [])]
        plan_map = dict(plan)
        for day, option in plan:
            if reference and any(
                plan_map.get(previous_day) != reference[previous_day]
                for previous_day in reference if previous_day < day
            ):
                continue
            values = by_day.setdefault(int(day), {})
            values[str(option)] = max(score, values.get(str(option), float("-inf")))
    observed = {}
    for day, values in by_day.items():
        observed[day] = {str(option): str(option) in values for option in options}
        floor = min(values.values()) if values else 0.0
        for option in options:
            values.setdefault(str(option), floor)
    return by_day, observed


def _day_option_values(frontier, options, reference_plan=None):
    """Compatibility wrapper returning conservative beam-frontier values."""
    return _day_option_evidence(frontier, options, reference_plan)[0]


def _run(
    seed, candidate_first, yarn_path, days, beam, checkpoint_path, trace,
    checkpoint_identity,
):
    started = time.time()
    rec = {
        "seed": int(seed),
        "candidate_first": bool(candidate_first),
        "beam": int(beam),
        "crash": False,
        "not_live_yarn14": True,
    }
    with IsolatedFileAgent(yarn_path) as yarn:
        factory = lambda: yarn
        teacher = compile_teacher_with_factory(
            seed, "yarn14", factory, days=days, beam=beam,
            candidate_first=candidate_first, checkpoint_path=checkpoint_path, resume=True,
            checkpoint_identity=checkpoint_identity,
        )
        plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
        candidate = run_engine_plan(seed, factory, candidate_first, plan, close_opponent=False, trace_day_boundaries=trace)
        control = run_engine_plan(seed, factory, candidate_first, (), close_opponent=False)
    options = tuple(teacher.get("option_names") or ())
    option_values, option_observed = _day_option_evidence(
        teacher.get("frontier"), options, teacher["best"]["plan"]
    )
    teacher_rows = [
        row for row in (candidate.get("day_boundary_trace") or [])
        if int(row.get("day", -1)) in set(int(day) for day in days)
    ]
    for row in teacher_rows:
        values = option_values.get(int(row.get("day", -1)), {})
        row["option_values"] = values
        row["option_ranking"] = sorted(
            values,
            key=lambda name: (
                -values[name], name != "production_continuation", name
            ),
        )
        best_value = max(values.values()) if values else 0.0
        row["option_regret"] = {
            name: best_value - value for name, value in values.items()
        }
        observed = option_observed.get(int(row.get("day", -1)), {})
        row["option_value_observed"] = observed
        row["option_value_observed_count"] = sum(observed.values())
        row["option_value_conditioning"] = "best_plan_prefix_before_day"
        row["label_provenance"] = (
            "official_engine_terminal_final_beam_frontier conditioned on the "
            "traced best-plan prefix; absent options are right-censored and "
            "conservatively assigned the surviving floor"
        )
    rec.update({
        "candidate_reward": candidate["candidate_reward"],
        "opponent_reward": candidate["opponent_reward"],
        "candidate_margin": candidate["game_margin"],
        "control_margin": control["game_margin"],
        "delta_margin": candidate["game_margin"] - control["game_margin"],
        "status_candidate": candidate["status_candidate"],
        "status_control": control["status_candidate"],
        "candidate_crash": candidate["crash"],
        "control_crash": control["crash"],
        "best_plan": teacher["best"]["plan"],
        "best_plan_sha256": hashlib.sha256(json.dumps(teacher["best"]["plan"], separators=(",", ":")).encode()).hexdigest(),
        "frontier_size": len(teacher.get("frontier") or []),
        "checkpoint_path": os.path.relpath(checkpoint_path, ROOT).replace(os.sep, "/"),
        "teacher_rows": teacher_rows,
        "option_names": list(options),
    })
    rec["crash"] = bool(rec["candidate_crash"] or rec["control_crash"])
    rec["elapsed_seconds"] = time.time() - started
    rec["rss_mib"] = _rss_mib()
    return rec


def _atomic_json(path, payload):
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    os.replace(temporary, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="0 = all 8 jobs")
    ap.add_argument("--days", default="1-29")
    ap.add_argument("--beam", type=int, default=32)
    ap.add_argument("--yarn14", default=YARN14)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument(
        "--checkpoint-dir",
        help="Per-job checkpoint root (default: yarn14_checkpoints beside --out)",
    )
    ap.add_argument("--seeds", default=",".join(str(seed) for seed in SEEDS))
    ap.add_argument("--trace", action="store_true", help="Include day-boundary observations for student training")
    ap.add_argument("--card-id", default="HIGH-CAPACITY-STATE-DISTILL-002")
    ap.add_argument("--prereg", required=True)
    args = ap.parse_args()
    if not os.path.isfile(args.yarn14):
        raise SystemExit("missing yarn14 artifact: %s" % args.yarn14)
    days = tuple(range(int(args.days.split("-", 1)[0]), int(args.days.split("-", 1)[1]) + 1))
    yarn_sha256 = _sha256(args.yarn14)
    yarn_tree_sha256 = _tree_sha256(args.yarn14)
    prereg_sha256 = _sha256(args.prereg)
    with open(args.prereg, encoding="utf-8") as handle:
        prereg = json.load(handle)
    if prereg.get("id") != args.card_id:
        raise SystemExit("prereg card id mismatch")
    code_sha256 = {
        "score_dp_teacher_vs_yarn14.py": _sha256(__file__),
        "d1_teacher_gap_eval.py": _sha256(os.path.join(ROOT, "tools", "d1_teacher_gap_eval.py")),
        "time_expanded_plan_compiler.py": _sha256(os.path.join(ROOT, "tools", "time_expanded_plan_compiler.py")),
        "day_boundary_compiler.py": _sha256(os.path.join(ROOT, "tools", "day_boundary_compiler.py")),
        "engine_plan_teacher.py": _sha256(os.path.join(ROOT, "tools", "engine_plan_teacher.py")),
    }
    source_tree_sha256 = _source_tree_sha256()
    engine_source_path = inspect.getfile(engine_module)
    engine_source_sha256 = _sha256(engine_source_path)
    engine_package_version = importlib.metadata.version("kaggle-environments")
    _validate_engine_pin(prereg, engine_package_version, engine_source_sha256)
    selected_seeds = tuple(int(value) for value in args.seeds.split(",") if value.strip())
    jobs = [(seed, first) for seed in selected_seeds for first in (True, False)]
    if args.limit:
        jobs = jobs[:args.limit]
    context = {
        "card_id": args.card_id,
        "days": days,
        "beam": args.beam,
        "seeds": selected_seeds,
        "trace": bool(args.trace),
        "yarn14_sha256": yarn_sha256,
        "yarn14_tree_sha256": yarn_tree_sha256,
        "prereg_sha256": prereg_sha256,
        "code_sha256": code_sha256,
        "source_tree_sha256": source_tree_sha256,
        "engine_package_version": engine_package_version,
        "engine_source_sha256": engine_source_sha256,
        "checkpoint_dir": os.path.abspath(args.checkpoint_dir) if args.checkpoint_dir else None,
    }
    run_key = hashlib.sha256(json.dumps(context, sort_keys=True).encode()).hexdigest()
    rows = []
    done = {}
    if os.path.isfile(args.out):
        prev = json.load(open(args.out, encoding="utf-8"))
        if prev.get("run_key") == run_key:
            rows = list(prev.get("games") or [])
            done = {(int(r["seed"]), bool(r["candidate_first"])): r for r in rows if not r.get("crash")}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    checkpoint_root = os.path.abspath(args.checkpoint_dir) if args.checkpoint_dir else os.path.join(
        os.path.dirname(os.path.abspath(args.out)), "yarn14_checkpoints"
    )
    pending = []
    for index, (seed, first) in enumerate(jobs, 1):
        key = (seed, first)
        if key in done:
            print("skip seed=%s first=%s %d/%d" % (seed, first, index, len(jobs)), flush=True)
            continue
        checkpoint_path = os.path.join(checkpoint_root, "%s-%s-%s.json" % (run_key, seed, int(first)))
        checkpoint_identity = {
            "run_key": run_key,
            "card_id": args.card_id,
            "seed": int(seed),
            "candidate_first": bool(first),
            "source_tree_sha256": source_tree_sha256,
            "prereg_sha256": prereg_sha256,
            "yarn14_sha256": yarn_sha256,
            "yarn14_tree_sha256": yarn_tree_sha256,
            "engine_package_version": engine_package_version,
            "engine_source_sha256": engine_source_sha256,
            "code_sha256": code_sha256,
        }
        pending.append((index, seed, first, checkpoint_path, checkpoint_identity))

    started = time.time()

    def accept(index, seed, first, row):
        nonlocal rows
        key = (seed, first)
        row.update({"index": index, "n_total": len(jobs)})
        rows = [r for r in rows if (int(r["seed"]), bool(r["candidate_first"])) != key]
        rows.append(row)
        payload = {"kind": "high_capacity_state_teacher_dataset", "run_key": run_key, "context": context, "option_names": row.get("option_names") or [], "seeds": list(selected_seeds), "beam": args.beam, "days": list(days), "n_done": len(rows), "n_total": len(jobs), "crashes": sum(bool(r.get("crash")) for r in rows), "games": rows}
        _atomic_json(args.out, payload)
        elapsed = time.time() - started
        completed_now = max(1, len(rows) - len(done))
        remaining = max(0, len(jobs) - len(rows))
        eta = elapsed / completed_now * remaining
        print(
            "done seed=%s first=%s %d/%d elapsed=%.1fs eta=%.1fs worker_rss=%.1fMiB parent_rss=%.1fMiB"
            % (seed, first, len(rows), len(jobs), elapsed, eta,
               row.get("rss_mib") or 0.0, _rss_mib() or 0.0),
            flush=True,
        )
        if row.get("crash"):
            raise SystemExit("crash in seed %s first=%s" % (seed, first))
        return payload

    if args.workers < 1:
        ap.error("--workers must be >= 1")
    payload = {"kind": "high_capacity_state_teacher_dataset", "run_key": run_key, "context": context, "games": rows}
    if args.workers == 1:
        for index, seed, first, checkpoint_path, checkpoint_identity in pending:
            print("score seed=%s first=%s %d/%d" % (seed, first, index, len(jobs)), flush=True)
            row = _run(
                seed, first, args.yarn14, days, args.beam, checkpoint_path,
                args.trace, checkpoint_identity,
            )
            payload = accept(index, seed, first, row)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(
                    _run, seed, first, args.yarn14, days, args.beam,
                    checkpoint_path, args.trace, checkpoint_identity,
                ):
                (index, seed, first)
                for index, seed, first, checkpoint_path, checkpoint_identity in pending
            }
            for future in as_completed(futures):
                index, seed, first = futures[future]
                payload = accept(index, seed, first, future.result())
    margins = [float(r["delta_margin"]) for r in rows]
    payload.update({"context": context, "option_names": rows[0].get("option_names", []) if rows else [], "n_done": len(rows), "crashes": sum(bool(r.get("crash")) for r in rows), "wins": sum(m > 0 for m in margins), "draws": sum(m == 0 for m in margins), "losses": sum(m < 0 for m in margins), "mean_delta_margin": sum(margins) / len(margins) if margins else 0.0, "games": rows})
    _atomic_json(args.out, payload)
    print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
