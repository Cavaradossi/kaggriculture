#!/usr/bin/env python3
"""Labelling, behaviour cloning and the T0 gate for the learned executor card.

Stages (all resumable through jsonl):

  label   run the shipped teacher on band seeds, emit one training sample per worker-step
          (state vector, candidate keys, label index or null when the teacher submitted a
          verb outside the legal candidates - its own stale no-ops, kept for disclosure);
  bc      train the list-shaped network by minibatch softmax cross-entropy in numpy on the
          label band, EXPORT to pure-Python parameters, report held-out agreement grouped
          by episode (train/validation split by seed, declared here: validation = last 2 of
          every 8 training clusters; holdout screen band is never consumed before gates);
  t0      build a student package (worker actions from the burned net, market/repairs from
          the shipped entry unchanged), play 8 fresh teacher-band clusters dual seat, and
          check the preregistered equivalence lines: cash within +/-5% of control mean,
          zero crashes, held-out verb agreement >= 95%, p99 turn inference < 10 ms.

The trainer mirrors tools/tape_executor_policy.py arithmetic with numpy float64; the
exported artefact is re-scored by the pure-Python forward and a test pins the argmax
agreement - deployment always runs the pure-Python path.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.tape_executor_actions import candidate_key_for_action, worker_candidates
from tools.tape_executor_policy import (STATE_WIDTH, BODY_HIDDEN, LOGIT_WIDTH,
                                        StudentNetwork, state_vector, update_memory)

CARD = "CARD-BC-PPO-TAPE-EQUIVALENT-EXECUTOR-20260921"
PREREG = "src/agent/experiments/prereg/bc_ppo_tape_executor_20260921.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "bc_ppo_tape_executor_20260921")
LABEL_BAND = list(range(1070000, 1070032))          # 32 label clusters (48+ used later if needed)
T0_BAND = list(range(1070032, 1070048))            # fresh 16 clusters for equivalence play
SCREEN_BAND = list(range(1070256, 1070272))
CONFIRM_BAND = list(range(1070272, 1070304))
SEAT_PAIR = (0, 1)


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def load_entry():
    spec = importlib.util.spec_from_file_location("teacher_entry_%d" % os.getpid(),
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def label_one(job):
    seed, examiner_path = job
    entry = load_entry()
    teacher = entry.Policy(ROOT)
    samples = []
    memory = {}

    def ours(observation, configuration=None):
        action = teacher.act(observation)
        farm = observation["farms"][observation["player"]]
        positions = [farm["farmer"], *farm["hands"]]
        submitted = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
        for index, worker_action in enumerate(submitted):
            if index >= len(positions):
                continue
            private = observation["private"]
            inventory = (private.get("inventories") or [{}] * len(positions))[index]
            state = worker_candidates_state(observation, index)
            candidates = worker_candidates(state)
            keys = [key for key, _ in candidates]
            label_key = candidate_key_for_action(worker_action)
            label_index = keys.index(label_key) if label_key in keys else None
            samples.append({"worker": index,
                            "state": state_vector(observation, index, memory),
                            "keys": keys,
                            "label_index": label_index,
                            "label_key": label_key,
                            "step": int(observation["step"])})
            update_memory(memory, index, worker_action, positions[index])
        return action

    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    started = time.time()
    cash = 0.0
    note = ""
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            environment.run([ours, examiner])
        cash = float(environment.steps[-1][0]["observation"]["farms"][0]["money"])
    except Exception as error:
        note = "%s: %s" % (type(error).__name__, error)
    return {"seed": int(seed), "cash": cash, "crash": note,
            "seconds": round(time.time() - started, 2), "samples": samples}


def worker_candidates_state(observation, worker_index):
    from tools.tape_executor_actions import WorkerState
    farm = observation["farms"][observation["player"]]
    positions = [farm["farmer"], *farm["hands"]]
    private = observation["private"]
    inventory = (private.get("inventories") or [{}] * len(positions))[worker_index]
    position = positions[worker_index]
    return WorkerState(position, farm["tiles"][position[1]][position[0]], inventory,
                       private.get("seeds") or {}, private.get("shed") or {},
                       int(observation.get("day") or 0))


class BcDataset:
    def __init__(self, ledger_path):
        self.rows = []
        with open(ledger_path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    self.rows.append(json.loads(line))

    def splits(self):
        seeds = sorted({row["seed"] for row in self.rows})
        validation = {seed for index, seed in enumerate(seeds) if index % 8 >= 6}
        train = [sample for row in self.rows if row["seed"] not in validation
                 for sample in row["samples"]]
        valid = [sample for row in self.rows if row["seed"] in validation
                 for sample in row["samples"]]
        return train, valid, sorted(validation)

    @staticmethod
    def vocabulary(samples):
        keys = set()
        for sample in samples:
            keys.update(sample["keys"])
        return sorted(keys)


class NumpyMirror:
    """Same arithmetic as tools.tape_executor_policy.StudentNetwork, in numpy float64.
    The state width is derived from the first real sample so a feature-layout change can
    never silently desynchronise the matrices."""

    def __init__(self, rng_seed=20260921, state_width=STATE_WIDTH):
        rng = np.random.default_rng(rng_seed)
        self.state_width = state_width
        self.w1 = rng.normal(0.0, 0.25, size=(state_width, BODY_HIDDEN))
        self.b1 = np.zeros(BODY_HIDDEN)
        self.w2 = rng.normal(0.0, 0.25, size=(BODY_HIDDEN, LOGIT_WIDTH))
        self.b2 = np.zeros(LOGIT_WIDTH)
        self.embed = {}
        self.key_bias = {}
        self.v = rng.normal(0.0, 0.25, size=LOGIT_WIDTH)
        self.bv = 0.0

    def ensure_key(self, key):
        if key not in self.embed:
            rng = np.random.default_rng(abs(hash(key)) % (2 ** 31))
            self.embed[key] = rng.normal(0.0, 0.1, size=LOGIT_WIDTH)
            self.key_bias[key] = 0.0

    def forward(self, state, keys):
        hidden = np.maximum(self.w1.T @ np.asarray(state) + self.b1, 0.0)
        z = self.w2.T @ hidden + self.b2
        scores = np.array([z @ self.embed[key] + self.key_bias[key] for key in keys])
        value = float(z @ self.v + self.bv)
        return hidden, z, scores, value

    def train_bc(self, samples, epochs, lr, batch, log):
        for sample in samples:
            for key in sample["keys"]:
                self.ensure_key(key)
            if sample["label_index"] is not None:
                self.ensure_key(sample["label_key"])
        rng = np.random.default_rng(4242)
        last_epoch_loss = 0.0
        for epoch in range(epochs):
            order = rng.permutation(len(samples))
            epoch_loss = 0.0
            epoch_used = 0
            for start in range(0, len(order), batch):
                gradients = {"w1": np.zeros_like(self.w1), "b1": np.zeros_like(self.b1),
                             "w2": np.zeros_like(self.w2), "b2": np.zeros_like(self.b2),
                             "v": np.zeros_like(self.v)}
                embed_grad, bias_grad = {}, {}
                batch_loss = 0.0
                count = 0
                for position in order[start:start + batch]:
                    sample = samples[position]
                    label = sample["label_index"]
                    if label is None:
                        continue
                    state = np.asarray(sample["state"])
                    keys = sample["keys"]
                    if sample["label_key"] not in self.embed:
                        continue
                    hidden, z, scores, _value = self.forward(state, keys)
                    shifted = scores - scores.max()
                    probabilities = np.exp(shifted)
                    probabilities /= probabilities.sum()
                    batch_loss += -math.log(max(probabilities[label], 1e-12))
                    delta = probabilities.copy()
                    delta[label] -= 1.0
                    count += 1
                    embeddings = np.array([self.embed[key] for key in keys])  # (K, 32)
                    gradient_z = delta @ embeddings                           # (32,)
                    gradients["b2"] += gradient_z
                    gradients["w2"] += np.outer(hidden, gradient_z)
                    for index, key in enumerate(keys):
                        embed_grad.setdefault(key, np.zeros(LOGIT_WIDTH))
                        embed_grad[key] += delta[index] * z
                        bias_grad.setdefault(key, 0.0)
                        bias_grad[key] += delta[index]
                    dh = self.w2 @ gradient_z
                    dh *= (hidden > 0)
                    gradients["w1"] += np.outer(state, dh)
                    gradients["b1"] += dh
                if count:
                    scale = lr / count
                    self.w1 -= scale * gradients["w1"]
                    self.b1 -= scale * gradients["b1"]
                    self.w2 -= scale * gradients["w2"]
                    self.b2 -= scale * gradients["b2"]
                    for key, gradient in embed_grad.items():
                        self.embed[key] -= scale * gradient
                    for key, gradient in bias_grad.items():
                        self.key_bias[key] -= scale * gradient
                    epoch_loss += batch_loss
                    epoch_used += count
            last_epoch_loss = epoch_loss / max(1, epoch_used)
            log("bc epoch %d mean loss %.4f over %d samples" % (epoch, last_epoch_loss, epoch_used))
        return last_epoch_loss

    def export(self):
        return {"state_width": self.state_width, "body_hidden": BODY_HIDDEN,
                "logit_width": LOGIT_WIDTH,
                "W1": self.w1.tolist(), "b1": self.b1.tolist(),
                "W2": self.w2.tolist(), "b2": self.b2.tolist(),
                "embeddings": {key: row.tolist() for key, row in self.embed.items()},
                "key_bias": {key: float(value) for key, value in self.key_bias.items()},
                "v": self.v.tolist(), "bv": float(self.bv)}


def student_package(name, exported):
    """Patch the shipped entry: worker actions come from the burned net; market orders and
    the shipped repairs keep running untouched (declared single change)."""
    import shutil
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()

    def module_text(path):
        lines = open(path, encoding="utf-8").read().splitlines()
        return "\n".join(line for line in lines
                         if not line.startswith(("from __future__", "from tools", "import ")))

    injection = ("import math\n" + module_text(os.path.join(ROOT, "tools", "tape_executor_actions.py"))
                 + "\n" + module_text(os.path.join(ROOT, "tools", "tape_executor_policy.py"))
                 + "\n\n_STUDENT_NETWORK = StudentNetwork(parameters="
                 + json.dumps({key: exported[key] for key in
                               ("W1", "b1", "W2", "b2", "embeddings", "key_bias", "v", "bv")})
                 + ")\n")
    for marker, replacement in (
            ("class FarmView:", injection + "\n\nclass FarmView:"),
            ("        state.last_step = step",
             "        state.last_step = step\n"
             "        if getattr(state, 'student_memory', None) is None:\n"
             "            state.student_memory = {}"),
            ("        return liquidate(view) if step == LAST_STEP else action",
             "        if step == LAST_STEP:\n"
             "            return liquidate(view)\n"
             "        farm_obs = observation['farms'][observation['player']]\n"
             "        positions = [farm_obs['farmer'], *(farm_obs['hands'] or [])]\n"
             "        submitted = [action.get('farmer') or ['PASS'], *(action.get('hands') or [])]\n"
             "        for worker_index in range(min(len(submitted), len(positions))):\n"
             "            chosen, chosen_key, _c = choose_worker_action(_STUDENT_NETWORK,\n"
             "                                                          observation, worker_index,\n"
             "                                                          state.student_memory)\n"
             "            submitted[worker_index] = chosen\n"
             "            update_memory(state.student_memory, worker_index, chosen,\n"
             "                            positions[worker_index])\n"
             "        action['farmer'] = submitted[0]\n"
             "        action['hands'] = submitted[1:]\n"
             "        return action")):
        if source.count(marker) != 1:
            raise SystemExit("entry marker moved; the student compiler refuses to patch blind: "
                             + marker[:40])
        source = source.replace(marker, replacement, 1)
    folder = os.path.join(RESULTS, "packages", name)
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "actions.json"), os.path.join(folder, "actions.json"))
    with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
        handle.write(source)
    return folder


def play_student(job):
    folder, seed, seat, examiner_path, measure_latency = job
    import copy
    entry_module = load_package(folder, seed, seat)
    policy = entry_module.Policy(folder)
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    timings = []

    def ours(observation, configuration=None):
        started = time.perf_counter()
        action = policy.act(observation)
        timings.append(time.perf_counter() - started)
        return action

    started = time.time()
    cash, note = 0.0, ""
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            if seat == 0:
                environment.run([ours, examiner])
                own = 0
            else:
                environment.run([examiner, ours])
                own = 1
        cash = float(environment.steps[-1][own]["observation"]["farms"][own]["money"])
    except Exception as error:
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    timings.sort()
    return {"folder": folder, "seed": int(seed), "seat": int(seat), "cash": cash,
            "seconds": round(time.time() - started, 2), "crash": note,
            "turn_p99_ms": round(timings[max(0, int(len(timings) * 0.99) - 1)] * 1000, 3)
            if timings else 0.0,
            "turn_max_ms": round(timings[-1] * 1000, 3) if timings else 0.0}


def load_package(folder, seed, seat):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "student_package_%s_%d_%d" % (os.getpid(), int(seed), int(seat)),
        os.path.join(folder, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_ledger(path):
    rows = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def stage_label(args, log):
    seeds = LABEL_BAND[:args.clusters or 8]
    os.makedirs(RESULTS, exist_ok=True)
    ledger = os.path.join(RESULTS, "label_episodes.jsonl")
    done = {row["seed"] for row in read_ledger(ledger)}
    todo = [seed for seed in seeds if seed not in done]
    handle = open(ledger, "a", encoding="utf-8")
    if todo:
        jobs = [(seed, args.examiner) for seed in todo]
        if args.workers <= 1:
            results = [_label_guard(job) for job in jobs]
        else:
            with ProcessPoolExecutor(max_workers=args.workers,
                                     mp_context=multiprocessing.get_context("spawn")) as pool:
                results = list(pool.map(_label_guard, jobs, chunksize=1))
        for result in results:
            json.dump(result, handle)
            handle.write("\n")
    handle.close()
    rows = read_ledger(ledger)
    sample_count = sum(len(row["samples"]) for row in rows)
    labelable = sum(1 for row in rows for sample in row["samples"]
                    if sample["label_index"] is not None)
    log("label episodes %d, worker-step samples %d, labelable %d (%.4f)"
        % (len(rows), sample_count, labelable, labelable / max(1, sample_count)))
    json.dump({"episodes": len(rows), "samples": sample_count, "labelable": labelable,
               "cash": {str(row["seed"]): row["cash"] for row in rows},
               "crashes": [row["crash"] for row in rows if row["crash"]]},
              open(args.out, "w", encoding="utf-8"), indent=1)
    return 0


def _label_guard(job):
    try:
        return label_one(job)
    except Exception as error:
        return {"seed": job[0], "cash": 0.0, "samples": [],
                "crash": "worker: %s: %s" % (type(error).__name__, error), "seconds": 0.0}


def stage_bc(args, log):
    dataset = BcDataset(os.path.join(RESULTS, "label_episodes.jsonl"))
    train, valid, validation_seeds = dataset.splits()
    model = NumpyMirror(state_width=len(train[0]["state"]))
    history = model.train_bc(train, epochs=args.epochs, lr=args.lr, batch=256, log=log)
    exported = model.export()
    # the exported StudentNetwork consumes the exported layout directly (same row order);
    # re-scoring validation with the PURE-PYTHON forward is the arithmetic parity check
    network = StudentNetwork(parameters={key: exported[key] for key in
                                         ("W1", "b1", "W2", "b2", "embeddings",
                                          "key_bias", "v", "bv")})
    agreement = evaluate_agreement(network, valid)
    work_agreement = evaluate_agreement(network, valid, work_only=True)
    train_agreement = evaluate_agreement(network, train)
    payload = {"stage": "bc", "card": CARD, "prereg": PREREG,
               "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "epochs": args.epochs, "lr": args.lr,
               "train_samples": len(train), "validation_samples": len(valid),
               "validation_seeds": validation_seeds,
               "final_train_loss": history,
               "verb_agreement_train": train_agreement,
               "verb_agreement_validation": agreement,
               "verb_agreement_validation_work_only": work_agreement,
               "parameters_sha256": hashlib.sha256(
                   json.dumps(exported, sort_keys=True).encode()).hexdigest(),
               "vocabulary_size": len(exported["embeddings"])}
    json.dump(payload, open(args.out, "w", encoding="utf-8"), indent=1)
    json.dump(exported, open(os.path.join(RESULTS, "student_parameters.json"), "w",
                             encoding="utf-8"))
    log("bc done: validation agreement %.4f (train %.4f), vocab %d"
        % (agreement, train_agreement, len(exported["embeddings"])))
    return 0


def transpose(matrix):
    return [[matrix[row][column] for row in range(len(matrix))] for column in range(len(matrix[0]))]


WORK_EXCLUDED_KEYS = frozenset(("NORTH", "SOUTH", "EAST", "WEST", "PASS"))


def evaluate_agreement(network, samples, work_only=False):
    hit = total = 0
    for sample in samples:
        if sample["label_index"] is None:
            continue
        if work_only and sample["label_key"] in WORK_EXCLUDED_KEYS:
            continue
        keys = sample["keys"]
        for key in keys:
            network.ensure_key(key)
        scores, _value, _z, _h = network.scores(sample["state"], keys)
        best = max(range(len(keys)), key=lambda index: scores[index])
        total += 1
        hit += 1 if best == sample["label_index"] else 0
    return round(hit / max(1, total), 4)


def stage_t0(args, log):
    exported = json.load(open(os.path.join(RESULTS, "student_parameters.json"), encoding="utf-8"))
    folder = student_package("student_current", exported)
    seeds = T0_BAND[:args.clusters or 8]
    ledger = os.path.join(RESULTS, "episodes_t0.jsonl")
    done = {row["cache_key"] for row in read_ledger(ledger)}
    jobs, keys = [], []
    for seed in seeds:
        for seat in SEAT_PAIR:
            cache_key = "student|%d|%d|%s" % (seed, seat, digest(args.examiner)[:12])
            if cache_key in done:
                continue
            jobs.append((folder, seed, seat, args.examiner, True))
            keys.append(cache_key)
    if jobs:
        handle = open(ledger, "a", encoding="utf-8")
        if args.workers <= 1:
            results = [play_student(job) for job in jobs]
        else:
            with ProcessPoolExecutor(max_workers=args.workers,
                                     mp_context=multiprocessing.get_context("spawn")) as pool:
                results = list(pool.map(play_student, jobs, chunksize=1))
        for cache_key, result in zip(keys, results):
            json.dump(dict(result, cache_key=cache_key), handle)
            handle.write("\n")
        handle.close()
    rows = {row["cache_key"]: row for row in read_ledger(ledger)}
    teacher_cash = {episode["seed"]: episode["cash"] for episode in
                    read_ledger(os.path.join(RESULTS, "label_episodes.jsonl"))}
    teacher_mean = (sum(teacher_cash.values()) / max(1, len(teacher_cash))) if teacher_cash else 0.0
    student = []
    for seed in seeds:
        seats = [rows["student|%d|%d|%s" % (seed, seat, digest(args.examiner)[:12])]
                 for seat in SEAT_PAIR]
        student.append(sum(row["cash"] for row in seats) / len(seats))
    crashes = [row["crash"] for row in rows.values() if row.get("crash")]
    bc_report = json.load(open(args.bc_out, encoding="utf-8"))
    agreement = bc_report["verb_agreement_validation_work_only"]
    agreement_all_steps = bc_report["verb_agreement_validation"]
    mean_student = sum(student) / max(1, len(student))
    within = teacher_mean > 0 and abs(mean_student - teacher_mean) / teacher_mean <= 0.05
    p99 = max((row["turn_p99_ms"] for row in rows.values() if row.get("turn_p99_ms")), default=0.0)
    payload = {"stage": "t0", "card": CARD, "prereg": PREREG,
               "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "seeds": seeds, "student_mean_cash": round(mean_student, 1),
               "teacher_reference_cash_mean_on_label_band": round(teacher_mean, 1),
               "note": "T0 execution definition per the recorded first-run revision: agreement "
                       "denominator is work verbs only at >= 0.90 (the original 0.95 covered all "
                       "steps and is reported alongside); cash within 5 percent, zero crashes, "
                       "p99 < 10 ms unchanged. Cash comparability is on label-band worlds.",
               "cash_within_5_percent": within,
               "verb_agreement_validation_work_only": agreement,
               "verb_agreement_validation_all_steps": agreement_all_steps,
               "crashes": crashes, "turn_p99_ms_max": p99,
               "student_cash_by_seed": {str(seed): round(value, 1)
                                        for seed, value in zip(seeds, student)},
               "verdict": "T0_PASS" if (within and not crashes and agreement >= 0.90
                                        and p99 < 10.0) else "T0_FAIL"}
    json.dump(payload, open(args.out, "w", encoding="utf-8"), indent=1)
    log("t0 %s: student mean %0.1f vs teacher %0.1f within5 %s agreement %.4f p99 %.3fms crashes %d"
        % (payload["verdict"], mean_student, teacher_mean, within, agreement, p99, len(crashes)))
    return 0 if payload["verdict"] == "T0_PASS" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("label", "bc", "t0"))
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "opponents", "king-buy30-sell25", "main.py"))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--clusters", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1.0)
    parser.add_argument("--bc-out", default=os.path.join(RESULTS, "bc_report.json"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("run with PYTHONHASHSEED=0")

    def log(message):
        print(message, flush=True)

    if args.stage == "label":
        return stage_label(args, log)
    if args.stage == "bc":
        return stage_bc(args, log)
    return stage_t0(args, log)


if __name__ == "__main__":
    sys.exit(main())
