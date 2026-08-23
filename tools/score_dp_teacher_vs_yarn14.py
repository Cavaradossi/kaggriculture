#!/usr/bin/env python3
"""Paired beam-DP teacher vs the frozen yarn14 artifact.

Uses only the preregistered unread seeds 19100-19103 and both candidate seats.
The output is research evidence, not upload authorization.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.abspath(os.path.join(ROOT, ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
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


def _run(seed, candidate_first, yarn_path, days, beam, checkpoint_path):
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
        )
        plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
        candidate = run_engine_plan(seed, factory, candidate_first, plan, close_opponent=False)
        control = run_engine_plan(seed, factory, candidate_first, (), close_opponent=False)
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
    })
    rec["crash"] = bool(rec["candidate_crash"] or rec["control_crash"])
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
    ap.add_argument("--days", default="1-30")
    ap.add_argument("--beam", type=int, default=32)
    ap.add_argument("--yarn14", default=YARN14)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    if not os.path.isfile(args.yarn14):
        raise SystemExit("missing yarn14 artifact: %s" % args.yarn14)
    days = tuple(range(int(args.days.split("-", 1)[0]), int(args.days.split("-", 1)[1]) + 1))
    yarn_sha256 = _sha256(args.yarn14)
    jobs = [(seed, first) for seed in SEEDS for first in (True, False)]
    if args.limit:
        jobs = jobs[:args.limit]
    run_key = hashlib.sha256(json.dumps({"days": days, "beam": args.beam, "seeds": SEEDS, "yarn14_sha256": yarn_sha256}, sort_keys=True).encode()).hexdigest()
    rows = []
    done = {}
    if os.path.isfile(args.out):
        prev = json.load(open(args.out, encoding="utf-8"))
        if prev.get("run_key") == run_key:
            rows = list(prev.get("games") or [])
            done = {(int(r["seed"]), bool(r["candidate_first"])): r for r in rows if not r.get("crash")}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    checkpoint_root = os.path.join(os.path.dirname(os.path.abspath(args.out)), "yarn14_checkpoints")
    pending = []
    for index, (seed, first) in enumerate(jobs, 1):
        key = (seed, first)
        if key in done:
            print("skip seed=%s first=%s %d/%d" % (seed, first, index, len(jobs)), flush=True)
            continue
        checkpoint_path = os.path.join(checkpoint_root, "%s-%s-%s.json" % (run_key, seed, int(first)))
        pending.append((index, seed, first, checkpoint_path))

    def accept(index, seed, first, row):
        nonlocal rows
        key = (seed, first)
        row.update({"index": index, "n_total": len(jobs)})
        rows = [r for r in rows if (int(r["seed"]), bool(r["candidate_first"])) != key]
        rows.append(row)
        payload = {"kind": "dp_teacher_vs_yarn14", "run_key": run_key, "yarn14_sha256": yarn_sha256, "seeds": list(SEEDS), "beam": args.beam, "days": list(days), "n_done": len(rows), "n_total": len(jobs), "crashes": sum(bool(r.get("crash")) for r in rows), "games": rows}
        _atomic_json(args.out, payload)
        print("done seed=%s first=%s %d/%d" % (seed, first, len(rows), len(jobs)), flush=True)
        if row.get("crash"):
            raise SystemExit("crash in seed %s first=%s" % (seed, first))
        return payload

    if args.workers < 1:
        ap.error("--workers must be >= 1")
    payload = {"kind": "dp_teacher_vs_yarn14", "run_key": run_key, "games": rows}
    if args.workers == 1:
        for index, seed, first, checkpoint_path in pending:
            print("score seed=%s first=%s %d/%d" % (seed, first, index, len(jobs)), flush=True)
            row = _run(seed, first, args.yarn14, days, args.beam, checkpoint_path)
            payload = accept(index, seed, first, row)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(_run, seed, first, args.yarn14, days, args.beam, checkpoint_path):
                (index, seed, first)
                for index, seed, first, checkpoint_path in pending
            }
            for future in as_completed(futures):
                index, seed, first = futures[future]
                payload = accept(index, seed, first, future.result())
    margins = [float(r["delta_margin"]) for r in rows]
    payload.update({"n_done": len(rows), "crashes": sum(bool(r.get("crash")) for r in rows), "wins": sum(m > 0 for m in margins), "draws": sum(m == 0 for m in margins), "losses": sum(m < 0 for m in margins), "mean_delta_margin": sum(margins) / len(margins) if margins else 0.0, "games": rows})
    _atomic_json(args.out, payload)
    print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
