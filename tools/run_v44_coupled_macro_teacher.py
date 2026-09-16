#!/usr/bin/env python3
"""Replay a bounded land-plus-seed teacher fork against source-locked V44."""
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


PARENT = (
    "src/agent/experiments/results/v44_finite_land_planner/"
    "agents/v44_source_locked.py"
)
OPPONENTS = {
    "ahmed_v42": (
        ".research/open_source/extracted_agents/"
        "ahmedberatozer__kaggriculture-v42-production-that-fits-the-marke/"
        "capture-6pyc34n_/main.py"
    ),
    "tschinkel_public_fixture": "tests/fixtures/submissions/tschinkel/main.py",
}
VARIANT_BUNDLES = {
    "land_only": [["BUY_LAND"]],
    "land_plus_tomato": [["BUY_LAND"], ["BUY_SEED", "TOMATO", 4]],
    "land_plus_wheat": [["BUY_LAND"], ["BUY_SEED", "WHEAT", 4]],
}


def market_has(action, verb):
    return any(order and order[0] == verb for order in (action.get("market") or []))


def add_bundle(action, variant):
    bundle = VARIANT_BUNDLES[variant]
    market = list(action.get("market") or [])
    if market_has(action, "BUY_LAND"):
        return action, False, "parent_already_buys_land"
    if len(market) + len(bundle) > 10:
        return action, False, "market_slots"
    result = dict(action)
    result["market"] = market + [list(order) for order in bundle]
    return result, True, "applied"


class ForkActionAgent:
    def __init__(self, inner, fork_step=None, variant="land_only"):
        self.inner = inner
        self.fork_step = fork_step
        self.variant = variant
        self.actions = []
        self.changed = False
        self.reason = None
        self.failure = None

    def __call__(self, observation, configuration):
        try:
            action = self.inner(observation, configuration)
            step = int((observation or {}).get("step", 0) or 0)
            if self.fork_step is not None and step == int(self.fork_step):
                action, changed, reason = add_bundle(action, self.variant)
                self.changed = self.changed or changed
                self.reason = reason
        except BaseException as exc:
            self.failure = repr(exc)
            action = {"farmer": ["PASS"], "hands": [], "market": []}
        self.actions.append(json.loads(json.dumps(action, sort_keys=True)))
        return action


def statuses(env):
    return [str(row.status) for row in env.state]


def rewards(env):
    return [float(row.reward or 0.0) for row in env.state]


def first_buy_land_step(actions):
    for index, action in enumerate(actions):
        if market_has(action, "BUY_LAND"):
            return index
    return None


def run_episode(parent, opponent, seed, seat, fork_step=None, variant="land_only"):
    from kaggle_environments import make

    candidate = ForkActionAgent(parent, fork_step=fork_step, variant=variant)
    observed_opp = ObservedAgent(opponent)
    pair = [candidate, observed_opp] if seat == 0 else [observed_opp, candidate]
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(pair)
    game_rewards = rewards(env)
    return {
        "reward": game_rewards[seat],
        "opponent_reward": game_rewards[1 - seat],
        "status": statuses(env),
        "failure": candidate.failure or observed_opp.failure,
        "changed": candidate.changed,
        "change_reason": candidate.reason,
        "first_buy_land_step": first_buy_land_step(candidate.actions),
        "actions": candidate.actions,
    }


def outcome(delta):
    return 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    margin = (
        z
        * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def run_job(payload):
    try:
        rows = []
        with IsolatedFileAgent(
            payload["parent_path"], startup_timeout=120, action_timeout=120
        ) as parent:
            with IsolatedFileAgent(
                payload["opponent_path"], startup_timeout=120, action_timeout=120
            ) as opponent:
                control = {}
                for seat in (0, 1):
                    control[seat] = run_episode(
                        parent, opponent, payload["seed"], seat
                    )
                    parent.reset()
                    opponent.reset()
                control_first = control[0]["first_buy_land_step"]
                for offset in payload["offsets"]:
                    fork_step = (
                        None
                        if control_first is None
                        else max(0, int(control_first) - int(offset))
                    )
                    for variant in payload["variants"]:
                        for seat in (0, 1):
                            parent.reset()
                            opponent.reset()
                            candidate = run_episode(
                                parent,
                                opponent,
                                payload["seed"],
                                seat,
                                fork_step=fork_step,
                                variant=variant,
                            )
                            delta = candidate["reward"] - control[seat]["reward"]
                            rows.append(
                                {
                                    "opponent": payload["opponent"],
                                    "seed": payload["seed"],
                                    "seat": seat,
                                    "offset": offset,
                                    "fork_step": fork_step,
                                    "variant": variant,
                                    "control_reward": control[seat]["reward"],
                                    "candidate_reward": candidate["reward"],
                                    "delta": delta,
                                    "outcome": outcome(delta),
                                    "changed": candidate["changed"],
                                    "change_reason": candidate["change_reason"],
                                    "control_first_buy_land_step": control_first,
                                    "candidate_first_buy_land_step": candidate[
                                        "first_buy_land_step"
                                    ],
                                    "status": candidate["status"],
                                    "control_status": control[seat]["status"],
                                    "failure": candidate["failure"]
                                    or control[seat]["failure"],
                                }
                            )
        return rows
    except BaseException:
        return [
            {
                "opponent": payload.get("opponent"),
                "seed": payload.get("seed"),
                "error": traceback.format_exc(),
                "outcome": 0.0,
            }
        ]


def summarize(rows):
    by_variant = {}
    for row in rows:
        key = (row.get("variant"), row.get("offset"))
        by_variant.setdefault(key, []).append(row)
    summary = {}
    for (variant, offset), items in sorted(by_variant.items()):
        deltas = [float(row.get("delta", 0.0)) for row in items]
        score = (
            sum(float(row.get("outcome", 0.0)) for row in items) / len(items)
            if items
            else 0.0
        )
        ci_low, ci_high = wilson_ci(score * len(items), len(items))
        key = f"{variant}@{offset}"
        summary[key] = {
            "variant": variant,
            "offset": offset,
            "games": len(items),
            "wins": sum(row.get("outcome") == 1.0 for row in items),
            "draws": sum(row.get("outcome") == 0.5 for row in items),
            "losses": sum(row.get("outcome") == 0.0 for row in items),
            "paired_score": score,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "changed_games": sum(bool(row.get("changed")) for row in items),
            "errors_or_failures": sum(
                bool(
                    row.get("error")
                    or row.get("failure")
                    or row.get("status") != ["DONE", "DONE"]
                    or row.get("control_status") != ["DONE", "DONE"]
                )
                for row in items
            ),
            "mean_delta": sum(deltas) / len(deltas) if deltas else 0.0,
            "min_delta": min(deltas) if deltas else 0.0,
        }
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="5480,5481")
    parser.add_argument(
        "--opponents", default="ahmed_v42,tschinkel_public_fixture"
    )
    parser.add_argument("--offsets", default="6,3,1")
    parser.add_argument(
        "--variants",
        default="land_only,land_plus_tomato,land_plus_wheat",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--out-dir",
        default="src/agent/experiments/results/v44_coupled_macro_teacher",
    )
    args = parser.parse_args()

    seeds = [int(value) for value in args.seeds.split(",") if value]
    offsets = [int(value) for value in args.offsets.split(",") if value]
    variants = [value for value in args.variants.split(",") if value]
    opponent_names = [value for value in args.opponents.split(",") if value]
    unknown = [value for value in variants if value not in VARIANT_BUNDLES]
    if unknown:
        raise SystemExit(f"unknown variants: {unknown}")
    jobs = [
        {
            "parent_path": str(ROOT / PARENT),
            "opponent_path": str(ROOT / OPPONENTS[opponent]),
            "opponent": opponent,
            "seed": seed,
            "offsets": offsets,
            "variants": variants,
        }
        for opponent in opponent_names
        for seed in seeds
    ]
    workers = max(1, min(int(args.workers), len(jobs)))
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    games_path = out_dir / "teacher_games.jsonl"
    with games_path.open("w", encoding="utf-8") as handle:
        if workers == 1:
            groups = (run_job(job) for job in jobs)
            for group in groups:
                rows.extend(group)
                for row in group:
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
        else:
            with ThreadPool(processes=workers) as pool:
                for group in pool.imap_unordered(run_job, jobs):
                    rows.extend(group)
                    for row in group:
                        handle.write(json.dumps(row, sort_keys=True) + "\n")
                    handle.flush()
    report = {
        "kind": "v44_coupled_macro_teacher_summary",
        "parent": PARENT,
        "seeds": seeds,
        "offsets": offsets,
        "variants": variants,
        "opponents": {name: OPPONENTS[name] for name in opponent_names},
        "workers": workers,
        "summary": summarize(rows),
    }
    (out_dir / "teacher_summary.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
