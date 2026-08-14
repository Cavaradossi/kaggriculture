"""Frozen-split screens. Holdout is sealed until validation_pass.json exists."""
import argparse
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.core_planner_v2.metrics import (  # noqa: E402
    bootstrap_lb, config_hash, file_sha256, load_prereg, percentile, wilson_ci,
)
from tools.core_planner_v2.run_games import paired_delta, run_episode  # noqa: E402

OUT = os.path.join(ROOT, "src", "agent", "experiments", "results",
                   "windows_core_planner_v2")
HOLDOUT_LOCK = os.path.join(OUT, "holdout_sealed.json")
VAL_PASS = os.path.join(OUT, "validation_pass.json")


def _git_head():
    import subprocess
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT
    ).decode("ascii").strip()


def _engine_sha():
    path = os.path.join(
        ROOT, ".venv", "Lib", "site-packages", "kaggle_environments",
        "envs", "kaggriculture", "kaggriculture.py",
    )
    return file_sha256(path)


def cluster_margin_deltas(pairs):
    """pairs: list of dicts with seed, delta, cand_reward, base_reward."""
    by = {}
    for row in pairs:
        by.setdefault(row["seed"], []).append(row)
    clusters = []
    for seed, rows in sorted(by.items()):
        delta = sum(r["delta"] for r in rows)
        cand = sum(r["cand_reward"] for r in rows) / max(1, len(rows))
        base = sum(r["base_reward"] for r in rows) / max(1, len(rows))
        win = 1.0 if delta > 0.5 else 0.5 if abs(delta) <= 0.5 else 0.0
        disaster = cand < 40000
        clusters.append({
            "cluster": seed, "games": len(rows), "margin_delta": delta,
            "cand_mean": cand, "base_mean": base, "outcome": win,
            "disaster": disaster,
        })
    n = len(clusters)
    wins = sum(c["outcome"] == 1.0 for c in clusters)
    draws = sum(c["outcome"] == 0.5 for c in clusters)
    losses = sum(c["outcome"] == 0.0 for c in clusters)
    score = (wins + 0.5 * draws) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n)
    deltas = [c["margin_delta"] for c in clusters]
    mean_delta = sum(deltas) / n if n else 0.0
    return {
        "n_clusters": n,
        "wins": wins, "draws": draws, "losses": losses,
        "paired_score": score,
        "ci_low": low, "ci_high": high,
        "mean_cluster_margin_delta": mean_delta,
        "bootstrap_lb_margin_delta": bootstrap_lb(deltas) if deltas else 0.0,
        "disaster_rate": (sum(c["disaster"] for c in clusters) / n) if n else 0.0,
        "clusters": clusters,
    }


def screen(lane, split, opponents, n_seeds, seats_both=True):
    prereg = load_prereg()
    if split == "holdout":
        if not os.path.isfile(VAL_PASS):
            raise SystemExit("holdout sealed: validation_pass.json missing")
        with open(VAL_PASS, encoding="utf-8") as fh:
            marker = json.load(fh)
        if not marker.get("pass"):
            raise SystemExit("holdout sealed: validation did not pass")
        stamp = os.path.join(OUT, "holdout_read_once.json")
        if os.path.isfile(stamp):
            raise SystemExit("holdout already read once")
    seeds = list(prereg["seeds"][split][:n_seeds])
    layers = {
        "capital": {"capital_planner_v2": True, "deadline_scheduler_v2": False},
        "scheduler": {"capital_planner_v2": False, "deadline_scheduler_v2": True},
        "combo": {"capital_planner_v2": True, "deadline_scheduler_v2": True},
    }[lane]
    seats = [True, False] if seats_both else [True]
    t0 = time.perf_counter()
    games = []
    pairs = []
    for seed in seeds:
        for opponent in opponents:
            for cand_first in seats:
                cand = run_episode(layers, opponent, seed, cand_first, baseline=False)
                base = run_episode(layers, opponent, seed, cand_first, baseline=True)
                games.extend([cand, base])
                pairs.append({
                    "seed": seed,
                    "opponent": opponent,
                    "seat": cand["seat"],
                    "delta": paired_delta(cand, base),
                    "cand_reward": cand["reward"],
                    "base_reward": base["reward"],
                    "cand_margin": cand["reward"] - cand["opp_reward"],
                    "base_margin": base["reward"] - base["opp_reward"],
                    "cand_status": cand["status"],
                    "base_status": base["status"],
                    "crash": cand["crash"] or base["crash"],
                })
    summary = cluster_margin_deltas(pairs)
    walls = [g["wall_s"] for g in games]
    crashes = sum(1 for g in games if g["crash"])
    report = {
        "lane": lane,
        "split": split,
        "commit": _git_head(),
        "engine_sha256": _engine_sha(),
        "config_hash": config_hash(layers),
        "model_hash": {
            "capital": file_sha256(os.path.join(ROOT, "src", "agent", "capital_planner_v2.py")),
            "scheduler": file_sha256(os.path.join(ROOT, "src", "agent", "deadline_scheduler_v2.py")),
        },
        "n_games": len(games),
        "n_pairs": len(pairs),
        "wall_s": time.perf_counter() - t0,
        "seeds": seeds,
        "opponents": opponents,
        "seats": "both" if seats_both else "p0",
        "command": sys.argv,
        "crashes": crashes,
        "illegal": sum(1 for g in games if g.get("illegal")),
        "p50_game_s": percentile(walls, 0.50),
        "p99_game_s": percentile(walls, 0.99),
        "summary": summary,
        "pairs": pairs,
        "games": games,
        "real_closed_loop_rollouts": len(games),
        "rung_counting": "real_closed_loop_rollouts_never_div20",
    }
    os.makedirs(OUT, exist_ok=True)
    name = "screen_%s_%s.json" % (lane, split)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
        fh.write("\n")
    if split == "holdout":
        with open(os.path.join(OUT, "holdout_read_once.json"), "w", encoding="utf-8") as fh:
            json.dump({"read": True, "path": path}, fh, indent=2)
    print(json.dumps({
        "wrote": path,
        "n_games": report["n_games"],
        "wall_s": report["wall_s"],
        "ci_low": summary["ci_low"],
        "mean_delta": summary["mean_cluster_margin_delta"],
        "bootstrap_lb": summary["bootstrap_lb_margin_delta"],
        "crashes": crashes,
    }, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lane", choices=["capital", "scheduler", "combo"], required=True)
    parser.add_argument("--split", choices=["train", "tuning", "validation", "holdout"],
                        required=True)
    parser.add_argument("--opponents", default="champion_6ad08fe")
    parser.add_argument("--n-seeds", type=int, default=8)
    parser.add_argument("--no-mirror", action="store_true")
    args = parser.parse_args()
    opponents = [x.strip() for x in args.opponents.split(",") if x.strip()]
    screen(args.lane, args.split, opponents, args.n_seeds, seats_both=not args.no_mirror)


if __name__ == "__main__":
    main()
