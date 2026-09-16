#!/usr/bin/env python3
"""Run the V44 production cashflow head train screen."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import traceback
from pathlib import Path
from multiprocessing.dummy import Pool as ThreadPool

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402


DEFAULT_OPPONENTS = {
    "ahmed_v42": (
        ".research/open_source/extracted_agents/"
        "ahmedberatozer__kaggriculture-v42-production-that-fits-the-marke/"
        "capture-6pyc34n_/main.py"
    ),
    "tschinkel_public_fixture": "tests/fixtures/submissions/tschinkel/main.py",
    "lynn_v5": (
        ".research/open_source/extracted_agents/"
        "lynnsakurai__farming-score-v5-timing-optimized/capture-pjwg_k9i/main.py"
    ),
}


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def _statuses(env):
    return [str(row.status) for row in env.state]


def _rewards(env):
    return [float(row.reward or 0.0) for row in env.state]


def _run_game(agent, opponent, seed, seat):
    from kaggle_environments import make

    observed = ObservedAgent(agent)
    pair = [observed, opponent] if seat == 0 else [opponent, observed]
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(pair)
    rewards = _rewards(env)
    return {
        "status": _statuses(env),
        "reward": rewards[seat],
        "opponent_reward": rewards[1 - seat],
        "actions": observed.actions,
        "failure": observed.failure,
        "steps": len(env.steps),
    }


def _first_changed(candidate_actions, control_actions):
    count = 0
    first = None
    production_count = 0
    for index, (left, right) in enumerate(zip(candidate_actions, control_actions)):
        if left != right:
            count += 1
            if first is None:
                first = index
            day = index // 24
            if 12 <= day <= 26:
                production_count += 1
    count += abs(len(candidate_actions) - len(control_actions))
    return {
        "changed_actions": count,
        "first_changed_step": first,
        "production_window_changed_actions": production_count,
    }


def _job(payload):
    try:
        with IsolatedFileAgent(payload["candidate_path"], startup_timeout=120, action_timeout=120) as candidate_agent:
            with IsolatedFileAgent(payload["control_path"], startup_timeout=120, action_timeout=120) as control_agent:
                with IsolatedFileAgent(payload["opponent_path"], startup_timeout=120, action_timeout=120) as opponent_agent:
                    rows = []
                    for seat in (0, 1):
                        candidate = _run_game(candidate_agent, opponent_agent, payload["seed"], seat)
                        opponent_agent.reset()
                        control = _run_game(control_agent, opponent_agent, payload["seed"], seat)
                        opponent_agent.reset()
                        delta = candidate["reward"] - control["reward"]
                        action_delta = _first_changed(candidate["actions"], control["actions"])
                        rows.append({
                            **{key: payload[key] for key in ("variant", "opponent", "seed")},
                            "seat": seat,
                            "candidate_reward": candidate["reward"],
                            "control_reward": control["reward"],
                            "delta": delta,
                            "outcome": 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0,
                            "candidate_status": candidate["status"],
                            "control_status": control["status"],
                            "candidate_failure": candidate["failure"],
                            "control_failure": control["failure"],
                            **action_delta,
                        })
                    return rows
    except BaseException:
        return {
            **{key: payload[key] for key in ("variant", "opponent", "seed", "seat")},
            "error": traceback.format_exc(),
            "outcome": 0.0,
        }


def seed_cluster_summary(rows):
    by_key = {}
    for row in rows:
        key = (row["opponent"], row["seed"])
        by_key.setdefault(key, []).append(float(row.get("delta", 0.0)))
    clusters = []
    for key, deltas in sorted(by_key.items()):
        margin = sum(deltas)
        clusters.append({
            "cluster": "%s:%s" % key,
            "games": len(deltas),
            "margin_sum": margin,
            "outcome": 1.0 if margin > 0 else 0.5 if margin == 0 else 0.0,
        })
    n = len(clusters)
    wins = sum(1 for row in clusters if row["outcome"] == 1.0)
    draws = sum(1 for row in clusters if row["outcome"] == 0.5)
    losses = sum(1 for row in clusters if row["outcome"] == 0.0)
    score = (wins + 0.5 * draws) / n if n else 0.0
    ci_low, ci_high = wilson_ci(wins + 0.5 * draws, n)
    return {
        "n": n,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "paired_score": score,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "clusters": clusters,
    }


def summarize(rows):
    by_variant = {}
    for row in rows:
        by_variant.setdefault(row["variant"], []).append(row)
    summary = {}
    for variant, items in sorted(by_variant.items()):
        crashes = sum(
            1 for row in items
            if row.get("error") or row.get("candidate_failure") or row.get("control_failure")
            or row.get("candidate_status") != ["DONE", "DONE"]
            or row.get("control_status") != ["DONE", "DONE"]
        )
        triggered = sum(1 for row in items if row.get("production_window_changed_actions", 0) > 0)
        summary[variant] = {
            **seed_cluster_summary(items),
            "games": len(items),
            "crashes_or_failures": crashes,
            "triggered_games": triggered,
            "triggered_game_rate": triggered / len(items) if items else 0.0,
            "mean_delta": sum(float(row.get("delta", 0.0)) for row in items) / len(items) if items else 0.0,
        }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", default="src/agent/experiments/results/v44_production_cashflow_head")
    parser.add_argument("--seeds", default="5420,5421,5422,5423,5424,5425,5426,5427")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--variants", default="v44_cashflow_value2,v44_cashflow_value4,v44_cashflow_tomato_priority")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    variants = manifest["variants"]
    control_path = str(ROOT / variants["v44_source_locked"]["path"])
    chosen = [name for name in args.variants.split(",") if name]
    seeds = [int(seed) for seed in args.seeds.split(",") if seed]
    jobs = []
    for variant in chosen:
        for opponent, opponent_path in DEFAULT_OPPONENTS.items():
            for seed in seeds:
                jobs.append({
                    "variant": variant,
                    "candidate_path": str(ROOT / variants[variant]["path"]),
                    "control_path": control_path,
                    "opponent": opponent,
                    "opponent_path": str(ROOT / opponent_path),
                    "seed": seed,
                })
    workers = max(1, min(int(args.workers), len(jobs)))
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    games_path = out_dir / "train_games.jsonl"
    rows = []
    with games_path.open("w", encoding="utf-8") as handle:
        if workers == 1:
            iterator = (_job(job) for job in jobs)
            for group in iterator:
                rows.extend(group)
                for row in group:
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
                handle.flush()
        else:
            with ThreadPool(processes=workers) as pool:
                for group in pool.imap_unordered(_job, jobs):
                    rows.extend(group)
                    for row in group:
                        handle.write(json.dumps(row, sort_keys=True) + "\n")
                    handle.flush()
    summary = {
        "kind": "v44_production_cashflow_head_train_summary",
        "manifest": args.manifest,
        "seeds": seeds,
        "workers": workers,
        "opponents": DEFAULT_OPPONENTS,
        "summary": summarize(rows),
    }
    (out_dir / "train_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
