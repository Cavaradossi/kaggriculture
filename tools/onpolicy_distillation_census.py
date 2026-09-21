#!/usr/bin/env python3
"""On-policy distillation label census (stage A of CARD-ONPOLICY-DISTILLATION-20260921).

The shipped entry is its own teacher: on the STUDENT's visited states, one worker step at a
time, the teacher's slot action is labelable for the student iff its candidate key exists in
the student's legal candidate list at that state. This tool runs the BC warm start and the
card-25 terminal-PPO checkpoint greedy over the registered census band, dual seat, king
examiner, and reports per-episode labelability plus a per-teacher-verb starvation
histogram, so both readings of the funding line (>= 0.75 on either distribution) carry
information. Offline tooling; spawn pool per repository rules.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import multiprocessing
import os
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.tape_executor_policy import (StudentNetwork, candidate_key_for_action,
                                        choose_worker_action, update_memory)

CARD = "CARD-ONPOLICY-DISTILLATION-20260921"
PREREG = "src/agent/experiments/prereg/onpolicy_distillation_20260921.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "onpolicy_distillation_20260921")
CENSUS_BAND = list(range(1068000, 1068008))
KING_EXAMINER = os.path.join(ROOT, "tests", "fixtures", "opponents", "king-buy30-sell25", "main.py")
LABELABILITY_FUNDING_LINE = 0.75


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_entry(tag):
    spec = importlib.util.spec_from_file_location(tag, os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def candidate_keys_for_slot(observation, worker_index):
    from tools.tape_executor_actions import WorkerState, worker_candidates
    farm = observation["farms"][observation["player"]]
    positions = [farm["farmer"], *farm["hands"]]
    private = observation["private"]
    position = positions[worker_index]
    inventory = (private.get("inventories") or [{}] * len(positions))[worker_index]
    state = WorkerState(position, farm["tiles"][position[1]][position[0]], inventory,
                        private.get("seeds") or {}, private.get("shed") or {},
                        int(observation.get("day") or 0))
    return [key for key, _action in worker_candidates(state)]


def collect_labelled_episode(job):
    """One greedy student episode; returns labelability census and (for stage B) label rows."""
    student_tag, params_path, seed, seat, keep_samples = job
    from kaggle_environments import make
    from tools.tape_executor_policy import state_vector
    from tools.isolated_file_agent import IsolatedFileAgent
    network = StudentNetwork(parameters=json.load(open(params_path, encoding="utf-8")))
    memory = {}
    entry = load_entry("distill_entry_%d_%d" % (int(seed), seat)).Policy(ROOT)
    steps = labelable = 0
    teacher_verbs = Counter()
    starved_verbs = Counter()
    samples = [] if keep_samples else None

    def ours(observation, configuration=None):
        nonlocal steps, labelable
        step = int(observation["step"])
        action = entry.act(observation)
        if step == 718:
            return action
        farm = observation["farms"][observation["player"]]
        positions = [farm["farmer"], *(farm["hands"] or [])]
        submitted = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
        for index in range(min(len(submitted), len(positions))):
            chosen, chosen_key, _c = choose_worker_action(network, observation, index, memory)
            teacher_action = submitted[index]
            teacher_key = candidate_key_for_action(teacher_action)
            keys = candidate_keys_for_slot(observation, index)
            is_labelable = teacher_key in keys
            steps += 1
            labelable += 1 if is_labelable else 0
            verb_class = (teacher_key or "MISSING").split("_")[0]
            teacher_verbs[verb_class] += 1
            if not is_labelable:
                starved_verbs[verb_class] += 1
            if keep_samples and is_labelable:
                samples.append({"worker": index, "step": step,
                                "state": [round(float(v), 6) for v in
                                          state_vector(observation, index, memory)],
                                "keys": keys, "label_index": keys.index(teacher_key),
                                "label_key": teacher_key})
            submitted[index] = chosen
            update_memory(memory, index, chosen, positions[index])
        action["farmer"] = submitted[0]
        action["hands"] = submitted[1:]
        return action

    cash = 0.0
    note = ""
    started = time.time()
    try:
        with IsolatedFileAgent(KING_EXAMINER, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            environment.run([ours, examiner] if seat == 0 else [examiner, ours])
        cash = float(environment.steps[-1][seat]["observation"]["farms"][seat]["money"])
    except Exception as error:
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    return {"student": student_tag, "seed": int(seed), "seat": int(seat), "cash": cash,
            "crash": note, "steps": steps, "labelable": labelable,
            "labelable_frac": round(labelable / steps, 4) if steps else 0.0,
            "teacher_verbs": dict(teacher_verbs), "starved_verbs": dict(starved_verbs),
            "samples": samples, "seconds": round(time.time() - started, 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--band-base", type=int, default=CENSUS_BAND[0])
    parser.add_argument("--band-size", type=int, default=len(CENSUS_BAND))
    parser.add_argument("--students", default="bc,ppo150")
    parser.add_argument("--params", default="")          # single-student override path
    parser.add_argument("--tag", default="")
    parser.add_argument("--keep-samples", action="store_true")
    parser.add_argument("--out-episodes", default="")
    parser.add_argument("--out-summary", default="")
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("run with PYTHONHASHSEED=0")
    os.makedirs(RESULTS, exist_ok=True)
    warm = os.path.join(RESULTS, "bc_warm_start_parameters.json")
    ppo150 = os.path.join(RESULTS, "ppo_checkpoint_150_parameters.json")
    if args.params:
        students = [(args.tag or "single", args.params)]
    else:
        students = [("bc", warm) if t.strip() == "bc" else ("ppo150", ppo150)
                    for t in args.students.split(",")]
    seeds = [args.band_base + i for i in range(args.band_size)]
    jobs = [(tag, path, seed, seat, args.keep_samples)
            for tag, path in students for seed in seeds for seat in (0, 1)]
    episodes = []
    with ProcessPoolExecutor(max_workers=args.workers,
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        handle = open(args.out_episodes or os.path.join(RESULTS, "census_episodes.jsonl"),
                      "w", encoding="utf-8")
        for episode in pool.map(collect_labelled_episode, jobs, chunksize=1):
            samples = episode.pop("samples", None)
            handle.write(json.dumps(episode) + "\n")
            handle.flush()
            episodes.append(episode)
            if samples is not None:
                sample_handle = open(args.out_episodes.replace(".jsonl", "_samples.jsonl")
                                     if args.out_episodes else
                                     os.path.join(RESULTS, "census_samples.jsonl"),
                                     "a", encoding="utf-8")
                for row in samples:
                    row["student"] = episode["student"]
                    row["seed"] = episode["seed"]
                    sample_handle.write(json.dumps(row) + "\n")
                sample_handle.close()
        handle.close()
    summary = {"card": CARD, "prereg": PREREG, "at": stamp(), "episodes": len(episodes),
               "funding_line": LABELABILITY_FUNDING_LINE, "per_student": {}}
    for tag, _path in students:
        rows = [e for e in episodes if e["student"] == tag]
        mean_frac = round(sum(e["labelable_frac"] for e in rows) / max(1, len(rows)), 4)
        starved = Counter()
        totals = Counter()
        for row in rows:
            starved.update(row["starved_verbs"])
            totals.update(row["teacher_verbs"])
        summary["per_student"][tag] = {
            "mean_labelable_frac": mean_frac,
            "passes_funding_line": mean_frac >= LABELABILITY_FUNDING_LINE,
            "mean_cash": round(sum(e["cash"] for e in rows) / max(1, len(rows)), 1),
            "crashes": [e for e in rows if e["crash"]],
            "starvation_histogram": {verb: {"starved": starved.get(verb, 0), "total": totals[verb],
                                            "starve_rate": round(starved.get(verb, 0) / max(1, totals[verb]), 3)}
                                     for verb in sorted(totals)}}
    summary["funding_line_passed"] = any(row["passes_funding_line"]
                                         for row in summary["per_student"].values())
    json.dump(summary, open(args.out_summary or os.path.join(RESULTS, "census.json"),
                            "w", encoding="utf-8"), indent=1)
    print(json.dumps({tag: row["mean_labelable_frac"] for tag, row in
                      summary["per_student"].items()}))
    print("funding_line_passed:", summary["funding_line_passed"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
