#!/usr/bin/env python3
"""Run the V44 finite land-planner train screen."""
from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from multiprocessing.dummy import Pool as ThreadPool
from pathlib import Path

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


def statuses(env):
    return [str(row.status) for row in env.state]


def rewards(env):
    return [float(row.reward or 0.0) for row in env.state]


def action_market_orders(action, verb):
    if not isinstance(action, dict):
        return 0
    return sum(1 for order in action.get("market") or [] if order and order[0] == verb)


def first_land_step(actions):
    for index, action in enumerate(actions):
        if action_market_orders(action, "BUY_LAND"):
            return index
    return None


def action_delta(candidate_actions, control_actions):
    count = 0
    first = None
    production_count = 0
    for index, (left, right) in enumerate(zip(candidate_actions, control_actions)):
        if left != right:
            count += 1
            if first is None:
                first = index
            day = index // 24
            if 8 <= day <= 18:
                production_count += 1
    count += abs(len(candidate_actions) - len(control_actions))
    candidate_land = first_land_step(candidate_actions)
    control_land = first_land_step(control_actions)
    return {
        "changed_actions": count,
        "first_changed_step": first,
        "candidate_first_land_step": candidate_land,
        "control_first_land_step": control_land,
        "land_step_delta": (
            None if candidate_land is None or control_land is None
            else candidate_land - control_land
        ),
        "planner_window_changed_actions": production_count,
    }


def run_game(agent, opponent, seed, seat):
    from kaggle_environments import make

    observed = ObservedAgent(agent)
    pair = [observed, opponent] if seat == 0 else [opponent, observed]
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(pair)
    game_rewards = rewards(env)
    return {
        "status": statuses(env),
        "reward": game_rewards[seat],
        "opponent_reward": game_rewards[1 - seat],
        "actions": observed.actions,
        "failure": observed.failure,
        "steps": len(env.steps),
    }


def run_job(payload):
    try:
        with IsolatedFileAgent(payload["candidate_path"], startup_timeout=120, action_timeout=120) as candidate_agent:
            with IsolatedFileAgent(payload["control_path"], startup_timeout=120, action_timeout=120) as control_agent:
                with IsolatedFileAgent(payload["opponent_path"], startup_timeout=120, action_timeout=120) as opponent_agent:
                    rows = []
                    for seat in (0, 1):
                        candidate = run_game(candidate_agent, opponent_agent, payload["seed"], seat)
                        opponent_agent.reset()
                        control = run_game(control_agent, opponent_agent, payload["seed"], seat)
                        opponent_agent.reset()
                        delta = candidate["reward"] - control["reward"]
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
                            **action_delta(candidate["actions"], control["actions"]),
                        })
                    return rows
    except BaseException:
        return [{
            **{key: payload.get(key) for key in ("variant", "opponent", "seed")},
            "seat": None,
            "error": traceback.format_exc(),
            "outcome": 0.0,
        }]


def seed_cluster_summary(rows):
    by_key = {}
    for row in rows:
        key = (row["opponent"], row["seed"])
        by_key.setdefault(key, []).append(float(row.get("outcome", 0.0)))
    clusters = []
    for key, outcomes in sorted(by_key.items()):
        score = sum(outcomes) / len(outcomes)
        clusters.append({
            "cluster": "%s:%s" % key,
            "games": len(outcomes),
            "outcome": score,
        })
    n = len(clusters)
    wins = sum(1 for row in clusters if row["outcome"] == 1.0)
    draws = sum(1 for row in clusters if row["outcome"] == 0.5)
    losses = sum(1 for row in clusters if row["outcome"] == 0.0)
    score = sum(row["outcome"] for row in clusters) / n if n else 0.0
    ci_low, ci_high = wilson_ci(score * n, n)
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
        triggered = [
            row for row in items
            if int(row.get("planner_window_changed_actions") or 0) > 0
        ]
        deltas = [float(row.get("delta", 0.0)) for row in items]
        land_deltas = [
            int(row["land_step_delta"]) for row in items
            if row.get("land_step_delta") is not None
        ]
        summary[variant] = {
            **seed_cluster_summary(items),
            "games": len(items),
            "crashes_or_failures": crashes,
            "triggered_games": len(triggered),
            "triggered_game_rate": len(triggered) / len(items) if items else 0.0,
            "mean_delta": sum(deltas) / len(deltas) if deltas else 0.0,
            "min_delta": min(deltas) if deltas else 0.0,
            "mean_land_step_delta": (
                sum(land_deltas) / len(land_deltas) if land_deltas else None
            ),
        }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", default="src/agent/experiments/results/v44_finite_land_planner")
    parser.add_argument("--seeds", default="5452,5453,5454,5455")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument(
        "--variants",
        default="v44_advance_land_conservative,v44_advance_land_balanced,v44_advance_land_funded",
    )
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
            iterator = (run_job(job) for job in jobs)
            for group in iterator:
                rows.extend(group)
                for row in group:
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
                handle.flush()
        else:
            with ThreadPool(processes=workers) as pool:
                for group in pool.imap_unordered(run_job, jobs):
                    rows.extend(group)
                    for row in group:
                        handle.write(json.dumps(row, sort_keys=True) + "\n")
                    handle.flush()
    report = {
        "kind": "v44_finite_land_planner_train_summary",
        "manifest": args.manifest,
        "seeds": seeds,
        "workers": workers,
        "opponents": DEFAULT_OPPONENTS,
        "summary": summarize(rows),
    }
    (out_dir / "train_summary.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
