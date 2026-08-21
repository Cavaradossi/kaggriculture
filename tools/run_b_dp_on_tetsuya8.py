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
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode  # noqa: E402
from tools.d1_teacher_gap_eval import (  # noqa: E402
    compile_teacher_with_factory,
    compare_teacher_vs_control,
)

# Absolute path to the SAME battery A used (lives in the main repo's replay dir).
BATTERY = (
    "D:/project/Kaggriculture/.wt_oracle_frontier/src/agent/experiments/"
    "results/oracle_above_frontier/falsify_yarn14_vs_tetsuya8.json"
)
OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "d1_teacher_gap",
    "battery_tetsuya8_dp_eval.json",
)


def file_replay_agent(path, seat):
    """1:1 replica of A's tools/teacher_vs_replay.file_replay_agent."""
    replay = load_episode(path)
    seat = int(seat)
    canned = []
    for row in replay.get("steps") or []:
        if not isinstance(row, list) or seat >= len(row):
            canned.append({"farmer": ["PASS"], "hands": [], "market": []})
            continue
        item = row[seat] or {}
        action = item.get("action")
        canned.append(
            action if isinstance(action, dict)
            else {"farmer": ["PASS"], "hands": [], "market": []}
        )

    def agent(obs, _config):
        try:
            step = int((obs or {}).get("step", 0) or 0)
        except (TypeError, ValueError):
            step = 0
        if 0 <= step < len(canned):
            return canned[step]
        return {"farmer": ["PASS"], "hands": [], "market": []}

    return agent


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--battery", default=BATTERY)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--days", default="6-28")
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0,
                    help="0 = all episodes; N = first N only (smoke)")
    ap.add_argument("--harness", default="b_dp_tetsuya8_v1")
    args = ap.parse_args()

    days = _parse_days(args.days)
    with open(args.battery, encoding="utf-8") as fh:
        battery = json.load(fh)
    jobs = list(battery.get("games") or [])
    if args.limit:
        jobs = jobs[: args.limit]

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    done = {}
    rows = []
    if os.path.isfile(args.out):
        prev = json.load(open(args.out, encoding="utf-8"))
        if prev.get("harness") == args.harness:
            for row in prev.get("games") or []:
                done[str(row.get("episode_id"))] = row
                rows.append(row)
        else:
            rows = []

    n_total = len(jobs)
    for index, game in enumerate(jobs, 1):
        epid = str(game["episode_id"])
        if epid in done and not done[epid].get("crash"):
            print("skip", epid, index, "/", n_total, flush=True)
            continue
        path = game["replay_path"]
        seat = int(game["replay_seat"])
        seed = game.get("replay_seed")
        print("DP compile ep=%s seat=%s seed=%s %d/%d" % (epid, seat, seed, index, n_total), flush=True)

        def factory(p=path, s=seat):
            return file_replay_agent(p, s)

        teacher = compile_teacher_with_factory(
            seed, "tetsuya8:%s" % seat, factory,
            days=days, beam=args.beam, candidate_first=False,
        )
        best_plan = tuple((int(d), str(n)) for d, n in teacher["best"]["plan"])
        row = compare_teacher_vs_control(
            seed, factory, best_plan, candidate_first=False,
        )
        row["episode_id"] = game["episode_id"]
        row["replay_path"] = path
        row["replay_seat"] = seat
        row["index"] = index
        row["n_total"] = n_total
        row["best_plan"] = teacher["best"]["plan"]
        rows = [r for r in rows if str(r.get("episode_id")) != epid]
        rows.append(row)
        done[epid] = row

        deltas = [r["delta_margin"] for r in rows]
        payload = {
            "kind": "b_dp_teacher_gap_on_tetsuya8",
            "harness": args.harness,
            "warning": "Winning a frozen trace is not beating that team's live policy.",
            "battery": args.battery,
            "days": list(days),
            "beam_width": args.beam,
            "option_names": teacher.get("option_names"),
            "n_done": len(done),
            "n_total": n_total,
            "crashes": sum(1 for r in rows if r.get("candidate_crash") or r.get("control_crash")),
            "wins": sum(1 for d in deltas if d > 0),
            "draws": sum(1 for d in deltas if d == 0),
            "losses": sum(1 for d in deltas if d < 0),
            "mean_delta_margin": (sum(deltas) / len(deltas)) if deltas else 0.0,
            "mean_candidate_margin": (
                sum(float(r["candidate_margin"]) for r in rows) / len(rows)
            ) if rows else 0.0,
            "mean_control_margin": (
                sum(float(r["control_margin"]) for r in rows) / len(rows)
            ) if rows else 0.0,
            "games": rows,
        }
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        print("  delta=%.1f cand=%.1f ctrl=%.1f crash=%s" % (
            row["delta_margin"], row["candidate_margin"], row["control_margin"],
            row.get("candidate_crash") or row.get("control_crash")), flush=True)
    print("wrote", args.out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
