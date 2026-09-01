"""CARD-SHIP-MAIN-PRODUCTION paired gate runner.

Runs the current tree's main.py against a frozen incumbent worktree as two
IsolatedFileAgent processes (Kaggle file-loader semantics). Writes a richer
JSON than winrate_gate --out-json, including per-game rewards, opponent CVaR,
and a seat split.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.winrate_gate import (  # noqa: E402
    classify_verdict,
    cvar10,
    run_file_games,
    seed_cluster_summary,
)


SPLITS = {
    "smoke": [20000, 20001, 20002, 20003],
    "validation": list(range(20004, 20020)),
    "holdout": list(range(20020, 20036)),
}


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def summarize(games, gate_policy="winrate_primary"):
    clusters = seed_cluster_summary([row[:4] for row in games])
    cand = [row[1] for row in games]
    opp = [row[2] for row in games]
    crashes = sum(1 for row in games if row[3] != "DONE")
    verdict = classify_verdict(
        clusters["ci_low"], clusters["ci_high"],
        _mean(cand), min(cand) if cand else 0.0, crashes,
        baseline=None, gate_policy=gate_policy,
    )
    seat0 = [row for row in games if row[4]]
    seat1 = [row for row in games if not row[4]]

    def seat_block(rows):
        wins = sum(1 for r in rows if r[1] > r[2])
        draws = sum(1 for r in rows if r[1] == r[2])
        losses = sum(1 for r in rows if r[1] < r[2])
        return {
            "n": len(rows),
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "mean_cand": _mean([r[1] for r in rows]),
            "mean_opp": _mean([r[2] for r in rows]),
            "mean_margin": _mean([r[1] - r[2] for r in rows]),
        }

    mean_margin = _mean([row[1] - row[2] for row in games])
    return {
        "verdict": verdict,
        "gate_policy": gate_policy,
        "n_clusters": clusters["n"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "mean_cand": _mean(cand),
        "mean_opp": _mean(opp),
        "mean_margin": mean_margin,
        "mean_cluster_margin_sum": _mean(
            [row["margin_sum"] for row in clusters["rows"]]
        ),
        "min_cand": min(cand) if cand else 0.0,
        "cvar10_cand": cvar10(cand),
        "cvar10_opp": cvar10(opp),
        "crashes": crashes,
        "game_count": len(games),
        "seat0_candidate_first": seat_block(seat0),
        "seat1_candidate_second": seat_block(seat1),
        "clusters": clusters["rows"],
        "games": [
            {
                "seed": int(seed),
                "cand_reward": cand_reward,
                "opp_reward": opp_reward,
                "status": status,
                "candidate_first": candidate_first,
            }
            for seed, cand_reward, opp_reward, status, candidate_first in games
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", required=True, choices=sorted(SPLITS))
    parser.add_argument("--candidate", default=os.path.join(ROOT, "main.py"))
    parser.add_argument(
        "--opponent",
        default=os.path.join(ROOT, ".wt_incumbent_6ad08fe", "main.py"),
    )
    parser.add_argument("--out-json", required=True)
    parser.add_argument(
        "--allow-inconclusive",
        action="store_true",
        help="smoke split: exit 0 unless WORSE or crash",
    )
    args = parser.parse_args(argv)

    seeds = SPLITS[args.split]
    seats = [True, False]
    raw = run_file_games(
        os.path.abspath(args.opponent),
        os.path.abspath(args.candidate),
        seeds,
        seats,
    )
    games = []
    idx = 0
    for seed in seeds:
        for candidate_first in seats:
            seed_key, cand_reward, opp_reward, status = raw[idx]
            games.append(
                (seed_key, cand_reward, opp_reward, status, candidate_first)
            )
            idx += 1

    report = summarize(games)
    report["split"] = args.split
    report["seeds"] = seeds
    report["candidate"] = os.path.abspath(args.candidate)
    report["opponent"] = os.path.abspath(args.opponent)

    out_dir = os.path.dirname(os.path.abspath(args.out_json))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")

    print(
        "split=%s clusters=%s W/D/L=%s/%s/%s Wilson=[%.3f,%.3f] "
        "mean_margin=%.1f cvar10_cand=%.1f cvar10_opp=%.1f crashes=%s "
        "VERDICT=%s"
        % (
            args.split, report["n_clusters"], report["wins"], report["draws"],
            report["losses"], report["ci_low"], report["ci_high"],
            report["mean_margin"], report["cvar10_cand"], report["cvar10_opp"],
            report["crashes"], report["verdict"],
        )
    )
    print("wrote", args.out_json)

    if report["crashes"]:
        return 1
    if args.allow_inconclusive:
        return 1 if str(report["verdict"]).startswith("WORSE") else 0
    return 0 if report["verdict"] == "STRICTLY_BETTER" else 1


if __name__ == "__main__":
    raise SystemExit(main())
