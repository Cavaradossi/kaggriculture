#!/usr/bin/env python3
"""Sell-enabled probe: on OUR board, run production agent for farming decisions
but augment its market action to SELL all sellable grain+fertilizer each turn.
Compare same-seed, same-tetsuya-opponent margin vs pure production, to measure
the REAL causal cash delta from mid-game monetization (not a tetsuya proxy).

Pure verification probe. No production change. Subject to edit per diagnosis.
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

# losing seeds (identical across all 10 harness variants)
SEEDS = [79121154, 959074148, 283295489, 1477989158]
SELLABLE = ("WHEAT", "CARROT", "TOMATO", "MELON", "STRAWBERRY", "FERTILIZER")
MAX_ORDERS = 10


def get_money(env, player):
    obs = env.state[0].observation
    farms = obs.get("farms") if isinstance(obs, dict) else getattr(obs, "farms", None)
    farm = farms[player]
    if isinstance(farm, dict):
        return float(farm.get("money", 0) or 0)
    return float(getattr(farm, "money", 0) or 0)


def augment_sell(action, obs, sell_all=True):
    """Return a copy of `action` with SELL orders for all sellable shed inventory
    appended to its market list. sell_all=True => liquidate everything (upper bound)."""
    a = dict(action)
    mkt = list(a.get("market") or [])
    priv = obs.get("private") if isinstance(obs, dict) else getattr(obs, "private", None)
    prices = (obs.get("market") if isinstance(obs, dict) else getattr(obs, "market", None)) or {}
    prices = prices.get("prices") or {} if isinstance(prices, dict) else {}
    shed = (priv or {}).get("shed") or {}
    added = 0
    for prod in SELLABLE:
        qty = int(shed.get(prod, 0) or 0)
        if qty <= 0:
            continue
        # keep total orders under the engine cap
        if len(mkt) + 1 > MAX_ORDERS:
            break
        mkt.append(["SELL", prod, qty])
        added += 1
    a["market"] = mkt
    return a, added


def run_seed(seed, game, sell_enabled):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    our_seat = 1
    intent = {}
    traj = []
    last_day = -1
    sell_cash_total = 0.0
    per_day_sell = {}
    step = 0
    while not env.done:
        obs0, obs1 = env.state[0].observation, env.state[1].observation
        cfg = env.configuration
        a0 = opp(obs0, cfg)
        a1 = act_with_intent(obs1, cfg, intent, player=our_seat)
        added = 0
        if sell_enabled:
            a1, added = augment_sell(a1, obs1)
        # estimate cash from sells we just injected (use obs prices)
        if sell_enabled and added:
            priv = obs1.get("private") if isinstance(obs1, dict) else getattr(obs1, "private", None)
            prices = (obs1.get("market") if isinstance(obs1, dict) else getattr(obs1, "market", None)) or {}
            pmap = prices.get("prices") if isinstance(prices, dict) else {}
            shed = (priv or {}).get("shed") or {}
            day = int(obs1.get("day", 0)) if isinstance(obs1, dict) else int(getattr(obs1, "day", 0))
            cash_this = 0.0
            for prod in SELLABLE:
                q = int(shed.get(prod, 0) or 0)
                p = pmap.get(prod, 0) if isinstance(pmap, dict) else 0
                if q > 0 and p:
                    cash_this += q * p
            sell_cash_total += cash_this
            per_day_sell[day] = per_day_sell.get(day, 0) + cash_this
        env.step([a0, a1])
        step += 1
        ob1 = env.state[our_seat].observation
        day = int(ob1.get("day", 0)) if isinstance(ob1, dict) else int(getattr(ob1, "day", 0))
        if day != last_day:
            last_day = day
            traj.append({
                "day": day,
                "our_money": round(get_money(env, our_seat), 0),
                "opp_money": round(get_money(env, 1 - our_seat), 0),
                "margin": round(get_money(env, our_seat) - get_money(env, 1 - our_seat), 0),
            })
    from tools.obs_codec import terminal_rewards
    rew = terminal_rewards(env)
    return {
        "seed": seed,
        "sell_enabled": sell_enabled,
        "trajectory": traj,
        "candidate_reward": float(rew[our_seat]),
        "opponent_reward": float(rew[1 - our_seat]),
        "final_margin": float(rew[our_seat] - rew[1 - our_seat]),
        "sell_cash_total": round(sell_cash_total, 0),
        "per_day_sell": {str(k): round(v, 0) for k, v in sorted(per_day_sell.items())},
        "steps": step,
    }


def main():
    src = json.load(open(SRC, encoding="utf-8"))
    games = {g["replay_seed"]: g for g in src["games"]}
    out = {}
    print("%-12s %10s %12s %12s %10s" % ("seed", "pure_marg", "sell_marg", "delta", "flipped?"))
    print("-" * 60)
    for seed in SEEDS:
        g = games.get(seed)
        if not g:
            print("NO GAME", seed); continue
        t0 = datetime.datetime.now()
        pure = run_seed(seed, g, sell_enabled=False)
        sell = run_seed(seed, g, sell_enabled=True)
        dt = (datetime.datetime.now() - t0).total_seconds()
        delta = sell["final_margin"] - pure["final_margin"]
        flipped = (pure["final_margin"] < 0) and (sell["final_margin"] > 0)
        print("%-12d %10.0f %12.0f %12.0f %10s" %
              (seed, pure["final_margin"], sell["final_margin"], delta, "YES" if flipped else "no"))
        out[str(seed)] = {
            "pure": pure, "sell": sell, "delta": round(delta, 1),
            "flipped": flipped, "elapsed_s": round(dt, 1),
        }
        # dump detail
        with open(os.path.join(OUTDIR, "probe_sell_%d.json" % seed), "w", encoding="utf-8") as fh:
            json.dump(out[str(seed)], fh, indent=1, ensure_ascii=False)
    print("-" * 60)
    agg_delta = sum(v["delta"] for v in out.values())
    n_flip = sum(1 for v in out.values() if v["flipped"])
    print("aggregate delta=%.0f  flipped %d/%d" % (agg_delta, n_flip, len(SEEDS)))
    with open(os.path.join(OUTDIR, "probe_sell_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("wrote probe_sell_summary.json")


if __name__ == "__main__":
    raise SystemExit(main())
