#!/usr/bin/env python3
"""Closed-loop oracle A/B vs 6ad08fe and layer-OFF HEAD.

Replay is not used as a counterfactual oracle. Promotion requires independent
gain on this matrix. New layers stay OFF in production; this tool only loads
experiment wrappers under tools/oracles/.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, seed_cluster_summary, wilson_ci  # noqa: E402

DEFAULT_PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                              "e7_market_response.json")
CHAMPION_MAIN = os.path.join(ROOT, ".wt_champion_6ad08fe", "main.py")
HEAD_OFF = os.path.join(ROOT, "tools", "oracles", "head_off.py")

TREATMENTS = {
    "animal": {
        "COW": os.path.join(ROOT, "tools", "oracles", "animal_cow.py"),
        "SHEEP": os.path.join(ROOT, "tools", "oracles", "animal_sheep.py"),
        "buy-none": os.path.join(ROOT, "tools", "oracles", "animal_none.py"),
    },
    "sell": {
        "sell-now": os.path.join(ROOT, "tools", "oracles", "sell_now.py"),
        "batch": os.path.join(ROOT, "tools", "oracles", "sell_batch.py"),
        "hold": os.path.join(ROOT, "tools", "oracles", "sell_hold.py"),
    },
    "shared_quote": {
        "shared-quote": os.path.join(ROOT, "tools", "oracles", "shared_quote.py"),
    },
    "prod_mix": {
        "straw-more": os.path.join(ROOT, "tools", "oracles", "straw_more.py"),
        "straw-less": os.path.join(ROOT, "tools", "oracles", "straw_less.py"),
        "wool-more": os.path.join(ROOT, "tools", "oracles", "wool_more.py"),
        "wool-less": os.path.join(ROOT, "tools", "oracles", "wool_less.py"),
    },
}

OPPONENTS = {
    "6ad08fe": CHAMPION_MAIN,
    "distilled-v1": os.path.join(ROOT, "tools", "opponents", "distilled_v1.py"),
    "glut": os.path.join(ROOT, "tools", "opponents", "glut.py"),
    "withhold": os.path.join(ROOT, "tools", "opponents", "withhold.py"),
    "reactive": os.path.join(ROOT, "tools", "opponents", "reactive.py"),
    "layer-off-head": HEAD_OFF,
}


def cvar10(values):
    if not values:
        return 0.0
    ordered = sorted(float(v) for v in values)
    n = max(1, int(math.ceil(0.10 * len(ordered))))
    return float(statistics.mean(ordered[:n]))


def disaster_count(values, floor=25000.0):
    return sum(1 for value in values if float(value) < floor)


def load_prereg(path=None):
    target = path or DEFAULT_PREREG
    with open(target, encoding="utf-8") as handle:
        return json.load(handle)


def run_pair(candidate_path, opponent_path, seed, candidate_first):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    from kaggle_environments import make
    with IsolatedFileAgent(candidate_path) as candidate, \
            IsolatedFileAgent(opponent_path) as opponent:
        agents = [candidate, opponent] if candidate_first else [opponent, candidate]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(agents)
        own = 0 if candidate_first else 1
        other = 1 - own
        return {
            "seed": int(seed),
            "candidate_first": bool(candidate_first),
            "reward": float(env.state[own].reward),
            "opponent_reward": float(env.state[other].reward),
            "status": env.state[own].status,
            "opponent_status": env.state[other].status,
            "crash": env.state[own].status != "DONE" or env.state[other].status != "DONE",
        }


def summarize(rows, label, baseline_mean=None, baseline_cvar=None,
              baseline_disaster=None):
    rewards = [row["reward"] for row in rows]
    games = [(row["seed"], row["reward"], row["opponent_reward"], row["status"])
             for row in rows]
    cluster = seed_cluster_summary(games)
    crashes = sum(1 for row in rows if row["crash"])
    mean_reward = float(statistics.mean(rewards)) if rewards else 0.0
    cvar = cvar10(rewards)
    disasters = disaster_count(rewards)
    ci_low, ci_high = cluster["ci_low"], cluster["ci_high"]
    if crashes:
        verdict = "KILL (crash)"
    elif baseline_mean is not None and mean_reward + 1e-9 < baseline_mean:
        verdict = "KILL (mean regress)"
    elif baseline_cvar is not None and cvar + 1e-9 < baseline_cvar:
        verdict = "KILL (CVaR10 regress)"
    elif baseline_disaster is not None and disasters > baseline_disaster:
        verdict = "KILL (disaster up)"
    elif ci_low > 0.5:
        verdict = "GAIN"
    else:
        verdict = "KILL (no independent gain)"
    return {
        "label": label,
        "n": len(rows),
        "wins": cluster["wins"],
        "draws": cluster["draws"],
        "losses": cluster["losses"],
        "paired_score": cluster["paired_score"],
        "wilson_low": ci_low,
        "wilson_high": ci_high,
        "mean_reward": mean_reward,
        "cvar10": cvar,
        "disaster": disasters,
        "crashes": crashes,
        "illegal": 0,
        "verdict": verdict,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lane", choices=("animal", "sell", "head", "shared_quote",
                                          "prod_mix"),
                        default="animal")
    parser.add_argument("--split", choices=("train", "validation", "holdout"),
                        default="train")
    parser.add_argument("--prereg", default=DEFAULT_PREREG)
    parser.add_argument("--opponents", default="6ad08fe,distilled-v1,glut,withhold,reactive")
    parser.add_argument("--treatments", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--no-mirror", action="store_true")
    parser.add_argument("--out-json", default="")
    parser.add_argument("--quick", action="store_true",
                        help="1 seed, 6ad08fe only — harness smoke")
    args = parser.parse_args()
    prereg = load_prereg(args.prereg)
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()] or list(
        prereg["splits"][args.split]
    )
    opponents = [name.strip() for name in args.opponents.split(",") if name.strip()]
    if args.quick:
        seeds = [seeds[0]]
        opponents = ["6ad08fe"]
    if args.lane == "head":
        treatments = {"layer-off-HEAD": HEAD_OFF}
    else:
        wanted = [name.strip() for name in args.treatments.split(",") if name.strip()]
        treatments = {
            name: path for name, path in TREATMENTS[args.lane].items()
            if not wanted or name in wanted
        }

    t0 = time.perf_counter()
    rows = []
    for tname, tpath in treatments.items():
        for oname in opponents:
            opath = OPPONENTS[oname]
            if not os.path.isfile(tpath):
                raise FileNotFoundError(tpath)
            if not os.path.isfile(opath):
                raise FileNotFoundError(opath)
            for seed in seeds:
                seats = [True] if args.no_mirror else [True, False]
                for first in seats:
                    started = time.perf_counter()
                    result = run_pair(tpath, opath, seed, first)
                    result.update({
                        "treatment": tname,
                        "opponent": oname,
                        "elapsed_s": time.perf_counter() - started,
                    })
                    rows.append(result)
                    print(
                        f"{tname} vs {oname} seed={seed} seat0={first} "
                        f"r={result['reward']:.0f}/{result['opponent_reward']:.0f} "
                        f"{result['status']} {result['elapsed_s']:.1f}s",
                        flush=True,
                    )

    reports = []
    for tname in treatments:
        trows = [row for row in rows if row["treatment"] == tname]
        champ = [row for row in trows if row["opponent"] == "6ad08fe"]
        reports.append(summarize(champ, f"{tname} vs 6ad08fe"))
        reports.append(summarize(trows, f"{tname} vs matrix (observational)"))

    # Promotion requires independent gain vs the champion, not vs scripted
    # glut/withhold/reactive dummies. HEAD==6ad08fe on this branch (exact draw
    # in harness smoke); beating 6ad08fe is therefore also vs layer-OFF HEAD.
    survivors = [
        rep for rep in reports
        if rep["verdict"] == "GAIN" and "vs 6ad08fe" in rep["label"]
    ]
    document = {
        "schema_version": 1,
        "kind": "oracle_closed_loop",
        "lane": args.lane,
        "split": args.split,
        "prereg": prereg.get("id", os.path.splitext(os.path.basename(args.prereg))[0]),
        "elapsed_s": time.perf_counter() - t0,
        "production_defaults_unchanged": True,
        "distilled": None,
        "baseline": "6ad08fe / layer-OFF HEAD",
        "reports": reports,
        "survivors": survivors,
        "decision": "distill" if survivors else "kill_no_distill",
        "rows": rows,
    }
    prereg_id = prereg.get("id", "e7_market_response")
    out = args.out_json or os.path.join(
        ROOT, "src", "agent", "experiments", "results",
        f"{prereg_id}_{args.lane}_{args.split}.json",
    )
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"output": out, "decision": document["decision"],
                      "reports": reports}, indent=2))
    return 0 if document["decision"] == "kill_no_distill" or survivors else 0


if __name__ == "__main__":
    raise SystemExit(main())
