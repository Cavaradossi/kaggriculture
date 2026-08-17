#!/usr/bin/env python3
"""CHAMP-P5 720 train wrapper. Run only after probes improve ranking/regret."""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Reuse P3 three-block runner with a beam candidate by monkeypatching pairs.
from tools.championship_p3_confirm import (  # noqa: E402
    PAIRS, assemble, incumbent_path, load_jsonl, append_jsonl, play_pair,
    utc_now, write_heartbeat, write_summary, _job_key,
)
from tools.reverify_survivor import _parse_seeds  # noqa: E402
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1110-1117")
    ap.add_argument("--split", default="train")
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--score-kind", default="A")
    ap.add_argument("--jsonl", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--status", default="")
    args = ap.parse_args()
    results = os.path.join(ROOT, "src", "agent", "experiments", "results", "championship")
    jsonl_path = args.jsonl or os.path.join(results, "phase5_train.jsonl")
    out_path = args.out or os.path.join(results, "phase5_train.json")
    status_path = args.status or os.path.join(results, "phase5_train_status.json")
    from src.agent.policy import agent as prod_agent
    from tools.daily_beam_agent import DailyBeamTeacher
    from tools.crop_mix_search import IsolatedFileAgent

    beam = DailyBeamTeacher(depth=args.depth, beam=args.beam, score_kind=args.score_kind)
    frozen = IsolatedFileAgent(incumbent_path())
    agents = {"lookup": beam, "production": prod_agent, "frozen": frozen}
    # Pair names stay lookup_* so assemble() works; candidate is the beam teacher.
    seeds = _parse_seeds(args.seeds)
    expected = len(PAIRS) * len(seeds) * 2
    prior = load_jsonl(jsonl_path)
    done = {_job_key(r) for r in prior}
    rows = list(prior)
    t0 = time.perf_counter()

    def heartbeat(state, last=None, payload=None):
        write_heartbeat(status_path, {
            "experiment_id": "CHAMP-P5",
            "state": state,
            "pid": os.getpid(),
            "heartbeat_at": utc_now(),
            "done": len(rows),
            "expected": expected,
            "last": last,
            "elapsed_s": round(time.perf_counter() - t0, 3),
            "jsonl": jsonl_path,
            "out": out_path,
            "watch_cmd": "python tools/championship_status.py %s" % status_path,
            "resume_cmd": "python tools/championship_p5_train.py --seeds %s --jsonl %s" % (
                args.seeds, jsonl_path,
            ),
            "verdict": (payload or {}).get("verdict"),
            "note": "Do not run until CHAMP-P5 probes improve ranking/regret.",
        })

    heartbeat("running")
    try:
        from tools.championship_p3_confirm import pair_agents
        for pair in PAIRS:
            cand, opp = pair_agents(agents, pair)
            for seed in seeds:
                for cand_first in (True, False):
                    seat = 0 if cand_first else 1
                    key = (pair, int(seed), int(seat))
                    if key in done:
                        continue
                    rec = play_pair(cand, opp, seed, cand_first=cand_first)
                    rec["pair"] = pair
                    rec["horizon"] = "720"
                    rows.append(rec)
                    done.add(key)
                    append_jsonl(jsonl_path, rec)
                    payload = assemble(rows, seeds, "confirm_min", False, 8)
                    payload["experiment_id"] = "CHAMP-P5"
                    write_summary(out_path, payload)
                    heartbeat("running", last=key, payload=payload)
                    print("%s s%d seat%s margin=%s" % (
                        pair, seed, rec["seat"], rec["game_margin"],
                    ), flush=True)
    finally:
        frozen.close()
    payload = assemble(rows, seeds, args.split if args.split != "train" else "confirm_min",
                       False, 8)
    payload["experiment_id"] = "CHAMP-P5"
    payload["incomplete"] = len(rows) < expected
    write_summary(out_path, payload)
    heartbeat("complete", payload=payload)
    print("wrote %s verdict=%s" % (out_path, payload.get("verdict")))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
