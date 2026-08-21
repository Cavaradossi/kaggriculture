"""Throwaway validation: run the day-boundary teacher on ONE tetsuya trace.

Confirms the pipeline (kaggle_environments + production agent + replay traces)
executes on this Windows box and reports per-game wall time. Not a committed
artifact. Run from the .wt_oracle_frontier worktree.
"""
import os
import sys
import time
import json

sys.path.insert(0, os.getcwd())

from tools.day_boundary_compiler import play_compiled_episode
from tools.teacher_vs_replay import file_replay_agent

SRC = os.path.join(
    "src", "agent", "experiments", "results",
    "oracle_above_frontier", "falsify_yarn14_vs_tetsuya8.json",
)


def main():
    src = json.load(open(SRC, encoding="utf-8"))
    g = src["games"][0]
    print("GAME0", g["episode_id"], g["replay_path"], g["replay_seat"],
          g.get("replay_seed"), flush=True)

    def factory():
        return file_replay_agent(g["replay_path"], int(g["replay_seat"]))

    t = time.time()
    rec = play_compiled_episode(g.get("replay_seed"), factory, candidate_first=False)
    print("ELAPSED", round(time.time() - t, 1), "s", flush=True)
    print("game_margin", rec.get("game_margin"), "win", rec.get("win"),
          "crash", rec.get("crash"), "status", rec.get("status_candidate"),
          flush=True)
    print("chosen_by_day",
          json.dumps(rec.get("chosen_by_day"), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
