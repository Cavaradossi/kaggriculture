#!/usr/bin/env python3
"""Teacher-coverage probe for the learned-executor card (offline, no outcome claim).

Runs the shipped entry (teacher = tape player) against a frozen examiner on given seeds and,
for every step and worker, checks that the action the teacher actually submitted appears in
tools.tape_executor_actions.worker_candidates recomputed from that same observation. A miss
means our mirrored legality or the candidate grammar is wrong somewhere - the exact defect
class this file must eliminate before behaviour cloning starts. Verb counts and miss reasons
go to json; no cash number is ever interpreted here.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.tape_executor_actions import WorkerState, candidate_key_for_action, worker_candidates

CARD = "CARD-BC-PPO-TAPE-EQUIVALENT-EXECUTOR-20260921"


def load_entry():
    spec = importlib.util.spec_from_file_location("teacher_entry", os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def states_from(observation):
    farm = observation["farms"][observation["player"]]
    private = observation["private"]
    day = int(observation.get("day") or 0)
    positions = [farm["farmer"], *farm["hands"]]
    seeds = private.get("seeds") or {}
    shed = private.get("shed") or {}
    inventories = private.get("inventories") or []
    tiles = farm["tiles"]
    states = []
    for index, position in enumerate(positions):
        x, y = int(position[0]), int(position[1])
        tile = tiles[y][x]
        states.append(WorkerState(position, tile,
                                  inventories[index] if index < len(inventories) else {},
                                  seeds, shed, day))
    return states


def run_seed(seed, examiner_path):
    from kaggle_environments import make
    entry = load_entry()
    teacher = entry.Policy(ROOT)
    misses = Counter()
    seen = Counter()
    total_workers = 0
    examples = {}

    def ours(observation, configuration=None):
        nonlocal total_workers
        action = teacher.act(observation)
        observation_copy = json.loads(json.dumps(observation))
        states = states_from(observation_copy)
        submitted = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
        for index, worker_action in enumerate(submitted):
            if index >= len(states):
                misses["worker_count_exceeds_view"] += 1
                continue
            total_workers += 1
            key = candidate_key_for_action(worker_action)
            seen[key] += 1
            candidate_keys = {candidate[0] for candidate in worker_candidates(states[index])}
            if key not in candidate_keys:
                misses[key] += 1
                examples.setdefault(key, {
                    "step": int(observation_copy["step"]),
                    "action": worker_action,
                    "position": [states[index].x, states[index].y],
                    "tile": states[index].tile if isinstance(states[index].tile, str) else
                            (states[index].tile or {}).get("kind", "object"),
                    "candidate_keys": sorted(candidate_keys),
                })
        return action

    from tools.isolated_file_agent import IsolatedFileAgent
    with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, examiner])
    return {"seed": int(seed), "worker_steps": total_workers,
            "verb_seen": dict(seen), "misses": dict(misses),
            "miss_examples": examples, "miss_rate": round(sum(misses.values()) / max(1, total_workers), 5)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default="1070000,1070001")
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "opponents", "king-buy30-sell25", "main.py"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("run with PYTHONHASHSEED=0")
    report = {"card": CARD, "kind": "teacher_coverage_probe",
              "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "examiner_sha256": __import__("hashlib").sha256(open(args.examiner, "rb").read()).hexdigest(),
              "episodes": [run_seed(int(seed), args.examiner) for seed in args.seeds.split(",") if seed.strip()]}
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(report, open(args.out, "w", encoding="utf-8"), indent=1)
    for episode in report["episodes"]:
        print("seed %d worker-steps %d miss rate %.5f misses %s"
              % (episode["seed"], episode["worker_steps"], episode["miss_rate"],
                 json.dumps(episode["misses"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
