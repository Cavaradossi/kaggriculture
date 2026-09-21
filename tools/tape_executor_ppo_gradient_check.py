#!/usr/bin/env python3
"""Finite-difference check of the PPO mirror's assembled gradients (no engine minutes).

Runs ppo_update once with plain gradient descent (adam neutralised) on a batch of REAL
deployment-shaped rows (states and candidate key lists harvested from the card-24 label
ledger into gradient_check_rows.jsonl) and compares, per touched parameter, the observed
descent step against the central difference of an independently written loss.

The clip-held case disables the entropy bonus and asserts that the purely policy-side
outputs (candidate embeddings and key biases) do not move, while every parameter that the
value path also touches must still match its finite difference.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import tape_executor_ppo as ppo

RESULTS_DIR = os.path.join(ROOT, "src", "agent", "experiments", "results",
                           "ppo_from_bc_executor_20260921")
POLICY_ONLY = ("embed", "key_bias")


def fixture_rows(count=4):
    rows = []
    with open(os.path.join(RESULTS_DIR, "gradient_check_rows.jsonl"), encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows[:count]


def synthetic_batch(reference, rng, clip_hold=False):
    batch = []
    for row in fixture_rows():
        state = np.asarray(row["state"])
        keys = row["keys"]
        chosen = row["chosen"] if row["chosen"] < len(keys) else 0
        _hidden, _z, scores, value = reference.forward(state, keys)
        shifted = scores - scores.max()
        probabilities = np.exp(shifted) / np.exp(shifted).sum()
        old_logprob = math.log(max(probabilities[chosen], 1e-12))
        if clip_hold:
            old_logprob -= 0.9                        # ratio ~2.5, outside the clip band
            advantage = abs(float(rng.normal())) + 0.5    # the clip only binds for A > 0
        else:
            advantage = float(rng.normal())           # update batches are advantage-normalised
        batch.append({"state": state.tolist(), "keys": keys, "chosen": chosen,
                      "logprob": old_logprob, "advantage": advantage,
                      "ret": value + float(rng.normal()) * 100.0})
    return batch


def independent_loss(mirror, batch):
    total = 0.0
    for row in batch:
        state = np.asarray(row["state"])
        _hidden, _z, scores, value = mirror.forward(state, row["keys"])
        shifted = scores - scores.max()
        probabilities = np.exp(shifted) / np.exp(shifted).sum()
        log_all = np.log(probabilities + 1e-12)
        entropy = -float(probabilities @ log_all)
        ratio = math.exp(math.log(max(probabilities[row["chosen"]], 1e-12)) - row["logprob"])
        bounded = min(max(ratio, 1 - ppo.CLIP), 1 + ppo.CLIP)
        objective = min(ratio * row["advantage"], bounded * row["advantage"])
        total += (-objective - ppo.ENTROPY_BONUS * entropy
                  + 0.5 * ppo.VALUE_COEFFICIENT * (value - row["ret"]) ** 2)
    return total / max(1, len(batch))


class PlainDescentMirror(ppo.Mirror):
    """Same assembly, adam replaced by a unit step so the observed delta IS the gradient."""

    def _adam_tensor(self, name, gradient, target=None):
        if target is None:
            target = getattr(self, name)
        return target - gradient

    def _adam_scalar(self, name, gradient, target=None):
        if target is None:
            target = getattr(self, name)
        return target - gradient


def read_entry(mirror, name, index, sub):
    if name == "embed":
        return mirror.embed[index][sub]
    if name == "key_bias":
        return mirror.key_bias[index]
    if name == "bv":
        return mirror.bv
    array = getattr(mirror, name)
    return array[index][sub] if sub is not None else array[index]


def add_entry(mirror, name, index, sub, amount):
    if name == "embed":
        mirror.embed[index][sub] += amount
    elif name == "key_bias":
        mirror.key_bias[index] += amount
    elif name == "bv":
        mirror.bv += amount
    elif sub is not None:
        getattr(mirror, name)[index][sub] += amount
    else:
        getattr(mirror, name)[index] += amount


def run_case(clip_hold):
    # with the entropy bonus disabled a fully clip-held row must leave the policy-only
    # outputs unmoved; everything the value path touches must still match its difference
    saved_entropy = ppo.ENTROPY_BONUS
    if clip_hold:
        ppo.ENTROPY_BONUS = 0.0
    try:
        parameters = json.load(open(os.path.join(RESULTS_DIR, "bc_warm_start_parameters.json"),
                                    encoding="utf-8"))
        reference = ppo.Mirror(parameters)
        rng = np.random.default_rng(20260921)
        batch = synthetic_batch(reference, rng, clip_hold=clip_hold)
        descended = PlainDescentMirror(parameters)
        numeric = PlainDescentMirror(parameters)
        batch_keys = batch[0]["keys"]
        probes = [("w2", 3, 5), ("b2", 7, None), ("embed", batch_keys[1], 2),
                  ("key_bias", batch_keys[0], None), ("w1", 12, 9), ("b1", 4, None),
                  ("v", 11, None), ("bv", None, None)]
        descended.ppo_update(batch)
        rows = []
        step = 1e-4
        for name, index, sub in probes:
            before = read_entry(numeric, name, index, sub)
            add_entry(numeric, name, index, sub, step)
            loss_up = independent_loss(numeric, batch)
            add_entry(numeric, name, index, sub, -2 * step)
            loss_down = independent_loss(numeric, batch)
            add_entry(numeric, name, index, sub, step)
            numeric_gradient = (loss_up - loss_down) / (2 * step)
            applied_gradient = before - read_entry(descended, name, index, sub)
            if clip_hold and name in POLICY_ONLY:
                ok = abs(applied_gradient) < 1e-9 and abs(numeric_gradient) < 1e-6
            else:
                scale = max(1e-8, abs(numeric_gradient), abs(applied_gradient))
                ok = abs(applied_gradient - numeric_gradient) / scale < 1e-3
            rows.append({"parameter": name, "index": str(index), "sub": sub,
                         "numeric_gradient": float(numeric_gradient),
                         "applied_gradient": float(applied_gradient),
                         "verdict": "OK" if ok else "MISMATCH"})
        return rows
    finally:
        ppo.ENTROPY_BONUS = saved_entropy


def main():
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("run with PYTHONHASHSEED=0")
    cases = {"unclipped": run_case(False), "clip_hold": run_case(True)}
    bad = sum(1 for rows in cases.values() for row in rows if row["verdict"] != "OK")
    for rows in cases.values():
        for row in rows:
            if row["verdict"] != "OK":
                print("MISMATCH", row)
    json.dump({"at": ppo.stamp(), "cases": cases,
               "verdict": "GRADIENTS_MATCH" if bad == 0 else "GRADIENTS_MISMATCH"},
              open(os.path.join(RESULTS_DIR, "gradient_check.json"), "w", encoding="utf-8"),
              indent=1)
    print("verdict:", "GRADIENTS_MATCH" if bad == 0 else "GRADIENTS_MISMATCH (%d)" % bad)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
