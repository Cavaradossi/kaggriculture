#!/usr/bin/env python3
"""Run current agent against offline scripted opponent archetypes."""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as candidate_agent  # noqa: E402
from src.agent import strategy as _strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.scripted_opponents import available_archetypes, make_scripted_opponent  # noqa: E402
from tools.winrate_gate import seed_cluster_summary, wilson_ci  # noqa: E402


def parse_seeds(raw):
    return [int(token) for token in raw.split(",") if token != ""]


def load_spec(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as handle:
        spec = json.load(handle)
    if not isinstance(spec, dict):
        raise ValueError("override spec must be a JSON object")
    return spec


def override_candidate(spec):
    if not spec:
        return candidate_agent

    def agent(observation, configuration):
        with _strategy.temporary_overrides(
            routing=spec.get("routing"),
            layers=spec.get("layers"),
            params_by_layer=spec.get("params_by_layer"),
        ):
            return candidate_agent(observation, configuration)

    return agent


def run_one(opponent_name, seed, candidate_first, spec=None):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    _strategy.reset_cache()
    opponent = make_scripted_opponent(opponent_name)
    candidate = override_candidate(spec)
    agents = [candidate, opponent] if candidate_first else [opponent, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    own = 0 if candidate_first else 1
    other = 1 - own
    return {
        "opponent": opponent_name,
        "seed": seed,
        "candidate_first": candidate_first,
        "candidate_reward": env.state[own].reward,
        "opponent_reward": env.state[other].reward,
        "candidate_status": env.state[own].status,
        "opponent_status": env.state[other].status,
    }


def summarize(rows):
    games = [
        (
            (row["opponent"], row["seed"]),
            row["candidate_reward"],
            row["opponent_reward"],
            row["candidate_status"],
        )
        for row in rows
    ]
    clusters = seed_cluster_summary(games)
    rewards = [row["candidate_reward"] for row in rows]
    return {
        "games": len(rows),
        "clusters": clusters["n"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "mean_reward": sum(rewards) / len(rewards) if rewards else 0.0,
        "min_reward": min(rewards) if rewards else 0.0,
        "candidate_crashes": sum(1 for row in rows if row["candidate_status"] != "DONE"),
        "opponent_crashes": sum(1 for row in rows if row["opponent_status"] != "DONE"),
    }


def summarize_delta(control_rows, candidate_rows):
    controls = {
        (row["opponent"], row["seed"], row["candidate_first"]): row
        for row in control_rows
    }
    deltas = []
    for row in candidate_rows:
        key = (row["opponent"], row["seed"], row["candidate_first"])
        base = controls[key]
        candidate_margin = row["candidate_reward"] - row["opponent_reward"]
        control_margin = base["candidate_reward"] - base["opponent_reward"]
        deltas.append({
            "opponent": row["opponent"],
            "seed": row["seed"],
            "candidate_first": row["candidate_first"],
            "candidate_margin": candidate_margin,
            "control_margin": control_margin,
            "delta_margin": candidate_margin - control_margin,
            "candidate_reward": row["candidate_reward"],
            "control_reward": base["candidate_reward"],
            "candidate_status": row["candidate_status"],
            "control_status": base["candidate_status"],
        })
    by_cluster = {}
    for row in deltas:
        by_cluster.setdefault((row["opponent"], row["seed"]), []).append(row)
    cluster_rows = []
    for key in sorted(by_cluster):
        total = sum(row["delta_margin"] for row in by_cluster[key])
        outcome = 1.0 if total > 0 else 0.5 if total == 0 else 0.0
        cluster_rows.append({
            "cluster": "%s-s%s" % key,
            "games": len(by_cluster[key]),
            "margin_delta_sum": total,
            "outcome": outcome,
        })
    n = len(cluster_rows)
    wins = sum(row["outcome"] == 1.0 for row in cluster_rows)
    draws = sum(row["outcome"] == 0.5 for row in cluster_rows)
    losses = sum(row["outcome"] == 0.0 for row in cluster_rows)
    score = (wins + 0.5 * draws) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n)
    reward_delta = [
        row["candidate_reward"] - row["control_reward"] for row in deltas
    ]
    return {
        "clusters": n,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "paired_score": score,
        "ci_low": low,
        "ci_high": high,
        "mean_reward_delta": (
            sum(reward_delta) / len(reward_delta) if reward_delta else 0.0
        ),
        "min_reward_delta": min(reward_delta) if reward_delta else 0.0,
        "candidate_crashes": sum(
            1 for row in deltas if row["candidate_status"] != "DONE"
        ),
        "control_crashes": sum(
            1 for row in deltas if row["control_status"] != "DONE"
        ),
        "clusters_detail": cluster_rows,
        "rows": deltas,
    }


def build_report(opponents, seeds, mirror=True, spec=None, compare_control=False):
    rows = []
    seats = (True, False) if mirror else (True,)
    for opponent in opponents:
        for seed in seeds:
            for candidate_first in seats:
                rows.append(run_one(opponent, seed, candidate_first, spec=spec))
    by_opponent = {
        opponent: summarize([row for row in rows if row["opponent"] == opponent])
        for opponent in opponents
    }
    report = {
        "id": "scripted-opponent-matrix-001",
        "schema_version": 1,
        "status": "FOUNDATION_COMPLETE",
        "scope": "offline scripted opponent matrix; not a promotion gate by itself",
        "opponents": list(opponents),
        "seeds": list(seeds),
        "mirror": mirror,
        "candidate": "override" if spec else "production",
        "summary": summarize(rows),
        "summary_by_opponent": by_opponent,
        "rows": rows,
    }
    if compare_control:
        control_rows = []
        for opponent in opponents:
            for seed in seeds:
                for candidate_first in seats:
                    control_rows.append(run_one(opponent, seed, candidate_first))
        report["control_rows"] = control_rows
        report["control_summary"] = summarize(control_rows)
        report["candidate_vs_control"] = summarize_delta(control_rows, rows)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--opponents", default="all")
    parser.add_argument("--seeds", default="0,1")
    parser.add_argument("--no-mirror", action="store_true")
    parser.add_argument("--spec", default=None, help="strategy override JSON for candidate")
    parser.add_argument("--compare-control", action="store_true")
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()

    opponents = available_archetypes() if args.opponents == "all" else tuple(
        token for token in args.opponents.split(",") if token
    )
    unknown = sorted(set(opponents) - set(available_archetypes()))
    if unknown:
        parser.error("unknown scripted opponents: %s" % ",".join(unknown))
    spec = load_spec(args.spec)
    report = build_report(
        opponents, parse_seeds(args.seeds), mirror=not args.no_mirror,
        spec=spec, compare_control=args.compare_control,
    )
    if spec is not None:
        report["spec_path"] = os.path.abspath(args.spec)
        report["spec"] = spec
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(
        "scripted_matrix opponents={opp} games={games} score={score:.3f} output={out}".format(
            opp=len(opponents),
            games=report["summary"]["games"],
            score=report["summary"]["paired_score"],
            out=args.out_json,
        )
    )
    if "candidate_vs_control" in report:
        delta = report["candidate_vs_control"]
        print(
            "candidate_vs_control clusters={clusters} wins={wins} draws={draws} "
            "losses={losses} score={paired_score:.3f} "
            "Wilson95=[{ci_low:.3f},{ci_high:.3f}] "
            "mean_delta={mean_reward_delta:.1f} min_delta={min_reward_delta:.1f}".format(
                **delta
            )
        )
    return 0 if report["summary"]["candidate_crashes"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
