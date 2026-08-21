#!/usr/bin/env python3
"""E0 evaluator calibration: empty / positive / negative controls + P1 cash sanity.

Uses env.run (Kaggle loader) and IsolatedFileAgent with encode_observation so
seat 1 keeps observation.player. Metrics are same-episode game margins, not
own-balance deltas.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.obs_codec import farm_money, terminal_rewards  # noqa: E402
from tools.reverify_survivor import _parse_seeds  # noqa: E402
from tools.crop_mix_search import IsolatedFileAgent  # noqa: E402

PARENT = os.path.dirname(ROOT)
DEFAULT_INCUMBENT = os.path.join(PARENT, ".wt_champion_6ad08fe", "main.py")
DEFAULT_PROD = os.path.join(ROOT, "main.py")
REGISTRY = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg", "e0_seed_registry.json")
OUT_DIR = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "e0_calibration")
MIN_CASH = 100.0


def pass_agent(observation, configuration):
    return {"farmer": ["PASS"], "hands": [], "market": []}


def play(agents, seed):
    from kaggle_environments import make
    from src.agent.policy import reset_sessions
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(agents)
    rewards = terminal_rewards(env)
    cash = [farm_money(env, 0), farm_money(env, 1)]
    return {
        "seed": int(seed),
        "status": [env.state[0].status, env.state[1].status],
        "reward": rewards,
        "cash": cash,
        "game_margin_p0": cash[0] - cash[1],
        "p1_alive": cash[1] > MIN_CASH,
        "p0_alive": cash[0] > MIN_CASH,
    }


def _file_agent(path):
    return IsolatedFileAgent(os.path.abspath(path))


def run_empty(seeds, prod_path):
    rows = []
    a = _file_agent(prod_path)
    b = _file_agent(prod_path)
    try:
        for seed in seeds:
            rec = play([a, b], seed)
            rec["mode"] = "empty"
            rec["seat_bias"] = rec["cash"][0] - rec["cash"][1]
            rows.append(rec)
            print("empty s%d cash=%s p1_alive=%s" % (
                seed, rec["cash"], rec["p1_alive"]), flush=True)
    finally:
        a.close()
        b.close()
    return rows


def run_positive(seeds, strong_path):
    rows = []
    strong = _file_agent(strong_path)
    try:
        for seed in seeds:
            rec0 = play([strong, pass_agent], seed)
            rec0["mode"] = "positive"
            rec0["seat"] = 0
            rec1 = play([pass_agent, strong], seed)
            rec1["mode"] = "positive"
            rec1["seat"] = 1
            rows.extend([rec0, rec1])
            print("positive s%d seat0 margin=%s seat1 p1=%s" % (
                seed, rec0["game_margin_p0"], rec1["cash"][1]), flush=True)
    finally:
        strong.close()
    return rows


def run_negative(seeds, strong_path):
    rows = []
    strong = _file_agent(strong_path)
    try:
        for seed in seeds:
            rec = play([pass_agent, strong], seed)
            rec["mode"] = "negative"
            rows.append(rec)
            print("negative s%d cash=%s" % (seed, rec["cash"]), flush=True)
    finally:
        strong.close()
    return rows


def summarize(empty, positive, negative):
    empty_alive = all(r["p0_alive"] and r["p1_alive"] for r in empty) if empty else False
    empty_bias = [r["seat_bias"] for r in empty]
    pos_ok = True
    for r in positive:
        if r.get("seat") == 0:
            pos_ok = pos_ok and r["game_margin_p0"] > 0 and r["p0_alive"]
        elif r.get("seat") == 1:
            pos_ok = pos_ok and (r["cash"][1] - r["cash"][0]) > 0 and r["p1_alive"]
    neg_ok = all(r["cash"][0] < r["cash"][1] and r["p1_alive"] for r in negative) if negative else False
    verdict = bool(empty and positive and negative and empty_alive and pos_ok and neg_ok)
    return {
        "verdict": "E0_PASS" if verdict else "E0_FAIL",
        "empty_n": len(empty),
        "empty_both_alive": empty_alive,
        "empty_mean_seat_bias": (sum(empty_bias) / len(empty_bias)) if empty_bias else 0.0,
        "positive_ok": pos_ok,
        "negative_ok": neg_ok,
        "min_cash_threshold": MIN_CASH,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["all", "empty", "positive", "negative"])
    ap.add_argument("--seeds", default="600-601")
    ap.add_argument("--incumbent-path", default=DEFAULT_INCUMBENT)
    ap.add_argument("--prod-path", default=DEFAULT_PROD)
    args = ap.parse_args()
    seeds = _parse_seeds(args.seeds)
    os.makedirs(OUT_DIR, exist_ok=True)
    empty = positive = negative = []
    t0 = time.perf_counter()
    if args.mode in ("all", "empty"):
        empty = run_empty(seeds, args.prod_path)
    if args.mode in ("all", "positive"):
        positive = run_positive(seeds, args.incumbent_path)
    if args.mode in ("all", "negative"):
        negative = run_negative(seeds, args.incumbent_path)
    report = summarize(empty, positive, negative)
    report["elapsed_s"] = round(time.perf_counter() - t0, 1)
    report["seeds"] = seeds
    report["incumbent_path"] = os.path.abspath(args.incumbent_path)
    report["rows"] = {"empty": empty, "positive": positive, "negative": negative}
    out = os.path.join(OUT_DIR, "calibration.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps({k: report[k] for k in report if k != "rows"}, indent=2))
    print("wrote", out)
    return 0 if report["verdict"] == "E0_PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
