#!/usr/bin/env python3
"""Run B's time-expanded DP compiler (time_expanded_plan_compiler) on the REAL
tetsuya8 battery, mirroring A's exact seat convention.

This is the missing real-replay teacher-gap verification for B (CARD-D1-TEACHER-GAP):
the original three gates used weak scripted/file-proxy opponents. Here we point the
same DP compiler at the frozen top-live tetsuya8 replays (the battery A used) and
measure delta vs pure production_continuation on each seed.

Seat convention is copied 1:1 from A's score_day_compiler_vs_tetsuya.py:
  - candidate_first=False  -> teacher occupies seat 1, opponent (replay) seat 0
  - opponent factory replays the recorded player at replay_seat (mixed 0/1 in battery)
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_agent import file_replay_agent  # noqa: E402
from tools.d1_teacher_gap_eval import (  # noqa: E402
    compile_teacher_with_factory,
    compare_teacher_vs_control,
)

BATTERY = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "frontier_oracle_gap_reverify", "tetsuya8_battery.json",
)
OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "d1_teacher_gap",
    "battery_tetsuya8_dp_eval.json",
)


def _parse_days(value):
    out = []
    for part in str(value).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return tuple(out)


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_replay_path(path, battery_path):
    if os.path.isabs(path):
        return path
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(battery_path)), path),
        os.path.join(ROOT, path),
        os.path.join(os.path.dirname(ROOT), path),
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)
    return os.path.abspath(candidates[0])


def _run_job(task):
    game, index, n_total, days, beam, battery_path, checkpoint_root, run_key = task
    started = time.perf_counter()
    path = _resolve_replay_path(game["replay_path"], battery_path)
    seat = int(game["replay_seat"])
    seed = game.get("replay_seed")
    checkpoint_path = os.path.join(checkpoint_root, "%s-%s.json" % (run_key, game["episode_id"]))

    def factory(p=path, s=seat):
        return file_replay_agent(p, s)

    teacher = compile_teacher_with_factory(
        seed, "tetsuya8:%s" % seat, factory,
        days=days, beam=beam, candidate_first=False,
        checkpoint_path=checkpoint_path, resume=True,
    )
    best_plan = tuple((int(d), str(n)) for d, n in teacher["best"]["plan"])
    row = compare_teacher_vs_control(seed, factory, best_plan, candidate_first=False)
    row.update({
        "episode_id": game["episode_id"],
        "replay_path": str(game["replay_path"]).replace("\\", "/"),
        "replay_sha256": _sha256(path),
        "replay_seat": seat,
        "index": index,
        "n_total": n_total,
        "best_plan": teacher["best"]["plan"],
        "best_plan_sha256": hashlib.sha256(
            json.dumps(teacher["best"]["plan"], separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "option_names": teacher.get("option_names"),
        "rollout_count": teacher.get("rollout_count", teacher.get("evaluated")),
        "frontier_size": len(teacher.get("frontier") or []),
        "worker_pid": os.getpid(),
        "wall_seconds": time.perf_counter() - started,
    })
    return row


def _payload(rows, jobs, args, days, run_key, battery_sha256, code_sha256):
    ordered = sorted(rows, key=lambda row: int(row["index"]))
    deltas = [row["delta_margin"] for row in ordered]
    return {
        "kind": "b_dp_teacher_gap_on_tetsuya8",
        "harness": args.harness,
        "run_key": run_key,
        "warning": "Winning a frozen trace is not beating that team's live policy.",
        "battery": os.path.relpath(os.path.abspath(args.battery), ROOT).replace(os.sep, "/"),
        "battery_sha256": battery_sha256,
        "code_sha256": code_sha256,
        "days": list(days),
        "beam_width": args.beam,
        "workers": args.workers,
        "n_done": len(ordered),
        "n_total": len(jobs),
        "crashes": sum(1 for row in ordered if row.get("candidate_crash") or row.get("control_crash")),
        "wins": sum(1 for delta in deltas if delta > 0),
        "draws": sum(1 for delta in deltas if delta == 0),
        "losses": sum(1 for delta in deltas if delta < 0),
        "mean_delta_margin": (sum(deltas) / len(deltas)) if deltas else 0.0,
        "mean_candidate_margin": (sum(float(row["candidate_margin"]) for row in ordered) / len(ordered)) if ordered else 0.0,
        "mean_control_margin": (sum(float(row["control_margin"]) for row in ordered) / len(ordered)) if ordered else 0.0,
        "games": ordered,
    }


def _atomic_json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".checkpoint-", suffix=".json", dir=os.path.dirname(os.path.abspath(path)))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--battery", default=BATTERY)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--days", default="6-28")
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0,
                    help="0 = all episodes; N = first N only (smoke)")
    ap.add_argument("--episode-ids", default="",
                    help="comma-separated exact battery subset")
    ap.add_argument("--harness", default="b_dp_tetsuya8_v1")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    days = _parse_days(args.days)
    with open(args.battery, encoding="utf-8") as fh:
        battery = json.load(fh)
    jobs = list(battery.get("games") or [])
    if args.episode_ids:
        selected = {part.strip() for part in args.episode_ids.split(",") if part.strip()}
        jobs = [game for game in jobs if str(game.get("episode_id")) in selected]
        missing = selected - {str(game.get("episode_id")) for game in jobs}
        if missing:
            ap.error("episode ids not in battery: %s" % ",".join(sorted(missing)))
    if args.limit:
        jobs = jobs[: args.limit]

    if args.workers < 1:
        ap.error("--workers must be >= 1")
    battery_sha256 = _sha256(args.battery)
    code_sha256 = hashlib.sha256("".join(
        _sha256(os.path.join(ROOT, relative))
        for relative in (
            "tools/run_b_dp_on_tetsuya8.py",
            "tools/time_expanded_plan_compiler.py",
            "tools/replay_agent.py",
        )
    ).encode("ascii")).hexdigest()
    run_key = hashlib.sha256(json.dumps({
        "harness": args.harness,
        "battery_sha256": battery_sha256,
        "days": list(days),
        "beam": args.beam,
        "code_sha256": code_sha256,
    }, sort_keys=True).encode("utf-8")).hexdigest()
    done = {}
    rows = []
    if os.path.isfile(args.out):
        with open(args.out, encoding="utf-8") as handle:
            prev = json.load(handle)
        if prev.get("run_key") == run_key:
            for row in prev.get("games") or []:
                done[str(row.get("episode_id"))] = row
                rows.append(row)
        else:
            rows = []

    pending = []
    checkpoint_root = os.path.join(os.path.dirname(os.path.abspath(args.out)), "checkpoints")
    for index, game in enumerate(jobs, 1):
        epid = str(game["episode_id"])
        if epid in done and not (done[epid].get("candidate_crash") or done[epid].get("control_crash")):
            print("skip", epid, index, "/", len(jobs), flush=True)
        else:
            pending.append((
                game, index, len(jobs), days, args.beam, args.battery,
                checkpoint_root, run_key,
            ))

    def accept(row):
        epid = str(row["episode_id"])
        done[epid] = row
        rows[:] = [old for old in rows if str(old.get("episode_id")) != epid]
        rows.append(row)
        _atomic_json(
            args.out,
            _payload(rows, jobs, args, days, run_key, battery_sha256, code_sha256),
        )
        print("done ep=%s delta=%.1f pid=%s wall=%.1fs" % (
            epid, row["delta_margin"], row["worker_pid"], row["wall_seconds"]), flush=True)

    if args.workers == 1:
        for task in pending:
            accept(_run_job(task))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(_run_job, task) for task in pending]
            for future in as_completed(futures):
                accept(future.result())
    print("wrote", args.out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
