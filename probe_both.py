#!/usr/bin/env python3
"""Capture BOTH seats' per-day land/sales/fertilizer in one engine run, on a
seed, for direct tetsuya-vs-us behavioral diff. Pure verification.
Subject to edit per diagnosis.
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

CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMALS = ("COW", "GOOSE", "SHEEP")


def seat_land(env, player):
    obs = env.state[player].observation
    farms = obs.get("farms")
    f = farms[player]
    tiles = f.get("tiles") or []
    flat = []
    for row in tiles:
        if isinstance(row, list):
            flat.extend(row)
        else:
            flat.append(row)
    by_crop = {}
    fert_tiles = 0
    day = int(obs.get("day", 0))
    for t in flat:
        if not isinstance(t, dict):
            continue
        crop = t.get("crop")
        by_crop[crop] = by_crop.get(crop, 0) + 1
        if int(t.get("fertilized_until_day", 0) or 0) >= day:
            fert_tiles += 1
    return by_crop, fert_tiles


def seat_shed(env, player):
    obs = env.state[player].observation
    priv = obs.get("private") or {}
    return priv.get("shed") or {}


def seat_market(env, player):
    obs = env.state[player].observation
    # market actions are taken at the PREVIOUS step; we read the action from env
    return None


def run_seed(seed, game):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    our_seat = 1
    traj = []
    last = -1
    tetsuya_mkt = {}  # day -> {SELL_X: qty}  (orders taken DURING that day)
    our_mkt = {}
    step = 0
    while not env.done:
        obs0, obs1 = env.state[0].observation, env.state[1].observation
        cfg = env.configuration
        a0 = opp(obs0, cfg)
        a1 = act_with_intent(obs1, cfg, {}, player=our_seat)
        d0 = int(obs0.get("day", 0)) if isinstance(obs0, dict) else int(getattr(obs0, "day", 0))
        d1 = int(obs1.get("day", 0)) if isinstance(obs1, dict) else int(getattr(obs1, "day", 0))
        # record market actions taken THIS step (by each seat), keyed by the day
        # those orders belong to (the observation's day)
        m0 = (a0.get("market") or []) if isinstance(a0, dict) else []
        m1 = (a1.get("market") or []) if isinstance(a1, dict) else []
        for row in m0:
            if isinstance(row, list) and len(row) >= 3:
                tetsuya_mkt.setdefault(d0, {}).setdefault("%s_%s" % (row[0], row[1]), 0)
                tetsuya_mkt[d0]["%s_%s" % (row[0], row[1])] += int(row[2])
        for row in m1:
            if isinstance(row, list) and len(row) >= 3:
                our_mkt.setdefault(d1, {}).setdefault("%s_%s" % (row[0], row[1]), 0)
                our_mkt[d1]["%s_%s" % (row[0], row[1])] += int(row[2])
        env.step([a0, a1])
        step += 1
        ob1 = env.state[our_seat].observation
        day = int(ob1.get("day", 0)) if isinstance(ob1, dict) else int(getattr(ob1, "day", 0))
        if day != last:
            # the just-completed day is `last` (the previous value); its market
            # orders are in tetsuya_mkt[last]/our_mkt[last].
            prev = last
            last = day
            b0, f0 = seat_land(env, 0)
            b1, f1 = seat_land(env, 1)
            s0 = seat_shed(env, 0)
            s1 = seat_shed(env, 1)
            def money(p):
                fm = env.state[0].observation.get("farms")
                f = fm[p]
                return float(f.get("money", 0) if isinstance(f, dict) else getattr(f, "money", 0))
            traj.append({
                "day": day,
                "tetsuya_money": round(money(0), 0),
                "our_money": round(money(1), 0),
                "tetsuya_land": b0,
                "our_land": b1,
                "tetsuya_fert_tiles": f0,
                "our_fert_tiles": f1,
                "tetsuya_fert_shed": s0.get("FERTILIZER", 0),
                "our_fert_shed": s1.get("FERTILIZER", 0),
                "tetsuya_mkt": dict(tetsuya_mkt.get(prev, {})),
                "our_mkt": dict(our_mkt.get(prev, {})),
            })
    from tools.obs_codec import terminal_rewards
    rew = terminal_rewards(env)
    return {
        "seed": seed,
        "trajectory": traj,
        "candidate_reward": float(rew[our_seat]),
        "opponent_reward": float(rew[0]),
        "final_margin": float(rew[our_seat] - rew[0]),
        "steps": step,
    }


def main():
    src = json.load(open(SRC))
    games = {g["replay_seed"]: g for g in src["games"]}
    seeds = [79121154, 745845701]  # losing, winning
    for seed in seeds:
        g = games.get(seed)
        print("PROBE both seats seed", seed, flush=True)
        t0 = datetime.datetime.now()
        res = run_seed(seed, g)
        dt = (datetime.datetime.now() - t0).total_seconds()
        res["elapsed_s"] = dt
        outp = os.path.join(OUTDIR, "probe_both_%d.json" % seed)
        with open(outp, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
        print("PROBE seed", seed, "margin", round(res["final_margin"], 1),
              "elapsed", round(dt, 1), "s ->", outp, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
