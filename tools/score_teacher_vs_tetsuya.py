#!/usr/bin/env python3
"""Checkpointed teacher vs tetsuya frozen traces. Not live tetsuya. Not 19100."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.engine_plan_teacher import OPTION_NAMES, make_teacher  # noqa: E402
from tools.obs_codec import terminal_rewards  # noqa: E402
from tools.teacher_vs_replay import file_replay_agent  # noqa: E402

OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "teacher_vs_tetsuya8.json",
)
SRC = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "falsify_yarn14_vs_tetsuya8.json",
)
# Withhold last: already known to collapse vs pass.
ORDER = (
    "production_continuation",
    "expand_land_engine_min_cash",
    "fert_dump_pref",
    "fert_withhold",
)


def _key(option, episode_id, candidate_first):
    return "%s|%s|%s" % (option, episode_id, int(bool(candidate_first)))


def run_one(option_name, replay_path, replay_seat, candidate_first, seed):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    teacher = make_teacher(option_name)
    reset = getattr(teacher, "reset_sessions", None)
    if callable(reset):
        reset()
    opp = file_replay_agent(replay_path, replay_seat)
    rec = {
        "option": option_name,
        "replay_path": replay_path,
        "replay_seat": int(replay_seat),
        "candidate_first": bool(candidate_first),
        "replay_seed": seed,
        "crash": False,
        "not_live_tetsuya": True,
    }
    try:
        cfg = {}
        if seed is not None:
            cfg["seed"] = int(seed)
        env = make("kaggriculture", configuration=cfg)
        agents = [teacher, opp] if candidate_first else [opp, teacher]
        env.run(agents)
        rewards = terminal_rewards(env)
        if candidate_first:
            rec["candidate_reward"] = float(rewards[0])
            rec["opponent_reward"] = float(rewards[1])
            rec["status_candidate"] = str(env.state[0].status)
        else:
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
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--skip-withhold", action="store_true")
    args = ap.parse_args()
    src_path, out_path = args.src, args.out
    order = ORDER
    if args.skip_withhold:
        order = tuple(name for name in ORDER if name != "fert_withhold")
    with open(src_path, encoding="utf-8") as fh:
        src = json.load(fh)
    jobs = []
    for option in order:
        if option not in OPTION_NAMES:
            continue
        for game in src.get("games") or []:
            jobs.append({
                "option": option,
                "episode_id": game["episode_id"],
                "replay_path": game["replay_path"],
                "replay_seat": game["replay_seat"],
                "candidate_first": False,
                "replay_seed": game.get("replay_seed"),
            })
    done = {}
    rows = []
    if os.path.isfile(out_path):
        with open(out_path, encoding="utf-8") as fh:
            prev = json.load(fh)
        for row in prev.get("games") or []:
            done[_key(row.get("option"), row.get("episode_id"),
                      row.get("candidate_first"))] = row
            rows.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    n_total = len(jobs)
    for index, job in enumerate(jobs, 1):
        k = _key(job["option"], job["episode_id"], job["candidate_first"])
        if k in done and not done[k].get("crash"):
            print("skip %s %s %d/%d" % (
                job["option"], job["episode_id"], index, n_total,
            ), flush=True)
            continue
        print("score %s ep=%s %d/%d" % (
            job["option"], job["episode_id"], index, n_total,
        ), flush=True)
        rec = run_one(
            job["option"], job["replay_path"], job["replay_seat"],
            job["candidate_first"], job["replay_seed"],
        )
        rec["episode_id"] = job["episode_id"]
        rec["index"] = index
        rec["n_total"] = n_total
        rows = [row for row in rows if _key(
            row.get("option"), row.get("episode_id"),
            row.get("candidate_first"),
        ) != k]
        rows.append(rec)
        done[k] = rec
        payload = {
            "kind": "teacher_vs_replay_battery",
            "warning": "Winning a frozen trace is not beating that team's live policy.",
            "src": src_path,
            "n_done": len(done),
            "n_total": n_total,
            "crashes": sum(1 for row in rows if row.get("crash")),
            "games": rows,
        }
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        if rec.get("crash"):
            print("crash", job["option"], job["episode_id"], flush=True)
            return 1
    by_opt = {}
    for row in rows:
        by_opt.setdefault(row["option"], []).append(row)
    summary = []
    for option, group in by_opt.items():
        wins = sum(1 for row in group if row.get("win"))
        mean_m = sum(float(row.get("game_margin") or 0) for row in group) / max(1, len(group))
        summary.append({
            "option": option,
            "n": len(group),
            "wins": wins,
            "mean_margin": mean_m,
        })
    payload = {
        "kind": "teacher_vs_replay_battery",
        "warning": "Winning a frozen trace is not beating that team's live policy.",
        "src": src_path,
        "n_done": n_total,
        "n_total": n_total,
        "crashes": 0,
        "by_option": summary,
        "games": rows,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote", out_path, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
