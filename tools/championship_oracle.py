#!/usr/bin/env python3
"""CHAMP-P2 closed-loop oracle. Does not split planner_day.decide.

Full 720 is required for STRICTLY_BETTER. Partial smokes write a different file.
Incremental jsonl lets a long train resume after interrupt.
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

from tools.championship_eval import cluster_wdl, play_pair  # noqa: E402
from tools.reverify_survivor import _parse_seeds, wilson_ci, cvar10  # noqa: E402

SMOKE_OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase2_oracle_smoke.json",
)
TRAIN_OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase2_oracle_train.json",
)
TRAIN_JSONL = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase2_oracle_train.jsonl",
)
P2B_OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase2b_oracle_train.json",
)
P2B_JSONL = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase2b_oracle_train.jsonl",
)


def _job_key(row):
    return (row["opponent"], int(row["seed"]), int(row["seat"]))


def load_jsonl(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if rec.get("status") == "ERROR":
                continue
            rows.append(rec)
    return rows


def append_jsonl(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_heartbeat(path, payload):
    if not path:
        return
    write_summary(path, payload)


def enrich_block(rows):
    block = cluster_wdl(rows)
    n = int(block["n_clusters"] or 0)
    wins = int(block["wins"] or 0)
    draws = int(block["draws"] or 0)
    k = wins + 0.5 * draws
    lo, hi = wilson_ci(k, n) if n else (0.0, 0.0)
    owns = [float(r.get("own") or 0.0) for r in rows]
    margins = [float(r.get("game_margin") or 0.0) for r in rows]
    block["wilson95"] = [lo, hi]
    block["ci_low"] = lo
    block["mean_own"] = (sum(owns) / len(owns)) if owns else 0.0
    block["cvar10_own"] = cvar10(owns)
    block["cvar10_margin"] = cvar10(margins)
    block["crashes"] = sum(1 for r in rows if r.get("crash"))
    return block


def decide_verdict(per, horizon, crashes):
    if horizon != "720":
        return False, "NO_ORACLE_GAP_PARTIAL_NOT_AUTHORITY"
    required = ["production", "frozen_6ad08fe"]
    missing = [name for name in required if name not in per]
    if missing:
        return False, "NO_ORACLE_GAP"
    if crashes:
        return False, "NO_ORACLE_GAP"
    ok = True
    for name in required:
        block = per[name]
        if int(block.get("n_clusters") or 0) < 8:
            return False, "INCONCLUSIVE_UNDERPOWERED"
        if float(block.get("ci_low") or 0.0) <= 0.5:
            ok = False
        if float(block.get("mean_cluster_margin") or 0.0) < 0:
            ok = False
    if ok:
        return True, "STRICTLY_BETTER"
    return False, "NO_ORACLE_GAP"


def write_summary(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="806-813")
    ap.add_argument(
        "--opponent", default="production,frozen_6ad08fe",
        help="Comma list: production,l0,frozen_6ad08fe",
    )
    ap.add_argument("--max-turns", type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--jsonl", default="")
    ap.add_argument("--pointer", default="")
    ap.add_argument("--experiment-id", default="")
    ap.add_argument("--candidate", default="joint",
                    choices=["joint", "l0wrap", "engine", "distill"])
    ap.add_argument("--labels", default="",
                    help="JSONL path for per-day overlay labels (engine teacher)")
    ap.add_argument("--status", default="",
                    help="Heartbeat JSON rewritten after every completed pair")
    ap.add_argument("--resume", action="store_true", default=True)
    args = ap.parse_args()
    seeds = _parse_seeds(args.seeds)
    horizon = "720" if args.max_turns is None else "partial_%d" % args.max_turns
    if args.candidate == "joint":
        default_out, default_jsonl = P2B_OUT, P2B_JSONL
    else:
        default_out, default_jsonl = TRAIN_OUT, TRAIN_JSONL
    out_path = args.out or (default_out if args.max_turns is None else SMOKE_OUT)
    jsonl_path = args.jsonl or (default_jsonl if args.max_turns is None else "")

    from src.agent.policy import agent as prod_agent
    from src.agent.l0_starter import agent as l0_agent
    from tools.micro_teacher_agent import agent as l0wrap_agent
    from tools.joint_day_teacher_agent import agent as joint_agent
    from tools.engine_day_teacher_agent import EngineDayTeacher
    from tools.overlay_distill_agent import OverlayDistillAgent
    from tools.crop_mix_search import IsolatedFileAgent

    if args.labels:
        os.environ["CHAMP_OVERLAY_LABELS"] = args.labels
    if args.candidate == "engine":
        teacher_agent = EngineDayTeacher()
    elif args.candidate == "distill":
        teacher_agent = OverlayDistillAgent()
    elif args.candidate == "joint":
        teacher_agent = joint_agent
    else:
        teacher_agent = l0wrap_agent

    opp_names = [p.strip() for p in args.opponent.split(",") if p.strip()]
    incumbent_path = os.path.join(ROOT, ".wt_champion_6ad08fe", "main.py")
    frozen = IsolatedFileAgent(incumbent_path) if "frozen_6ad08fe" in opp_names else None
    agents = {"production": prod_agent, "l0": l0_agent}
    if frozen is not None:
        agents["frozen_6ad08fe"] = frozen

    prior = load_jsonl(jsonl_path) if jsonl_path else []
    done = {_job_key(r) for r in prior} if args.resume else set()
    rows = list(prior) if args.resume else []
    expected = len(opp_names) * len(seeds) * 2
    experiment_id = (
        args.experiment_id
        or ("CHAMP-P3" if args.candidate == "distill"
            else "CHAMP-P2K" if args.candidate == "engine"
            else "CHAMP-P2B" if args.candidate == "joint"
            else "CHAMP-P2")
    )
    t0 = time.perf_counter()
    started_at = utc_now()
    interrupted = False

    def heartbeat(state, last=None, per=None, verdict=None, gap=None):
        elapsed = time.perf_counter() - t0
        n_done = len(rows)
        remaining = max(0, expected - n_done)
        rate = elapsed / max(1, n_done - len(prior)) if n_done > len(prior) else 0.0
        eta = rate * remaining if rate > 0 else None
        write_heartbeat(args.status, {
            "experiment_id": experiment_id,
            "state": state,
            "pid": os.getpid(),
            "started_at": started_at,
            "heartbeat_at": utc_now(),
            "done": n_done,
            "expected": expected,
            "resume_skipped": len(prior) if args.resume else 0,
            "last": last,
            "elapsed_s": round(elapsed, 3),
            "sec_per_new_game": round(rate, 3) if rate else None,
            "eta_s": round(eta, 1) if eta is not None else None,
            "jsonl": jsonl_path or None,
            "labels": os.environ.get("CHAMP_OVERLAY_LABELS") or None,
            "out": out_path,
            "candidate": args.candidate,
            "wide": os.environ.get("CHAMP_WIDE") == "1",
            "search_days": [
                os.environ.get("CHAMP_SEARCH_DAY_LO"),
                os.environ.get("CHAMP_SEARCH_DAY_HI"),
            ],
            "forward_days": os.environ.get("CHAMP_FORWARD_DAYS"),
            "workers": os.environ.get("CHAMP_MACRO_WORKERS"),
            "per_opponent": per,
            "verdict": verdict,
            "oracle_gap": gap,
            "resume_cmd": "rerun the same championship_oracle.py command; jsonl keys are skipped",
        })

    heartbeat("running")
    try:
        for name in opp_names:
            opp = agents[name]
            for seed in seeds:
                for cand_first in (True, False):
                    seat = 0 if cand_first else 1
                    key = (name, int(seed), int(seat))
                    if key in done:
                        print("skip vs %s s%d seat%s" % (name, seed, seat), flush=True)
                        continue
                    rec = play_pair(
                        teacher_agent, opp, seed, cand_first=cand_first,
                        max_turns=args.max_turns,
                    )
                    rec["opponent"] = name
                    rec["horizon"] = horizon
                    rows.append(rec)
                    done.add(key)
                    if jsonl_path:
                        append_jsonl(jsonl_path, rec)
                    print("oracle vs %s s%d seat%s margin=%s own=%s crash=%s" % (
                        name, seed, rec["seat"], rec["game_margin"],
                        rec["own"], rec["crash"],
                    ), flush=True)
                    per = {}
                    for opp_name in opp_names:
                        named = [r for r in rows if r.get("opponent") == opp_name]
                        if named:
                            per[opp_name] = enrich_block(named)
                    crashes = sum(1 for r in rows if r.get("crash"))
                    gap, verdict = decide_verdict(per, horizon, crashes)
                    write_summary(out_path, {
                        "experiment_id": experiment_id,
                        "verdict": verdict,
                        "oracle_gap": gap,
                        "split_decide": False,
                        "incomplete": True,
                        "opponents_requested": opp_names,
                        "per_opponent": per,
                        "horizon": horizon,
                        "n_rows": len(rows),
                        "expected_rows": expected,
                        "crashes": crashes,
                        "elapsed_s": round(time.perf_counter() - t0, 3),
                    })
                    heartbeat(
                        "running",
                        last={
                            "opponent": name,
                            "seed": int(seed),
                            "seat": int(seat),
                            "game_margin": rec.get("game_margin"),
                            "own": rec.get("own"),
                            "crash": rec.get("crash"),
                        },
                        per=per,
                        verdict=verdict,
                        gap=gap,
                    )
    except KeyboardInterrupt:
        interrupted = True
        print("interrupted; jsonl is resume-safe", flush=True)
    finally:
        try:
            from tools.engine_day_teacher import shutdown_macro_pool
            shutdown_macro_pool()
        except Exception:
            pass
        if frozen is not None:
            frozen.close()

    per = {}
    for name in opp_names:
        named = [r for r in rows if r.get("opponent") == name]
        if named:
            per[name] = enrich_block(named)
    crashes = sum(1 for r in rows if r.get("crash"))
    gap, verdict = decide_verdict(per, horizon, crashes)
    incomplete = len(rows) < expected or interrupted
    if incomplete and verdict == "STRICTLY_BETTER":
        verdict = "INCONCLUSIVE_UNDERPOWERED"
        gap = False
    payload = {
        "experiment_id": experiment_id,
        "verdict": verdict,
        "oracle_gap": gap,
        "split_decide": False,
        "incomplete": incomplete,
        "interrupted": interrupted,
        "opponents_requested": opp_names,
        "per_opponent": per,
        "horizon": horizon,
        "n_rows": len(rows),
        "expected_rows": expected,
        "seeds": seeds,
        "mean_game_margin": (
            sum(float(r["game_margin"]) for r in rows) / len(rows)
        ) if rows else 0.0,
        "cvar10_game_margin": cvar10([float(r["game_margin"]) for r in rows]),
        "crashes": crashes,
        "rows": rows,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "jsonl": jsonl_path or None,
        "note": (
            "decide() remains production fallback. Distill is forbidden while "
            "oracle_gap is false. Kill and rerun the same command to resume jsonl."
        ),
    }
    payload["candidate"] = args.candidate
    write_summary(out_path, payload)
    heartbeat("interrupted" if interrupted else "complete", per=per, verdict=verdict, gap=gap)
    pointer = args.pointer
    if pointer:
        write_summary(pointer, payload)
    elif args.candidate == "joint" and not args.out:
        pointer = os.path.join(
            ROOT, "src", "agent", "experiments", "results", "championship",
            "phase2b_oracle.json",
        )
        write_summary(pointer, payload)
    print("wrote %s verdict=%s gap=%s rows=%d/%d" % (
        out_path, verdict, gap, len(rows), expected,
    ), flush=True)
    return 130 if interrupted else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
