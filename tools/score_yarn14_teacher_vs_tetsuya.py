#!/usr/bin/env python3
"""Yarn14 body + teacher patches vs tetsuya frozen traces. Not live tetsuya."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.abspath(os.path.join(ROOT, ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.engine_plan_teacher import apply_option  # noqa: E402
from tools.obs_codec import terminal_rewards  # noqa: E402
from tools.teacher_vs_replay import file_replay_agent  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent  # noqa: E402

YARN14 = os.path.join(PARENT, ".wt_yarn_herd14", "dist", "yarn-herd14-on", "main.py")
SRC = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "falsify_yarn14_vs_tetsuya8.json",
)
OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "yarn14_teacher_vs_tetsuya8.json",
)
OPTIONS = (
    "production_continuation",
    "expand_land_engine_min_cash",
    "fert_dump_pref",
)


def _key(option, episode_id):
    return "%s|%s" % (option, episode_id)


def run_one(option, replay_path, replay_seat, seed):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    opp = file_replay_agent(replay_path, replay_seat)
    rec = {
        "option": option,
        "body": "yarn14",
        "replay_path": replay_path,
        "replay_seat": int(replay_seat),
        "replay_seed": seed,
        "crash": False,
        "not_live_tetsuya": True,
    }
    try:
        with IsolatedFileAgent(YARN14) as yarn:
            yarn.reset()

            def teacher(obs, cfg):
                raw = yarn(obs, cfg)
                if option == "production_continuation":
                    return raw
                try:
                    return apply_option(option, raw, obs)
                except Exception:
                    return raw

            env = make("kaggriculture", configuration=(
                {"seed": int(seed)} if seed is not None else {}
            ))
            env.run([opp, teacher])
            rewards = terminal_rewards(env)
            rec["candidate_reward"] = float(rewards[1])
            rec["opponent_reward"] = float(rewards[0])
            rec["status_candidate"] = str(env.state[1].status)
            rec["game_margin"] = rec["candidate_reward"] - rec["opponent_reward"]
            rec["win"] = rec["game_margin"] > 0
            rec["crash"] = rec["status_candidate"] not in ("ACTIVE", "DONE", "INACTIVE")
    except Exception as exc:
        rec["crash"] = True
        rec["error"] = "%s: %s" % (type(exc).__name__, exc)
        rec["game_margin"] = 0.0
        rec["win"] = False
    return rec


def main():
    with open(SRC, encoding="utf-8") as fh:
        src = json.load(fh)
    jobs = []
    for option in OPTIONS:
        for game in src.get("games") or []:
            jobs.append((option, game))
    done = {}
    rows = []
    if os.path.isfile(OUT):
        with open(OUT, encoding="utf-8") as fh:
            prev = json.load(fh)
        for row in prev.get("games") or []:
            done[_key(row.get("option"), row.get("episode_id"))] = row
            rows.append(row)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n_total = len(jobs)
    for index, (option, game) in enumerate(jobs, 1):
        k = _key(option, game["episode_id"])
        if k in done and not done[k].get("crash"):
            print("skip %s %s %d/%d" % (option, game["episode_id"], index, n_total), flush=True)
            continue
        print("score yarn14+%s ep=%s %d/%d" % (
            option, game["episode_id"], index, n_total,
        ), flush=True)
        rec = run_one(
            option, game["replay_path"], game["replay_seat"],
            game.get("replay_seed"),
        )
        rec["episode_id"] = game["episode_id"]
        rec["index"] = index
        rec["n_total"] = n_total
        rows = [row for row in rows if _key(row.get("option"), row.get("episode_id")) != k]
        rows.append(rec)
        done[k] = rec
        payload = {
            "kind": "yarn14_teacher_vs_tetsuya",
            "warning": "Winning a frozen trace is not beating live tetsuya.",
            "n_done": len(done),
            "n_total": n_total,
            "crashes": sum(1 for row in rows if row.get("crash")),
            "games": rows,
        }
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        if rec.get("crash"):
            print("crash", option, game["episode_id"], flush=True)
            return 1
    by_opt = {}
    for row in rows:
        by_opt.setdefault(row["option"], []).append(row)
    summary = [
        {
            "option": option,
            "n": len(group),
            "wins": sum(1 for row in group if row.get("win")),
            "mean_margin": sum(float(row.get("game_margin") or 0) for row in group) / max(1, len(group)),
        }
        for option, group in by_opt.items()
    ]
    payload = {
        "kind": "yarn14_teacher_vs_tetsuya",
        "warning": "Winning a frozen trace is not beating live tetsuya.",
        "n_done": n_total,
        "n_total": n_total,
        "crashes": 0,
        "by_option": summary,
        "games": rows,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote", OUT, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
