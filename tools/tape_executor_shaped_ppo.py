#!/usr/bin/env python3
"""Day-potential shaped PPO of the burned executor (card 26, the reward-horizon ablation).

CARD-SHAPED-DAY-POTENTIAL-PPO-20260921. Identical in schedule, hyperparameters, opponent
mix, and gates to card 25; the ONE registered change is credit placement: each row's
reward is the own-farm cash difference to that worker chain's next observation (potential-
based shaping, Ng-Harada-Russell gamma-1 case), so the per-chain return telescopes to the
same terminal-money total while credit lands on the day the engine booked it. Modes:

  train     runs the registered schedule: 150 updates x 64 episodes, opponent mix declared
            per batch (50 percent frozen king examiner, 25 percent shipped-tape mirror,
            25 percent BC snapshot mirror), clipped-surrogate updates on the numpy mirror,
            a greedy checkpoint every 15 updates evaluated on the checkpoint band;
            resumable: the schedule is a pure function of the update index and the current
            parameters live in train_state.json after every committed update;
  gate      runs a registered gate (P0 parity / P1 train improvement / P2 screen / P3
            confirm) as paired candidate-versus-control playthroughs and writes the
            funding-line verdict.

Collection ledgers are deliberately EPHEMERAL: gradients are computed in-process and only
the update curve (one row per update), the checkpoint evaluations, and the checkpoint
parameters persist - see the preregistration budget note.

Reward is terminal own money only (gamma 1). Rows are per-worker decision traces; GAE with
lambda 0.95 runs along each worker's own row chain, the terminal row carrying the cash.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import multiprocessing
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.tape_executor_policy import (BODY_HIDDEN, LOGIT_WIDTH, STATE_WIDTH, StudentNetwork,
                                        candidate_key_for_action, choose_worker_action,
                                        state_vector, update_memory)
from tools.tape_executor_actions import worker_candidates
from tools.tape_executor_trainer import play_student, student_package

CARD = "CARD-SHAPED-DAY-POTENTIAL-PPO-20260921"
PREREG = "src/agent/experiments/prereg/shaped_day_potential_ppo_20260921.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "shaped_horizon_ppo_20260921")
CHECKPOINT_BAND = list(range(1069048, 1069056))
COLLECTION_BAND = list(range(1069056, 1069256))
TRAIN_IMPROVEMENT_BAND = list(range(1069056, 1069072))
SCREEN_BAND = list(range(1069256, 1069272))
CONFIRM_BAND = list(range(1069272, 1069304))
KING_EXAMINER = os.path.join(ROOT, "tests", "fixtures", "opponents",
                             "king-buy30-sell25", "main.py")
TSCHINKEL_EXAMINER = os.path.join(ROOT, "tests", "fixtures", "submissions",
                                  "tschinkel", "main.py")
UPDATES = 150
EPISODES_PER_UPDATE = 64
GRAD_ROWS_PER_EPISODE = 320
CHECKPOINT_EVERY = 15
CLIP = 0.2
ENTROPY_BONUS = 0.01
VALUE_COEFFICIENT = 0.5
ADAM_LR = 2.5e-4
PASSES_PER_BATCH = 4
GAE_LAMBDA = 0.95
MINIBATCH_ROWS = 512
SEED = 20260921
ONE_SIDED_Z = 1.6449
EPISODE_CAP = 12000
OPPONENT_PATTERN = ("king", "king", "tape_mirror", "bc_mirror")


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Mirror:
    """numpy parameters and PPO gradients over the exact pure-Python arithmetic."""

    def __init__(self, parameters):
        self.w1 = np.array(parameters["W1"], dtype=np.float64)
        self.b1 = np.array(parameters["b1"], dtype=np.float64)
        self.w2 = np.array(parameters["W2"], dtype=np.float64)
        self.b2 = np.array(parameters["b2"], dtype=np.float64)
        self.embed = {key: np.array(row, dtype=np.float64)
                      for key, row in parameters["embeddings"].items()}
        self.key_bias = {key: float(value) for key, value in parameters["key_bias"].items()}
        self.v = np.array(parameters["v"], dtype=np.float64)
        self.bv = float(parameters["bv"])
        self.key_init_rng = np.random.default_rng(SEED)
        self.adam = {}
        self.adam_t = 0

    def ensure_key(self, key):
        if key in self.embed:
            return False
        self.embed[key] = self.key_init_rng.uniform(-0.1, 0.1, size=LOGIT_WIDTH)
        self.key_bias[key] = 0.0
        return True

    def forward(self, state, keys):
        hidden = np.maximum(self.w1.T @ state + self.b1, 0.0)
        z = self.w2.T @ hidden + self.b2
        matrix = np.stack([self.embed[key] for key in keys])
        scores = matrix @ z + np.array([self.key_bias[key] for key in keys])
        value = float(z @ self.v + self.bv)
        return hidden, z, scores, value

    def ppo_update(self, minibatch):
        """One adam step on the loss -mean(clipped surrogate) - entropy bonus
        + value coefficient * mean squared value error, averaged over the minibatch."""
        gradients = {"w1": np.zeros_like(self.w1), "b1": np.zeros_like(self.b1),
                     "w2": np.zeros_like(self.w2), "b2": np.zeros_like(self.b2),
                     "v": np.zeros_like(self.v), "bv": 0.0}
        embed_grad = {key: np.zeros(LOGIT_WIDTH) for key in self.embed}
        bias_grad = {key: 0.0 for key in self.key_bias}
        objective = value_error = entropy_sum = 0.0
        clipped_count = 0
        for row in minibatch:
            state = np.asarray(row["state"])
            keys = row["keys"]
            hidden, z, scores, value = self.forward(state, keys)
            shifted = scores - scores.max()
            exponentials = np.exp(shifted)
            probabilities = exponentials / exponentials.sum()
            chosen = row["chosen"]
            log_probability = math.log(max(probabilities[chosen], 1e-12))
            ratio = math.exp(log_probability - row["logprob"])
            advantage = row["advantage"]
            unclipped = ratio * advantage
            bounded_ratio = min(max(ratio, 1 - CLIP), 1 + CLIP)
            objective += min(unclipped, bounded_ratio * advantage)
            value_error += 0.5 * (value - row["ret"]) ** 2
            log_all = np.log(probabilities + 1e-12)
            entropy = -float(probabilities @ log_all)
            entropy_sum += entropy
            if unclipped <= bounded_ratio * advantage:               # gradient flows
                delta = advantage * ratio * probabilities            # d(-ratio*A)/ds
                delta = delta.copy()
                delta[chosen] -= advantage * ratio
            else:                                                    # clip holds the row
                clipped_count += 1
                delta = np.zeros(len(keys))
            delta += ENTROPY_BONUS * probabilities * (log_all + entropy)
            value_delta = VALUE_COEFFICIENT * (value - row["ret"])
            embeddings = np.stack([self.embed[key] for key in keys])
            gradient_z = delta @ embeddings + value_delta * self.v          # score + value path
            gradients["b2"] += gradient_z
            gradients["w2"] += np.outer(hidden, gradient_z)
            for index, key in enumerate(keys):
                embed_grad[key] += delta[index] * z
                bias_grad[key] += delta[index]
            gradients["v"] += value_delta * z
            gradients["bv"] += value_delta
            dh = self.w2 @ gradient_z
            dh *= (hidden > 0)
            gradients["w1"] += np.outer(state, dh)
            gradients["b1"] += dh
        scale = 1.0 / max(1, len(minibatch))
        for name in ("w1", "b1", "w2", "b2", "v"):
            setattr(self, name, self._adam_tensor(name, gradients[name] * scale))
        self.bv = self._adam_scalar("bv", gradients["bv"] * scale)
        for key, gradient in embed_grad.items():
            self.embed[key] = self._adam_tensor("embed:" + key, gradient * scale, self.embed[key])
        for key, gradient in bias_grad.items():
            self.key_bias[key] = self._adam_scalar("bias:" + key, gradient * scale,
                                                   self.key_bias[key])
        count = max(1, len(minibatch))
        return {"objective": objective / count, "value_error": value_error / count,
                "entropy": entropy_sum / count, "clipped": clipped_count, "rows": count}

    def _adam_tensor(self, name, gradient, target=None):
        moment, velocity = self.adam.get(name, (np.zeros_like(gradient), np.zeros_like(gradient)))
        moment = 0.9 * moment + 0.1 * gradient
        velocity = 0.999 * velocity + 0.001 * gradient ** 2
        self.adam[name] = (moment, velocity)
        step = ADAM_LR * (moment / (1 - 0.9 ** self.adam_t)) / (
            np.sqrt(velocity / (1 - 0.999 ** self.adam_t)) + 1e-8)
        if target is None:
            target = getattr(self, name)
        return target - step

    def _adam_scalar(self, name, gradient, target=None):
        moment, velocity = self.adam.get(name, (0.0, 0.0))
        moment = 0.9 * moment + 0.1 * gradient
        velocity = 0.999 * velocity + 0.001 * gradient ** 2
        self.adam[name] = (moment, velocity)
        step = ADAM_LR * (moment / (1 - 0.9 ** self.adam_t)) / (
            math.sqrt(velocity / (1 - 0.999 ** self.adam_t)) + 1e-8)
        if target is None:
            target = getattr(self, name)
        return target - step

    def parameters(self):
        return {"W1": self.w1.tolist(), "b1": self.b1.tolist(),
                "W2": self.w2.tolist(), "b2": self.b2.tolist(),
                "embeddings": {key: self.embed[key].tolist() for key in sorted(self.embed)},
                "key_bias": {key: self.key_bias[key] for key in sorted(self.key_bias)},
                "v": self.v.tolist(), "bv": self.bv}

    def save(self, path):
        directory = os.path.dirname(path)
        os.makedirs(directory, exist_ok=True)
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as handle:
            json.dump(self.parameters(), handle)
        os.replace(tmp_path, path)


def choose_with_logprob(network, observation, worker_index, memory, rng):
    """Sampled worker action plus the raw training row for that decision."""
    farm = observation["farms"][observation["player"]]
    positions = [farm["farmer"], *farm["hands"]]
    private = observation["private"]
    position = positions[worker_index]
    inventory = (private.get("inventories") or [{}] * len(positions))[worker_index]
    from tools.tape_executor_actions import WorkerState
    state = WorkerState(position, farm["tiles"][position[1]][position[0]], inventory,
                        private.get("seeds") or {}, private.get("shed") or {},
                        int(observation.get("day") or 0))
    candidates = worker_candidates(state)
    keys = [key for key, _action in candidates]
    known_keys = [key for key in keys if key not in network.embeddings]
    features = state_vector(observation, worker_index, memory)
    probabilities, value = network.probabilities(features, keys)
    roll = rng.random()
    chosen = len(keys) - 1
    cumulative = 0.0
    for index, probability in enumerate(probabilities):
        cumulative += probability
        if roll <= cumulative:
            chosen = index
            break
    key, action = candidates[chosen]
    row = {"worker": worker_index, "step": int(observation["step"]),
           "cash": float(farm["money"]),
           "state": [round(float(item), 6) for item in features],
           "keys": keys, "chosen": chosen,
           "logprob": math.log(max(probabilities[chosen], 1e-12)), "value": float(value)}
    return action, key, row, known_keys


def finish_rows_with_gae(rows_by_worker, cash):
    """GAE(lambda) per worker chain under gamma 1 with day-potential rewards.

    r_t = cash(row_{t+1}) - cash(row_t), and the last row carries (terminal cash - its own
    cash); per chain the rewards telescope to terminal minus first-observed cash, the same
    total return card 25 used, redistributed to the steps where the engine booked money."""
    flat = []
    for _worker, rows in sorted(rows_by_worker.items()):
        advantage_next = 0.0
        value_next = 0.0
        cash_next = cash
        for offset, row in enumerate(reversed(rows)):
            reward = cash_next - row["cash"]
            cash_next = row["cash"]
            delta = reward + value_next - row["value"]
            advantage = delta + (GAE_LAMBDA * advantage_next if offset else 0.0)
            row["advantage"] = advantage
            row["ret"] = advantage + row["value"]
            advantage_next = advantage
            value_next = row["value"]
            flat.append(row)
    return flat


def load_entry(tag):
    spec = importlib.util.spec_from_file_location(tag, os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def collect_episode(job):
    """One sampled episode for the current parameters; returns its rows with GAE applied."""
    params_path, seed, seat, role, opponent_params_path, examiner_path, rng_seed = job
    rng = random.Random(rng_seed)
    network = StudentNetwork(parameters=json.load(open(params_path, encoding="utf-8")))
    snapshot = None
    if role == "bc_mirror":
        snapshot = StudentNetwork(
            parameters=json.load(open(opponent_params_path, encoding="utf-8")))
    memory = {}
    rows_by_worker = {}
    new_keys = []

    def ours(observation, configuration=None):
        step = int(observation["step"])
        if not hasattr(ours, "policy"):
            ours.policy = load_entry("ppo_tape_player").Policy(ROOT)
        action = ours.policy.act(observation)
        if step == 718:
            return action
        farm = observation["farms"][observation["player"]]
        positions = [farm["farmer"], *(farm["hands"] or [])]
        submitted = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
        for index in range(min(len(submitted), len(positions))):
            chosen, chosen_key, row, unseen = choose_with_logprob(network, observation, index,
                                                                  memory, rng)
            if unseen:
                new_keys.extend(unseen)
            submitted[index] = chosen
            rows_by_worker.setdefault(index, []).append(row)
            update_memory(memory, index, chosen, positions[index])
        action["farmer"] = submitted[0]
        action["hands"] = submitted[1:]
        return action

    def opponent(observation, configuration=None):
        step = int(observation["step"])
        if role == "tape_mirror":
            if not hasattr(opponent, "policy"):
                opponent.policy = load_entry("ppo_tape_mirror").Policy(ROOT)
            return opponent.policy.act(observation)
        if not hasattr(opponent, "policy"):
            opponent.policy = load_entry("ppo_bc_base").Policy(ROOT)
        action = opponent.policy.act(observation)
        if step == 718:
            return action
        farm = observation["farms"][observation["player"]]
        positions = [farm["farmer"], *(farm["hands"] or [])]
        submitted = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
        if not hasattr(opponent, "memory"):
            opponent.memory = {}
        for index in range(min(len(submitted), len(positions))):
            chosen, _key, _candidates = choose_worker_action(snapshot, observation, index,
                                                             opponent.memory)
            submitted[index] = chosen
            update_memory(opponent.memory, index, chosen, positions[index])
        action["farmer"] = submitted[0]
        action["hands"] = submitted[1:]
        return action

    rows = []
    cash = 0.0
    opponent_cash = 0.0
    note = ""
    started = time.time()
    try:
        from kaggle_environments import make
        if role == "king":
            from tools.isolated_file_agent import IsolatedFileAgent
            with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
                environment = make("kaggriculture", configuration={"seed": int(seed)})
                environment.run([ours, examiner] if seat == 0 else [examiner, ours])
        else:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            environment.run([ours, opponent] if seat == 0 else [opponent, ours])
        cash = float(environment.steps[-1][seat]["observation"]["farms"][seat]["money"])
        opponent_cash = float(environment.steps[-1][1 - seat]["observation"]["farms"]
                              [1 - seat]["money"])
        rows = finish_rows_with_gae(rows_by_worker, cash)
    except Exception as error:
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    # the last recorded chain must not leak the closure; rows are plain data now
    return {"seed": int(seed), "seat": int(seat), "role": role, "cash": cash,
            "opponent_cash": opponent_cash, "crash": note,
            "seconds": round(time.time() - started, 2),
            "rows": rows, "new_keys": sorted(set(new_keys))}


def subsample_rows(rows, rng):
    if len(rows) <= GRAD_ROWS_PER_EPISODE:
        return list(rows)
    return rng.sample(rows, GRAD_ROWS_PER_EPISODE)


def update_jobs(update_index, episodes):
    """Deterministic schedule: seeds come from the band by update index, opponents from the
    declared 50/25/25 pattern, seats paired per seed within the update."""
    jobs = []
    pairs = episodes // 2
    for pair in range(pairs):
        seed = COLLECTION_BAND[(update_index * pairs + pair) % len(COLLECTION_BAND)]
        for seat in (0, 1):
            global_index = update_index * episodes + pair * 2 + seat
            role = OPPONENT_PATTERN[global_index % 4]
            jobs.append((seed, seat, role, global_index))
    return jobs


def run_update(pool, mirror, update_index, episodes, log):
    params_path = os.path.join(RESULTS, "ephemera", "params_update_%04d.json" % update_index)
    os.makedirs(os.path.dirname(params_path), exist_ok=True)
    with open(params_path, "w", encoding="utf-8") as handle:
        json.dump(mirror.parameters(), handle)
    warm = os.path.join(RESULTS, "bc_warm_start_parameters.json")
    jobs = [(params_path, seed, seat, role, warm, KING_EXAMINER, SEED + 100003 * update_index + g)
            for seed, seat, role, g in update_jobs(update_index, episodes)]
    collected = list(pool.map(collect_episode, jobs))
    rows = []
    new_keys = set()
    cash_by_role = {}
    crashes = []
    for episode in collected:
        rows.extend(episode["rows"])
        new_keys.update(episode["new_keys"])
        for key in episode["new_keys"]:
            mirror.ensure_key(key)
        cash_by_role.setdefault(episode["role"], []).append(episode["cash"])
        if episode["crash"]:
            crashes.append({"seed": episode["seed"], "seat": episode["seat"],
                            "role": episode["role"], "crash": episode["crash"]})
    rng = random.Random(SEED + update_index)
    sampled = []
    for episode in collected:
        sampled.extend(subsample_rows(episode["rows"], rng))
    if sampled:
        advantages = np.array([row["advantage"] for row in sampled])
        mean_advantage = float(advantages.mean())
        std_advantage = float(advantages.std()) or 1.0
        for row in sampled:
            row["advantage"] = (row["advantage"] - mean_advantage) / std_advantage
    else:
        mean_advantage = std_advantage = 0.0
    stats_sum = {"objective": 0.0, "value_error": 0.0, "entropy": 0.0, "clipped": 0}
    minibatch_steps = 0
    for _passed in range(PASSES_PER_BATCH):
        order = np.arange(len(sampled))
        rng.shuffle(order)
        for start in range(0, len(order), MINIBATCH_ROWS):
            minibatch = [sampled[index] for index in order[start:start + MINIBATCH_ROWS]]
            if not minibatch:
                continue
            mirror.adam_t += 1
            stats = mirror.ppo_update(minibatch)
            for name in stats_sum:
                stats_sum[name] += stats[name]
            minibatch_steps += 1
    divisor = max(1, minibatch_steps)
    curve = {"update": update_index, "at": stamp(),
             "episodes": len(collected),
             "mean_cash": {role: round(sum(values) / len(values), 1)
                           for role, values in sorted(cash_by_role.items())},
             "min_cash": {role: round(min(values), 1)
                          for role, values in sorted(cash_by_role.items())},
             "gradient_rows": len(sampled), "advantage_sd_before_norm": round(std_advantage, 1),
             "objective": round(stats_sum["objective"] / divisor, 4),
             "value_error": round(stats_sum["value_error"] / divisor, 1),
             "entropy": round(stats_sum["entropy"] / divisor, 4),
             "clipped_rows": stats_sum["clipped"],
             "collection_seconds": round(sum(e["seconds"] for e in collected), 1),
             "new_keys": sorted(new_keys), "crashes": crashes}
    try:
        os.remove(params_path)
    except OSError:
        pass
    return curve


def fresh_pool(workers):
    return ProcessPoolExecutor(max_workers=workers,
                               mp_context=multiprocessing.get_context("spawn"))


def map_episodes(jobs, eval_workers=6):
    """Dedicated short-lived pool for gate/checkpoint playthroughs: the collection pool
    stays closed while examiner children run (the 2026-09-20T19:50Z ckpt_015 incident:
    twelve resident collection workers plus twelve examiner children exhausted commit
    memory and produced MemoryError crashes on a perfectly good checkpoint). Episodes
    that crashed on a harness resource error are retried once at half width; any crash
    that survives the retry is candidate behaviour and stays counted."""
    with fresh_pool(eval_workers) as pool:
        results = list(pool.map(play_student, jobs, chunksize=1))
    retry = [index for index, row in enumerate(results)
             if row["crash"] and ("MemoryError" in row["crash"] or "TimeoutError" in row["crash"]
                                  or "EOFError" in row["crash"])]
    if retry:
        with fresh_pool(max(2, eval_workers // 2)) as pool:
            retried = list(pool.map(play_student, [jobs[index] for index in retry],
                                    chunksize=1))
        for index, row in zip(retry, retried):
            results[index] = row
    return results


def evaluate_checkpoints(params_path, tag, examiner_path, band, eval_workers=6):
    exported = json.load(open(params_path, encoding="utf-8"))
    folder = student_package("ppo25_" + tag, exported)
    jobs = [(folder, seed, seat, examiner_path, True) for seed in band for seat in (0, 1)]
    played = map_episodes(jobs, eval_workers)
    per_seed = {}
    for row in played:
        per_seed.setdefault(row["seed"], []).append(row)
    clusters = {seed: round(sum(r["cash"] for r in rows) / len(rows), 1)
                for seed, rows in sorted(per_seed.items())}
    mean_cash = round(sum(clusters.values()) / max(1, len(clusters)), 1)
    crashes = [r for r in played if r["crash"]]
    p99 = max(r["turn_p99_ms"] for r in played) if played else 0.0
    return {"tag": tag, "params_sha": digest(params_path), "folder": folder,
            "clusters": clusters, "mean_cash": mean_cash, "episodes": len(played),
            "crashes": crashes, "turn_p99_ms": round(p99, 3)}


def paired_stats(candidate_rows, control_rows):
    """Cluster (seed) paired margins: seats averaged within cluster, never treated as two draws."""
    def by_seed(rows):
        table = {}
        for row in rows:
            table.setdefault(int(row["seed"]), []).append(float(row["cash"]))
        return {seed: sum(values) / len(values) for seed, values in table.items()}

    candidate, control = by_seed(candidate_rows), by_seed(control_rows)
    margins = np.array([candidate[seed] - control[seed] for seed in sorted(candidate)
                        if seed in control])
    if len(margins) < 2:
        return {"clusters": int(len(margins)), "error": "insufficient paired clusters"}
    mean = float(margins.mean())
    sd = float(margins.std(ddof=1))
    lower_bound = mean - ONE_SIDED_Z * sd / math.sqrt(len(margins))
    return {"clusters": int(len(margins)),
            "mean_paired_cash_difference": round(mean, 1),
            "cluster_sd": round(sd, 1),
            "one_sided_95_lower_bound": round(lower_bound, 1),
            "positive_clusters": int((margins > 0).sum()),
            "per_cluster": {int(seed): round(candidate[seed] - control[seed], 1)
                            for seed in sorted(candidate) if seed in control}}


def play_paired_band(params_path, band, examiner_path, tag, eval_workers=6):
    exported = json.load(open(params_path, encoding="utf-8"))
    folder = student_package("ppo25_gate_" + tag, exported)
    jobs = [(folder, seed, seat, examiner_path, True) for seed in band for seat in (0, 1)]
    jobs += [(ROOT, seed, seat, examiner_path, False) for seed in band for seat in (0, 1)]
    played = map_episodes(jobs, eval_workers)
    candidate = [row for row in played if row["folder"] == folder]
    control = [row for row in played if row["folder"] == ROOT]
    stats = paired_stats(candidate, control)
    stats["candidate_mean_cash"] = round(sum(r["cash"] for r in candidate) / max(1, len(candidate)), 1)
    stats["control_mean_cash"] = round(sum(r["cash"] for r in control) / max(1, len(control)), 1)
    stats["candidate_crashes"] = [r for r in candidate if r["crash"]]
    stats["control_crashes"] = [r for r in control if r["crash"]]
    stats["turn_p99_ms"] = round(max((r["turn_p99_ms"] for r in candidate), default=0.0), 3)
    stats["params_sha"] = digest(params_path)
    stats["episodes"] = len(played)

    def seed_means(rows):
        table = {}
        for row in rows:
            table.setdefault(int(row["seed"]), []).append(float(row["cash"]))
        return {seed: round(sum(values) / len(values), 1) for seed, values in sorted(table.items())}

    stats["per_seed_candidate"] = seed_means(candidate)
    stats["per_seed_control"] = seed_means(control)
    return stats


def gate_p0(log):
    """Sampler/exporter parity: the BC snapshot replayed through this runner's greedy
    package must reproduce the card-24 T0 recorded cash within 2 percent, same seeds."""
    reference_path = os.path.join(RESULTS, "t0_reference_from_card24.json")
    if not os.path.isfile(reference_path):
        raise SystemExit("P0 needs the card-24 T0 reference (t0_reference_from_card24.json)")
    reference = json.load(open(reference_path, encoding="utf-8"))["entries"]
    band = sorted({int(row["seed"]) for row in reference})
    stats = play_paired_band(os.path.join(RESULTS, "bc_warm_start_parameters.json"),
                             band, KING_EXAMINER, "p0")
    checks = []
    for entry in reference:
        seed = int(entry["seed"])
        replayed = stats["per_seed_candidate"].get(seed)
        within = (replayed is not None and entry["cash"] > 0
                  and abs(replayed - entry["cash"]) <= 0.02 * entry["cash"])
        checks.append({"seed": seed, "card24_t0_cash": entry["cash"],
                       "ppo_runner_replay_cash": replayed, "within_2_percent": within})
    passed = bool(checks) and all(row["card24_t0_cash"] <= 0 or row["within_2_percent"]
                                  for row in checks)
    log(json.dumps({"p0_checks": checks, "passed": passed}, indent=2))
    return {"checks": checks, "funding_lines_passed": passed,
            "candidate_mean_cash": stats["candidate_mean_cash"],
            "control_mean_cash": stats["control_mean_cash"],
            "episodes": stats["episodes"]}


def baseline_bc_on_checkpoint_band():
    """S0 instrument: the warm start's greedy cash on this card's checkpoint band, once,
    so the early-stop comparison and the cross-card reading have a common baseline."""
    stats = evaluate_checkpoints(os.path.join(RESULTS, "bc_warm_start_parameters.json"),
                                 "s0_bc_baseline", KING_EXAMINER, CHECKPOINT_BAND[:8])
    out = os.path.join(RESULTS, "s0_bc_baseline.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump({"card": CARD, "at": stamp(), "report": stats}, handle, indent=2)
    print("s0 bc baseline mean cash %.1f (wrote %s)" % (stats["mean_cash"], out), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("smoke", "train", "gate",
                                                          "reevaluate", "baseline"))
    parser.add_argument("--updates", type=int, default=None)
    parser.add_argument("--episodes", type=int, default=EPISODES_PER_UPDATE)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--checkpoint-every", type=int, default=CHECKPOINT_EVERY)
    parser.add_argument("--params", default=os.path.join(RESULTS, "bc_warm_start_parameters.json"))
    parser.add_argument("--level", default="p1", choices=("p0", "p1", "p2", "p3"))
    parser.add_argument("--start-update", type=int, default=0)
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("run with PYTHONHASHSEED=0")
    os.makedirs(RESULTS, exist_ok=True)

    def log(message):
        print(message, flush=True)

    multiprocessing_note = ("spawn pool; workers sized to free RAM by the driver command;"
                            " gate and checkpoint playthroughs use map_episodes (dedicated"
                            " 6-worker pool plus one harness-error retry)")
    if args.mode == "baseline":
        baseline_bc_on_checkpoint_band()
        return 0

    if args.mode == "gate":
        if args.level == "p0":
            report = gate_p0(log)
        else:
            bands = {"p1": (TRAIN_IMPROVEMENT_BAND, KING_EXAMINER),
                     "p2": (SCREEN_BAND, KING_EXAMINER),
                     "p3": (CONFIRM_BAND, TSCHINKEL_EXAMINER)}
            band, examiner = bands[args.level]
            params_path = args.params
            if not os.path.isfile(params_path):
                raise SystemExit("gate needs the best checkpoint parameters file")
            log("gate %s on band %d-%d examiner %s params %s"
                % (args.level, band[0], band[-1], os.path.basename(examiner), params_path))
            report = play_paired_band(params_path, band, examiner, args.level)
            if "error" in report:
                report["funding_lines_passed"] = False
            else:
                lines = {"p1": report["mean_paired_cash_difference"] > 0,
                         "p2": (report["mean_paired_cash_difference"] >= 2000
                                and report["one_sided_95_lower_bound"] > 0
                                and report["positive_clusters"] >= 11
                                and not report["candidate_crashes"]
                                and report["turn_p99_ms"] < 10.0),
                         "p3": (report["mean_paired_cash_difference"] > 0
                                and report["one_sided_95_lower_bound"] > 0)}
                report["funding_lines_passed"] = bool(lines[args.level])
        out_path = os.path.join(RESULTS, "gate_%s.json" % args.level)
        with open(out_path, "w", encoding="utf-8") as handle:
            json.dump({"card": CARD, "prereg": PREREG, "at": stamp(),
                       "level": args.level, "report": report,
                       "multiprocessing_note": multiprocessing_note}, handle, indent=2)
        log("wrote " + out_path)
        return 0

    if args.mode == "reevaluate":
        evals_path = os.path.join(RESULTS, "checkpoint_evals.jsonl")
        rows = [json.loads(line) for line in open(evals_path, encoding="utf-8") if line.strip()]
        for position, row in enumerate(rows):
            if not row["crashes"]:
                continue
            params_path = os.path.join(RESULTS, "checkpoints", row["tag"] + "_params.json")
            fresh = evaluate_checkpoints(params_path, row["tag"] + "_rerun", KING_EXAMINER,
                                         CHECKPOINT_BAND[:8])
            fresh["tag"] = row["tag"]
            fresh["rerun_note"] = ("re-evaluated 2026-09-20 after the map_episodes harness "
                                   "fix; original row had %d MemoryError crashes"
                                   % len(row["crashes"]))
            rows[position] = fresh
        with open(evals_path, "w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
        log("reevaluated: " + json.dumps({r["tag"]: (r["mean_cash"], len(r["crashes"]))
                                          for r in rows}))
        return 0

    updates = args.updates if args.updates is not None else (2 if args.mode == "smoke"
                                                             else UPDATES)
    checkpoint_every = 1 if args.mode == "smoke" else args.checkpoint_every
    smoke = args.mode == "smoke"
    suffix = "_smoke" if smoke else ""
    state_path = os.path.join(RESULTS, "train_state%s.json" % suffix)
    evals_path = os.path.join(RESULTS, "checkpoint_evals%s.jsonl" % suffix)
    best_path = os.path.join(RESULTS, "best_checkpoint%s.json" % suffix)
    curve_path = os.path.join(RESULTS, "update_curve%s.jsonl" % suffix)
    if args.mode == "train" and os.path.isfile(state_path):
        mirror = Mirror(json.load(open(state_path, encoding="utf-8")))
        start = sum(1 for line in open(curve_path, encoding="utf-8") if line.strip())
        log("resuming at update %d from train_state.json" % start)
    else:
        mirror = Mirror(json.load(open(args.params, encoding="utf-8")))
        start = args.start_update
    episodes_spent = start * args.episodes
    pool = fresh_pool(args.workers)
    try:
        for update_index in range(start, updates):
            if episodes_spent + args.episodes > EPISODE_CAP and args.mode == "train":
                log("episode cap %d reached at update %d; stopping honestly per stop condition 5"
                    % (EPISODE_CAP, update_index))
                break
            began = time.time()
            curve = run_update(pool, mirror, update_index, args.episodes, log)
            mirror.save(state_path)
            with open(curve_path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(curve) + "\n")
            episodes_spent += args.episodes
            log("update %d/%d %s wall %.0fs" % (update_index + 1, updates,
                                                json.dumps({key: curve[key] for key in
                                                            ("mean_cash", "objective",
                                                             "value_error", "entropy",
                                                             "gradient_rows")}),
                                                time.time() - began))
            if (update_index + 1) % checkpoint_every == 0:
                tag = "ckpt_%03d" % (update_index + 1)
                ckpt_params = os.path.join(RESULTS, "checkpoints", tag + "_params.json")
                mirror.save(ckpt_params)
                pool.shutdown()                       # free resident worker RAM for examiners
                evaluation = evaluate_checkpoints(ckpt_params, tag, KING_EXAMINER,
                                                  CHECKPOINT_BAND[:8])
                pool = fresh_pool(args.workers)
                with open(evals_path, "a", encoding="utf-8") as handle:
                    handle.write(json.dumps(evaluation) + "\n")
                log("checkpoint %s mean cash %.1f p99 %.2fms crashes %d"
                    % (tag, evaluation["mean_cash"], evaluation["turn_p99_ms"],
                       len(evaluation["crashes"])))
    finally:
        pool.shutdown()
    eval_rows = [json.loads(line) for line in open(evals_path, encoding="utf-8")
                 if line.strip()] if os.path.isfile(evals_path) else []
    if eval_rows:
        best = max(eval_rows, key=lambda row: (row["mean_cash"], -int(row["tag"].split("_")[1])))
        with open(best_path, "w", encoding="utf-8") as handle:
            json.dump({"tag": best["tag"], "params": os.path.join(
                RESULTS, "checkpoints", best["tag"] + "_params.json"),
                "checkpoint_band_mean_cash": best["mean_cash"],
                "selection_rule": "highest greedy mean cash; ties keep earlier",
                "at": stamp()}, handle, indent=2)
        log("best checkpoint: " + best["tag"])
    log("train loop finished: %d episodes spent" % episodes_spent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
