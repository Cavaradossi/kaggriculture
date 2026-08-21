#!/usr/bin/env python3
"""Failure-mode probe: run pure production agent vs tetsuya replay, capture
per-day economic trajectory + private-state snapshots for losing/winning seeds.
Pure verification; no production changes. Subject to edit per diagnosis.
"""
from __future__ import annotations
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from tools.day_boundary_compiler import act_with_intent
from tools.teacher_vs_replay import file_replay_agent

SRC = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/falsify_yarn14_vs_tetsuya8.json")
OUTDIR = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier")

SEEDS = [79121154, 745845701]  # 79121154=losing, 745845701=winning


def get_money(env, player):
    obs = env.state[0].observation
    farms = obs.get("farms") if isinstance(obs, dict) else getattr(obs, "farms", None)
    farm = farms[player]
    if isinstance(farm, dict):
        return float(farm.get("money", 0) or 0)
    return float(getattr(farm, "money", 0) or 0)


def get_private(env, player):
    obs = env.state[player].observation
    if isinstance(obs, dict):
        return obs.get("private")
    return getattr(obs, "private", None)


def shrink(o, depth=0, maxlen=6):
    """Truncate big structures for safe JSON dump."""
    if isinstance(o, dict):
        return {k: shrink(v, depth + 1, maxlen) for k, v in list(o.items())[:50]}
    if isinstance(o, (list, tuple)):
        head = [shrink(v, depth + 1, maxlen) for v in o[:maxlen]]
        if len(o) > maxlen:
            head.append("...<%d total>" % len(o))
        return head
    if isinstance(o, (int, float, str, bool)) or o is None:
        return o
    return str(o)[:120]


def summarize_private(priv):
    if priv is None:
        return None
    out = {}
    if isinstance(priv, dict):
        for k, v in priv.items():
            if isinstance(v, list):
                out[k] = {"__len__": len(v)}
                if v and isinstance(v[0], dict):
                    out[k]["sample0_keys"] = list(v[0].keys())[:20]
            elif isinstance(v, dict):
                out[k] = {"__keys__": list(v.keys())[:20]}
            else:
                out[k] = v
    return out


def run_seed(seed, game):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    intent = {}  # pure production
    traj = []
    priv_dumps = {}
    last_day = -1
    our_seat = 1  # candidate_first=False
    step = 0
    dump_days = {1, 8, 15, 22, 29}
    while not env.done:
        obs0, obs1 = env.state[0].observation, env.state[1].observation
        cfg = env.configuration
        a0 = opp(obs0, cfg)
        a1 = act_with_intent(obs1, cfg, intent, player=our_seat)
        env.step([a0, a1])
        step += 1
        # read day/hour from our seat obs
        ob1 = env.state[our_seat].observation
        if isinstance(ob1, dict):
            day = int(ob1.get("day", 0)); hour = int(ob1.get("hour", 0))
        else:
            day = int(getattr(ob1, "day", 0)); hour = int(getattr(ob1, "hour", 0))
        if day != last_day:
            last_day = day
            traj.append({
                "day": day,
                "our_money": round(get_money(env, our_seat), 1),
                "opp_money": round(get_money(env, 1 - our_seat), 1),
                "margin": round(get_money(env, our_seat) - get_money(env, 1 - our_seat), 1),
            })
            if day in dump_days:
                priv = get_private(env, our_seat)
                priv_dumps[str(day)] = shrink(priv)
    # terminal rewards
    from tools.obs_codec import terminal_rewards
    rew = terminal_rewards(env)
    return {
        "seed": seed,
        "trajectory": traj,
        "private_dump": priv_dumps,
        "private_keys_summary": summarize_private(get_private(env, our_seat)),
        "candidate_reward": float(rew[our_seat]),
        "opponent_reward": float(rew[1 - our_seat]),
        "final_margin": float(rew[our_seat] - rew[1 - our_seat]),
        "steps": step,
    }


def main():
    src = json.load(open(SRC, encoding="utf-8"))
    games = {g["replay_seed"]: g for g in src["games"]}
    for seed in SEEDS:
        g = games.get(seed)
        if not g:
            print("NO GAME for seed", seed, flush=True)
            continue
        print("PROBE seed", seed, "replay", g["replay_path"], "seat", g["replay_seat"], flush=True)
        t0 = datetime.datetime.now()
        res = run_seed(seed, g)
        dt = (datetime.datetime.now() - t0).total_seconds()
        res["elapsed_s"] = dt
        outp = os.path.join(OUTDIR, "probe_traj_%d.json" % seed)
        with open(outp, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2, ensure_ascii=False)
        print("PROBE seed", seed, "final_margin", round(res["final_margin"], 1),
              "elapsed", round(dt, 1), "s ->", outp, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
