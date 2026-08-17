#!/usr/bin/env python3
"""CHAMP-P5 depth/beam probe on sealed engineering seeds 1102-1105.

Not 720 promotion evidence. Writes jsonl + status for user watch.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import agent as prod, reset_sessions  # noqa: E402
from tools.championship_oracle import append_jsonl, load_jsonl, write_summary  # noqa: E402
from tools.daily_beam import expand_beam  # noqa: E402
from tools.engine_day_teacher import obs_for, pass_agent  # noqa: E402
from tools.reverify_survivor import _parse_seeds  # noqa: E402

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
)
DEPTHS = (1, 2, 4)
BEAMS = (1, 2, 4, 8)


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def advance_to_day(env, seat, day, opp=None):
    opp = opp or pass_agent
    while int(getattr(env.state[0].observation, "day", 0) or 0) < int(day):
        a0 = prod(obs_for(env, 0), {})
        a1 = opp(obs_for(env, 1), {})
        env.step([a0, a1] if seat == 0 else [a1, a0])
        if getattr(env, "done", False):
            break


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1102-1105")
    ap.add_argument("--start-day", type=int, default=8)
    ap.add_argument("--out", default=os.path.join(RESULTS, "phase5_probe.json"))
    ap.add_argument("--jsonl", default=os.path.join(RESULTS, "phase5_probe.jsonl"))
    ap.add_argument("--status", default=os.path.join(RESULTS, "phase5_probe_status.json"))
    args = ap.parse_args()
    seeds = _parse_seeds(args.seeds)
    jobs = [(s, d, b) for s in seeds for d in DEPTHS for b in BEAMS]
    prior = load_jsonl(args.jsonl)
    done = {(int(r["seed"]), int(r["depth"]), int(r["beam"])) for r in prior}
    rows = list(prior)
    t0 = time.perf_counter()
    expected = len(jobs)

    def heartbeat(state, last=None):
        elapsed = time.perf_counter() - t0
        n = len(rows)
        remaining = max(0, expected - n)
        rate = elapsed / max(1, n - len(prior)) if n > len(prior) else 0.0
        write_summary(args.status, {
            "experiment_id": "CHAMP-P5",
            "state": state,
            "pid": os.getpid(),
            "heartbeat_at": utc_now(),
            "done": n,
            "expected": expected,
            "last": last,
            "elapsed_s": round(elapsed, 3),
            "eta_s": round(rate * remaining, 1) if rate else None,
            "jsonl": args.jsonl,
            "out": args.out,
            "resume_cmd": (
                "python tools/championship_p5_probe.py --seeds %s --jsonl %s --status %s"
                % (args.seeds, args.jsonl, args.status)
            ),
            "watch_cmd": "python tools/championship_status.py %s" % args.status,
            "note": "probe seeds are not 720 promotion evidence",
        })

    heartbeat("running")
    set_run_mode(RunMode.LOCAL_DEV)
    for seed, depth, beam in jobs:
        key = (int(seed), int(depth), int(beam))
        if key in done:
            print("skip s%d d%d b%d" % key, flush=True)
            continue
        reset_sessions()
        env = make("kaggriculture", configuration={"seed": int(seed)})
        advance_to_day(env, 0, args.start_day, pass_agent)
        rec = expand_beam(env, 0, pass_agent, depth=depth, beam=beam, score_kind="A")
        row = {
            "seed": int(seed),
            "depth": int(depth),
            "beam": int(beam),
            "start_day": int(args.start_day),
            "best_score": (rec.get("best") or {}).get("score"),
            "best_sequence": (rec.get("best") or {}).get("sequence"),
            "prod_score": (rec.get("production_child") or {}).get("score"),
            "stats": rec.get("stats"),
            "status": "OK",
        }
        if row["best_score"] is not None and row["prod_score"] is not None:
            row["regret_vs_prod"] = float(row["best_score"]) - float(row["prod_score"])
        rows.append(row)
        done.add(key)
        append_jsonl(args.jsonl, row)
        print("probe s%d d%d b%d seq=%s dscore=%s" % (
            seed, depth, beam, row.get("best_sequence"), row.get("regret_vs_prod"),
        ), flush=True)
        write_summary(args.out, {
            "experiment_id": "CHAMP-P5",
            "incomplete": True,
            "n_rows": len(rows),
            "expected": expected,
            "rows": rows,
        })
        heartbeat("running", last=key)
    payload = {
        "experiment_id": "CHAMP-P5",
        "verdict": "PROBE_COMPLETE",
        "note": "Not 720 promotion evidence. Depth 6-10 only after depth 4 improves.",
        "n_rows": len(rows),
        "expected": expected,
        "incomplete": len(rows) < expected,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "rows": rows,
    }
    write_summary(args.out, payload)
    heartbeat("complete")
    print("wrote %s rows=%d" % (args.out, len(rows)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
