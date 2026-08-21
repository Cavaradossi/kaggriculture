#!/usr/bin/env python3
"""Surplus-sell probe: isolate WHICH sellable product is the farm-killer.
Variants (per losing seed, same tetsuya opponent as pure baseline):
  A: sell GRAIN surplus only (wheat kept 50% reserve, other grain 0 reserve), NO fert sell
  B: sell FERT surplus only (keep 50% reserve), NO grain sell
  C: sell BOTH surplus (wheat 50%, fert 50%, other grain 0)
Compare vs pure production. Goal: find a safe surplus policy that captures cash
without starving the farm. Pure verification; no production change.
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
SEEDS = [79121154, 959074148, 283295489, 1477989158]
MAX_ORDERS = 10

GRAIN = ("WHEAT", "CARROT", "TOMATO", "MELON", "STRAWBERRY")


def get_money(env, player):
    obs = env.state[0].observation
    farms = obs.get("farms") if isinstance(obs, dict) else getattr(obs, "farms", None)
    farm = farms[player]
    if isinstance(farm, dict):
        return float(farm.get("money", 0) or 0)
    return float(getattr(farm, "money", 0) or 0)


def augment(action, obs, policy):
    a = dict(action)
    mkt = list(a.get("market") or [])
    priv = obs.get("private") if isinstance(obs, dict) else getattr(obs, "private", None)
    shed = (priv or {}).get("shed") or {}
    for prod in GRAIN:
        if not policy.get("grain"):
            continue
        qty = int(shed.get(prod, 0) or 0)
        if qty <= 0:
            continue
        reserve = 0
        if prod == "WHEAT":
            reserve = int(qty * policy.get("wheat_reserve_frac", 0.5))
        sell = qty - reserve
        if sell > 0 and len(mkt) + 1 <= MAX_ORDERS:
            mkt.append(["SELL", prod, sell])
    if policy.get("fert"):
        qty = int(shed.get("FERTILIZER", 0) or 0)
        if qty > 0:
            reserve = int(qty * policy.get("fert_reserve_frac", 0.5))
            sell = qty - reserve
            if sell > 0 and len(mkt) + 1 <= MAX_ORDERS:
                mkt.append(["SELL", "FERTILIZER", sell])
    a["market"] = mkt
    return a


def run_seed(seed, game, policy):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    our_seat = 1
    intent = {}
    last_day = -1
    traj = []
    step = 0
    while not env.done:
        obs0, obs1 = env.state[0].observation, env.state[1].observation
        cfg = env.configuration
        a0 = opp(obs0, cfg)
        a1 = act_with_intent(obs1, cfg, intent, player=our_seat)
        if policy:
            a1 = augment(a1, obs1, policy)
        env.step([a0, a1])
        step += 1
        ob1 = env.state[our_seat].observation
        day = int(ob1.get("day", 0)) if isinstance(ob1, dict) else int(getattr(ob1, "day", 0))
        if day != last_day:
            last_day = day
            traj.append({
                "day": day,
                "our_money": round(get_money(env, our_seat), 0),
                "margin": round(get_money(env, our_seat) - get_money(env, 1 - our_seat), 0),
            })
    from tools.obs_codec import terminal_rewards
    rew = terminal_rewards(env)
    return {"seed": seed, "final_margin": float(rew[our_seat] - rew[1 - our_seat]),
            "candidate_reward": float(rew[our_seat]), "trajectory": traj, "steps": step}


POLICIES = {
    "pure": None,
    "A_grain_surplus": {"grain": True, "wheat_reserve_frac": 0.5, "fert": False},
    "B_fert_surplus": {"grain": False, "fert": True, "fert_reserve_frac": 0.5},
    "C_both_surplus": {"grain": True, "wheat_reserve_frac": 0.5, "fert": True, "fert_reserve_frac": 0.5},
}


def main():
    src = json.load(open(SRC, encoding="utf-8"))
    games = {g["replay_seed"]: g for g in src["games"]}
    out = {}
    hdr = "%-12s " + " ".join("%14s" % k for k in POLICIES)
    print(hdr)
    print("-" * (14 + 15 * len(POLICIES)))
    for seed in SEEDS:
        g = games.get(seed)
        row = {"seed": seed}
        for name, pol in POLICIES.items():
            r = run_seed(seed, g, pol)
            row[name] = r["final_margin"]
        out[str(seed)] = row
        print("%-12d " % seed + " ".join("%14.0f" % row[n] for n in POLICIES))
    # deltas vs pure
    print("-" * (14 + 15 * len(POLICIES)))
    print("delta vs pure:")
    for seed, row in out.items():
        base = row["pure"]
        print("%-12s " % seed + " ".join("%14.0f" % (row[n] - base) for n in POLICIES))
    with open(os.path.join(OUTDIR, "probe_sell2_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("wrote probe_sell2_summary.json")


if __name__ == "__main__":
    raise SystemExit(main())
