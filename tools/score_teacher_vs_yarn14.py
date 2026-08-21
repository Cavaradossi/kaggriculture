#!/usr/bin/env python3
"""Teacher vs frozen yarn14 on unread seeds 19100-19103. Not an upload gate."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.abspath(os.path.join(ROOT, ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.engine_plan_teacher import make_teacher  # noqa: E402
from tools.obs_codec import terminal_rewards  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent  # noqa: E402

YARN14 = os.path.join(PARENT, ".wt_yarn_herd14", "dist", "yarn-herd14-on", "main.py")
OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "teacher_vs_yarn14_19100.json",
)
SEEDS = (19100, 19101, 19102, 19103)
OPTIONS = (
    "production_continuation",
    "expand_land_engine_min_cash",
    "fert_dump_pref",
)


def _key(option, seed, teacher_first):
    return "%s|%s|%s" % (option, seed, int(bool(teacher_first)))


def run_one(option, seed, teacher_first):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    teacher = make_teacher(option)
    reset = getattr(teacher, "reset_sessions", None)
    rec = {
        "option": option,
        "seed": int(seed),
        "teacher_first": bool(teacher_first),
        "crash": False,
        "not_upload": True,
    }
    try:
        if callable(reset):
            reset()
        with IsolatedFileAgent(YARN14) as yarn:
            yarn.reset()
            env = make("kaggriculture", configuration={"seed": int(seed)})
            agents = [teacher, yarn] if teacher_first else [yarn, teacher]
            env.run(agents)
            rewards = terminal_rewards(env)
            if teacher_first:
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
    if not os.path.isfile(YARN14):
        raise SystemExit("missing yarn14 dist %s" % YARN14)
    jobs = []
    for option in OPTIONS:
        for seed in SEEDS:
            for teacher_first in (True, False):
                jobs.append((option, seed, teacher_first))
    done = {}
    rows = []
    if os.path.isfile(OUT):
        with open(OUT, encoding="utf-8") as fh:
            prev = json.load(fh)
        for row in prev.get("games") or []:
            done[_key(row.get("option"), row.get("seed"),
                      row.get("teacher_first"))] = row
            rows.append(row)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n_total = len(jobs)
    for index, (option, seed, teacher_first) in enumerate(jobs, 1):
        k = _key(option, seed, teacher_first)
        if k in done and not done[k].get("crash"):
            print("skip %s seed=%s first=%s %d/%d" % (
                option, seed, teacher_first, index, n_total,
            ), flush=True)
            continue
        print("score %s seed=%s first=%s %d/%d" % (
            option, seed, teacher_first, index, n_total,
        ), flush=True)
        rec = run_one(option, seed, teacher_first)
        rec["index"] = index
        rec["n_total"] = n_total
        rows = [row for row in rows if _key(
            row.get("option"), row.get("seed"), row.get("teacher_first"),
        ) != k]
        rows.append(rec)
        done[k] = rec
        payload = {
            "kind": "teacher_vs_yarn14",
            "seeds": list(SEEDS),
            "n_done": len(done),
            "n_total": n_total,
            "crashes": sum(1 for row in rows if row.get("crash")),
            "games": rows,
        }
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        if rec.get("crash"):
            print("crash", option, seed, flush=True)
            return 1
    from collections import defaultdict
    groups = defaultdict(list)
    for row in rows:
        groups[row["option"]].append(row)
    summary = []
    for option, group in groups.items():
        wins = sum(1 for row in group if row.get("win"))
        mean_m = sum(float(row.get("game_margin") or 0) for row in group) / max(1, len(group))
        summary.append({"option": option, "n": len(group), "wins": wins, "mean_margin": mean_m})
    payload = {
        "kind": "teacher_vs_yarn14",
        "seeds": list(SEEDS),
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
