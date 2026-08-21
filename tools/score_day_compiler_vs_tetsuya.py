#!/usr/bin/env python3
"""Day-boundary compiler vs frozen tetsuya traces. Not live tetsuya. Not 19100."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.day_boundary_compiler import play_compiled_episode  # noqa: E402
from tools.teacher_vs_replay import file_replay_agent  # noqa: E402

OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "day_compiler_vs_tetsuya8_nested_tail.json",
)
SRC = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "falsify_yarn14_vs_tetsuya8.json",
)


def main():
    with open(SRC, encoding="utf-8") as fh:
        src = json.load(fh)
    jobs = list(src.get("games") or [])
    rows = []
    done = {}
    prev_harness = ""
    if os.path.isfile(OUT):
        with open(OUT, encoding="utf-8") as fh:
            prev = json.load(fh)
        prev_harness = str(prev.get("harness") or "")
        if prev_harness != "nested_tail_v1":
            prev = {"games": []}
        for row in prev.get("games") or []:
            done[str(row.get("episode_id"))] = row
            rows.append(row)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n_total = len(jobs)
    for index, game in enumerate(jobs, 1):
        epid = str(game["episode_id"])
        if epid in done and not done[epid].get("crash"):
            print("skip", epid, index, "/", n_total, flush=True)
            continue
        print("score compiler ep=%s %d/%d" % (epid, index, n_total), flush=True)
        path = game["replay_path"]
        seat = int(game["replay_seat"])
        seed = game.get("replay_seed")

        def factory(p=path, s=seat):
            return file_replay_agent(p, s)

        rec = play_compiled_episode(
            seed, factory, candidate_first=False,
            log=lambda msg: print(msg, flush=True),
        )
        rec["episode_id"] = game["episode_id"]
        rec["replay_path"] = path
        rec["replay_seat"] = seat
        rec["index"] = index
        rec["n_total"] = n_total
        rows = [row for row in rows if str(row.get("episode_id")) != epid]
        rows.append(rec)
        done[epid] = rec
        wins = sum(1 for row in rows if row.get("win") and not row.get("crash"))
        payload = {
            "kind": "day_compiler_vs_replay_battery",
            "harness": "nested_tail_v1",
            "warning": "Winning a frozen trace is not beating that team's live policy.",
            "src": SRC,
            "n_done": len(done),
            "n_total": n_total,
            "crashes": sum(1 for row in rows if row.get("crash")),
            "wins": wins,
            "mean_margin": (
                sum(float(row.get("game_margin") or 0) for row in rows) / len(rows)
                if rows else 0.0
            ),
            "games": rows,
        }
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        print("score", rec.get("game_margin"), "win", rec.get("win"),
              "crash", rec.get("crash"), flush=True)
        if rec.get("crash"):
            print("crash", epid, rec.get("status_candidate"), flush=True)
    print("wrote", OUT, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
