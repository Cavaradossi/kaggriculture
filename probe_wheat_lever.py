#!/usr/bin/env python3
"""Wheat-surplus lever probe (research-only, worktree-local, NO production edit).

Hypothesis (from analyze_ev2.py): the EV gap is wheat locked as animal feed.
tetsuya produces ~= we do but SELLS the surplus (shed29 17-58); we feed 100%
(shed29 <=14) -> no production->cash->reinvest compounding. Sized lever:
need +4..+13 wheat tiles or -2..-7 animals per seed to match tetsuya's
wheat:animal ratio.

This probe injects the lever on OUR board (production agent vs tetsuya replay)
and measures the margin delta. Two production-raise vehicles:
  * v2_sell    : enable dormant L_OPTION_CONSUMER_V2 (wheat cap -> 56 on days
                 9-18, gated by its joint-risk predicate) via temporary_overrides
                 (flips the layer WITHOUT editing strategy.json) + wheat-surplus
                 selling.
  * cap56_sell : directly monkeypatch L1_CROP_CAPS["WHEAT"]=56 (clean cap raise,
                 all days, no joint-risk guard) + wheat-surplus selling.
                 Disambiguates whether V2's guards block the push.

Common active ingredient = wheat-SURPLUS selling: append SELL WHEAT orders for
max(0, shed_wheat - animals*FEED_BUFFER_DAYS). We never starve the herd because
we keep a multi-day feed buffer; we only liquidate true surplus (the tetsuya
behavior). This is the inverse of probe_sell2's blunt grain dump (which hurt).

Comparison baseline = stored pure-production margins from probe_ev_summary.json.
"""
from __future__ import annotations
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from src.agent import planner_day as pd
from src.agent import strategy as st
from src.agent.strategy import L_OPTION_CONSUMER_V2, temporary_overrides
from tools.day_boundary_compiler import act_with_intent
from tools.teacher_vs_replay import file_replay_agent

SRC = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/falsify_yarn14_vs_tetsuya8.json")
BASE = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/probe_ev_summary.json")
OUTDIR = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier")

# Full 8-seed Falsify tetsuya8 battery (4 losers + 4 winners).
SEEDS = [79121154, 959074148, 283295489, 1477989158,
         745845701, 988256600, 737113053, 1101606241]
ANIMAL_KINDS = ("PASTURE", "COOP")
FEED_BUFFER_DAYS = 3          # keep this many days of wheat feed in the shed
MAX_ORDERS = 10


def count_animals(obs, player):
    farms = obs.get("farms") if isinstance(obs, dict) else getattr(obs, "farms", None)
    f = farms[player]
    tiles = (f.get("tiles") if isinstance(f, dict) else getattr(f, "tiles", None)) or []
    flat = []
    for row in tiles:
        if isinstance(row, list):
            flat.extend(row)
        else:
            flat.append(row)
    return sum(1 for t in flat if isinstance(t, dict) and t.get("kind") in ANIMAL_KINDS)


def augment_wheat_surplus(action, obs, player, feed_buffer_days):
    """Return (action_copy, units_sold, cash_est) selling only true wheat
    surplus above a feed buffer. Never touches the agent's other market orders.
    """
    a = dict(action)
    mkt = list(a.get("market") or [])
    priv = obs.get("private") if isinstance(obs, dict) else getattr(obs, "private", None)
    shed = (priv or {}).get("shed") or {}
    shed_wheat = int(shed.get("WHEAT", 0) or 0)
    animals = count_animals(obs, player)
    keep = animals * feed_buffer_days
    sell_amt = max(0, shed_wheat - keep)
    cash = 0.0
    if sell_amt > 0 and len(mkt) < MAX_ORDERS:
        prices = (obs.get("market") if isinstance(obs, dict) else getattr(obs, "market", None)) or {}
        pmap = (prices.get("prices") if isinstance(prices, dict) else {}) or {}
        p = float(pmap.get("WHEAT", 0) or 0)
        mkt.append(["SELL", "WHEAT", sell_amt])
        cash = sell_amt * p
    a["market"] = mkt
    return a, sell_amt, cash


def run_variant(seed, game, mode, feed_buffer_days=FEED_BUFFER_DAYS):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    our_seat = 1

    # --- set up the production-raise vehicle (probe-local only) ---
    restore_cap = None
    layers = {}
    if mode == "v2_sell":
        layers = {L_OPTION_CONSUMER_V2: True}
    elif mode == "cap56_sell":
        restore_cap = dict(pd.L1_CROP_CAPS)
        pd.L1_CROP_CAPS = {**restore_cap, "WHEAT": 56}
    elif mode == "baseline":
        pass  # no override, no monkeypatch
    else:
        raise ValueError("unknown mode %r" % mode)

    sell_wheat = (mode != "baseline")
    wheat_units = 0
    wheat_cash = 0.0
    try:
        with temporary_overrides(layers=layers):
            while not env.done:
                obs0, obs1 = env.state[0].observation, env.state[1].observation
                cfg = env.configuration
                a0 = opp(obs0, cfg)
                a1 = act_with_intent(obs1, cfg, {}, player=our_seat)
                if sell_wheat:
                    a1, sold, cash = augment_wheat_surplus(a1, obs1, our_seat, feed_buffer_days)
                    wheat_units += sold
                    wheat_cash += cash
                env.step([a0, a1])
    finally:
        if restore_cap is not None:
            pd.L1_CROP_CAPS = restore_cap

    from tools.obs_codec import terminal_rewards
    rew = terminal_rewards(env)
    return {
        "seed": seed,
        "mode": mode,
        "candidate_reward": float(rew[our_seat]),
        "opponent_reward": float(rew[1 - our_seat]),
        "final_margin": float(rew[our_seat] - rew[1 - our_seat]),
        "wheat_sold_units": int(wheat_units),
        "wheat_sold_cash": round(wheat_cash, 0),
    }


def main():
    src = json.load(open(SRC, encoding="utf-8"))
    games = {g["replay_seed"]: g for g in src["games"]}
    out = {}
    print("%-12s %10s | %10s %8s | %10s %8s %9s" %
          ("seed", "baseline", "v2_sell", "v2_d",
           "cap56_sell", "c56_d", "c56$wheat"))
    print("-" * 92)
    for seed in SEEDS:
        g = games.get(seed)
        if not g:
            print("NO GAME", seed); continue
        t0 = datetime.datetime.now()
        base_run = run_variant(seed, g, "baseline")
        v2 = run_variant(seed, g, "v2_sell")
        c56 = run_variant(seed, g, "cap56_sell")
        dt = (datetime.datetime.now() - t0).total_seconds()
        bm = base_run["final_margin"]
        print("%-12d %10.0f | %10.0f %8.0f | %10.0f %8.0f %9.0f  %.0fs" %
              (seed, bm, v2["final_margin"], v2["final_margin"] - bm,
               c56["final_margin"], c56["final_margin"] - bm,
               c56["wheat_sold_cash"], dt))
        out[str(seed)] = {
            "baseline_margin": bm,
            "baseline": base_run,
            "v2_sell": v2,
            "cap56_sell": c56,
            "v2_delta": round(v2["final_margin"] - bm, 1),
            "c56_delta": round(c56["final_margin"] - bm, 1),
            "elapsed_s": round(dt, 1),
        }
        with open(os.path.join(OUTDIR, "probe_wheat_lever_%d.json" % seed), "w", encoding="utf-8") as fh:
            json.dump(out[str(seed)], fh, indent=1, ensure_ascii=False)
    print("-" * 92)
    agg_v2 = sum(v["v2_delta"] for v in out.values())
    agg_c56 = sum(v["c56_delta"] for v in out.values())
    n_v2_pos = sum(1 for v in out.values() if v["v2_delta"] > 0)
    n_c56_pos = sum(1 for v in out.values() if v["c56_delta"] > 0)
    base_mean = sum(v["baseline_margin"] for v in out.values()) / max(1, len(out))
    v2_mean = base_mean + agg_v2 / max(1, len(out))
    c56_mean = base_mean + agg_c56 / max(1, len(out))
    print("baseline mean=%.0f  v2_sell mean=%.0f (agg_d=%.0f, %d/%d pos)  "
          "cap56_sell mean=%.0f (agg_d=%.0f, %d/%d pos)" %
          (base_mean, v2_mean, agg_v2, n_v2_pos, len(out),
           c56_mean, agg_c56, n_c56_pos, len(out)))
    json.dump(out, open(os.path.join(OUTDIR, "probe_wheat_lever_summary.json"), "w"), indent=1)
    print("wrote probe_wheat_lever_summary.json")


if __name__ == "__main__":
    raise SystemExit(main())
