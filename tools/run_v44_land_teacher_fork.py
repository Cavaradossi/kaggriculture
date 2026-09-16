#!/usr/bin/env python3
"""State-replayed land timing teacher for source-locked V44.

Each branch starts from seed zero state and replays the live parent up to the
same fork step, so stateful public agents remain synchronized.  Only the target
seat's action at that fork step is changed.
"""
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


def market_has(action, verb):
    return any(order and order[0] == verb for order in (action.get("market") or []))


def add_buy_land(action):
    market = list(action.get("market") or [])
    if len(market) >= 10 or market_has(action, "BUY_LAND"):
        return action, False
    result = dict(action)
    result["market"] = market + [["BUY_LAND"]]
    return result, True


class ForkActionAgent:
    def __init__(self, inner, fork_step=None):
        self.inner = inner
        self.fork_step = fork_step
        self.actions = []
        self.changed = False
        self.failure = None

    def __call__(self, observation, configuration):
        try:
            action = self.inner(observation, configuration)
            step = int((observation or {}).get("step", 0) or 0)
            if self.fork_step is not None and step == int(self.fork_step):
                action, changed = add_buy_land(action)
                self.changed = self.changed or changed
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


def run_episode(parent, opponent, seed, seat, fork_step=None):
    from kaggle_environments import make

    candidate = ForkActionAgent(parent, fork_step=fork_step)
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
        "first_buy_land_step": first_buy_land_step(candidate.actions),
        "actions": candidate.actions,
    }


def outcome(delta):
    return 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0


def run_job(payload):
    try:
        rows = []
        with IsolatedFileAgent(payload["parent_path"], startup_timeout=120, action_timeout=120) as parent:
            with IsolatedFileAgent(payload["opponent_path"], startup_timeout=120, action_timeout=120) as opponent:
                control = run_episode(parent, opponent, payload["seed"], payload["seat"])
                control_first = control["first_buy_land_step"]
                for offset in payload["offsets"]:
                    parent.reset()
                    opponent.reset()
                    if control_first is None:
                        fork_step = None
                    else:
                        fork_step = max(0, int(control_first) - int(offset))
                    candidate = run_episode(parent, opponent, payload["seed"], payload["seat"], fork_step=fork_step)
                    delta = candidate["reward"] - control["reward"]
                    rows.append({
                        "opponent": payload["opponent"],
                        "seed": payload["seed"],
                        "seat": payload["seat"],
                        "offset": offset,
                        "fork_step": fork_step,
                        "control_reward": control["reward"],
                        "candidate_reward": candidate["reward"],
                        "delta": delta,
                        "outcome": outcome(delta),
                        "changed": candidate["changed"],
                        "control_first_buy_land_step": control_first,
                        "candidate_first_buy_land_step": candidate["first_buy_land_step"],
                        "status": candidate["status"],
                        "control_status": control["status"],
                        "failure": candidate["failure"] or control["failure"],
                    })
        return rows
    except BaseException:
        return [{
            "opponent": payload.get("opponent"),
            "seed": payload.get("seed"),
            "seat": payload.get("seat"),
            "error": traceback.format_exc(),
            "outcome": 0.0,
        }]


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def summarize(rows):
    by_offset = {}
    for row in rows:
        by_offset.setdefault(row["offset"], []).append(row)
    summary = {}
    for offset, items in sorted(by_offset.items()):
        n = len(items)
        score = sum(float(row.get("outcome", 0.0)) for row in items) / n if n else 0.0
        ci_low, ci_high = wilson_ci(score * n, n)
        deltas = [float(row.get("delta", 0.0)) for row in items]
        summary[str(offset)] = {
            "games": n,
            "wins": sum(1 for row in items if row.get("outcome") == 1.0),
            "draws": sum(1 for row in items if row.get("outcome") == 0.5),
            "losses": sum(1 for row in items if row.get("outcome") == 0.0),
            "paired_score": score,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "changed_games": sum(1 for row in items if row.get("changed")),
            "errors_or_failures": sum(1 for row in items if row.get("error") or row.get("failure") or row.get("status") != ["DONE", "DONE"]),
            "mean_delta": sum(deltas) / n if n else 0.0,
            "min_delta": min(deltas) if deltas else 0.0,
        }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="5472,5473")
    parser.add_argument("--opponents", default="ahmed_v42,tschinkel_public_fixture")
    parser.add_argument("--offsets", default="6,3,1")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out-dir", default="src/agent/experiments/results/v44_land_teacher_fork")
    args = parser.parse_args()

    seeds = [int(value) for value in args.seeds.split(",") if value]
    offsets = [int(value) for value in args.offsets.split(",") if value]
    opponent_names = [name for name in args.opponents.split(",") if name]
    jobs = []
    for opponent in opponent_names:
        for seed in seeds:
            for seat in (0, 1):
                jobs.append({
                    "parent_path": str(ROOT / PARENT),
                    "opponent_path": str(ROOT / OPPONENTS[opponent]),
                    "opponent": opponent,
                    "seed": seed,
                    "seat": seat,
                    "offsets": offsets,
                })
    workers = max(1, min(int(args.workers), len(jobs)))
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    games_path = out_dir / "teacher_games.jsonl"
    with games_path.open("w", encoding="utf-8") as handle:
        if workers == 1:
            groups = (run_job(job) for job in jobs)
        else:
            pool = ThreadPool(processes=workers)
            groups = pool.imap_unordered(run_job, jobs)
        try:
            for group in groups:
                rows.extend(group)
                for row in group:
                    handle.write(json.dumps(row, sort_keys=True) + "\n")
                handle.flush()
        finally:
            if workers > 1:
                pool.close()
                pool.join()
    report = {
        "kind": "v44_land_teacher_fork_summary",
        "parent": PARENT,
        "seeds": seeds,
        "offsets": offsets,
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
