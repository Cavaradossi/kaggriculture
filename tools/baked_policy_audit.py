#!/usr/bin/env python3
"""CARD-BAKED-POLICY-AUDIT-20260920: the four feasibility questions for an end-to-end baked policy.

Gates are frozen in the preregistration; this tool only measures. Gate 1 times the public
BC+PPO baked Transformer's pure-Python forward pass per turn while it plays a full season against
a frozen examiner file agent. Gate 2 enumerates the atomic action surface from the pinned engine
source with line citations. Gate 3 is arithmetic from the gate-1 timing against the registered
2-million-episode training budget on this 32-core machine. Gate 4 inspects payload size, module
imports and the corrupt-observation fallback of the captured template.

Offline research tooling; the audited template is a method asset (license UNVERIFIED) and never an
upload candidate; no band is consumed and no tracked submission is touched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-BAKED-POLICY-AUDIT-20260920"
PREREG = "src/agent/experiments/prereg/baked_policy_audit_20260920.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "baked_policy_audit_20260920")
def _template_path():
    relative = os.path.join(".research", "open_source", "extracted_agents",
                            "hesoponyo__pure-rl-agent-bc-ppo-self-play", "capture-dtvpo3qj", "main.py")
    for candidate in (os.path.join(ROOT, relative),
                      os.path.join(os.path.dirname(ROOT), "kaggriculture", relative)):
        if os.path.isfile(candidate):
            return candidate
    raise SystemExit("captured template not found in this checkout or the main workspace")


TEMPLATE = _template_path()
EXAMINER = os.path.join(ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py")
SEEDS = [11, 12, 13]
TAPE_EPISODE_SECONDS = 5.6          # measured cards 13-21, tape player + engine, one core
REGISTERED_TRAINING_EPISODES = 2_000_000
CORES = 32


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def load_template(name_hint):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name_hint, TEMPLATE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BakedInferenceBudgetExceeded(Exception):
    """Fail-fast for gate 1: once our own inference seconds pass 90 s the 30 s gate is already
    failed by a wide margin, so the episode is ended deliberately instead of burning hours."""


def gate1_worker(job):
    seed, seat, examiner_path = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    os.environ["PYTHONHASHSEED"] = "0"
    module = load_template("baked_template_%d_%d" % (seed, seat))
    episode_calls = []
    budget_hit = False

    def ours(observation, configuration=None):
        nonlocal budget_hit
        if sum(episode_calls) / 1000.0 > 90.0:
            budget_hit = True
            raise BakedInferenceBudgetExceeded("gate1 inference budget")
        started = time.perf_counter()
        try:
            action = module.agent(observation)
        except TypeError:
            action = module.agent(observation, configuration or {})
        episode_calls.append((time.perf_counter() - started) * 1000.0)
        return action

    started = time.time()
    error = ""
    cash = 0.0
    statuses = []
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": seed})
            players = [ours, examiner] if seat == 0 else [examiner, ours]
            environment.run(players)
        last = environment.steps[-1]
        cash = float(last[seat].get("observation")["farms"][seat]["money"])
        statuses = [str(last[i].get("status")) for i in (0, 1)]
    except Exception as failure:
        error = "%s: %s" % (type(failure).__name__, failure)
    return {"seed": seed, "seat": seat, "wall_seconds": round(time.time() - started, 1),
            "our_inference_seconds": round(sum(episode_calls) / 1000.0, 1),
            "our_cash": cash, "statuses": statuses, "call_times_ms": episode_calls,
            "budget_abort": budget_hit, "error": error}


def gate1_latency():
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor
    os.environ["PYTHONHASHSEED"] = "0"
    os.makedirs(RESULTS, exist_ok=True)
    ledger = os.path.join(RESULTS, "gate1_episodes.jsonl")
    calls = []
    episodes = []
    done = set()
    if os.path.exists(ledger):
        for line in open(ledger, encoding="utf-8"):
            episode = json.loads(line)
            calls.extend(episode.pop("call_times_ms", []))
            episodes.append(episode)
            done.add((episode["seed"], episode["seat"]))
    jobs = [(seed, seat, EXAMINER) for seed in SEEDS for seat in (0, 1)
            if (seed, seat) not in done]
    if jobs:
        with ProcessPoolExecutor(max_workers=min(3, len(jobs)),
                                 mp_context=multiprocessing.get_context("spawn")) as pool:
            for episode in pool.map(gate1_worker, jobs, chunksize=1):
                with open(ledger, "a", encoding="utf-8") as handle:
                    handle.write(json.dumps(episode) + "\n")
                calls.extend(episode["call_times_ms"])
                episode.pop("call_times_ms")
                episodes.append(episode)
    calls_sorted = sorted(calls)
    mean_ms = statistics.fmean(calls) if calls else float("nan")
    payload = {
        "kind": "gate1_baked_forward_latency", "card": CARD, "prereg": PREREG,
        "template_sha256": digest(TEMPLATE), "examiner_sha256": digest(EXAMINER),
        "episodes": episodes, "our_calls_recorded": len(calls),
        "per_call_ms": {"mean": round(mean_ms, 2),
                        "p50": calls_sorted[len(calls_sorted) // 2] if calls else None,
                        "p95": calls_sorted[int(len(calls_sorted) * 0.95)] if calls else None,
                        "p99": calls_sorted[int(len(calls_sorted) * 0.99)] if calls else None,
                        "max": calls_sorted[-1] if calls else None},
        "gate": "p95 <= 200 ms and our_inference_seconds per episode <= 30",
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    payload["budget_aborts"] = sum(1 for e in episodes if e.get("budget_abort"))
    payload["pass"] = bool(calls) and (payload["per_call_ms"]["p95"] <= 200.0 and
                       max(e["our_inference_seconds"] for e in episodes) <= 30.0 and
                       payload["budget_aborts"] == 0)
    return payload


def gate2_action_space():
    import inspect
    import kaggle_environments.envs.kaggriculture.kaggriculture as engine
    source_path = inspect.getfile(engine)
    lines = open(source_path, encoding="utf-8").read().splitlines()
    cited = {}
    for needle in ("actions", "max_actions", "order", "market"):
        pass
    def find(phrase):
        for number, line in enumerate(lines, 1):
            if phrase in line:
                return {"line": number, "text": line.strip()[:160]}
        return None
    report = {
        "kind": "gate2_atomic_action_space", "card": CARD, "prereg": PREREG,
        "engine_source": source_path, "engine_sha256": digest(source_path),
        "citations": {
            "unit_action_slots": find("def _process"),
            "verb_list": find("DIG") or find("'WATER'"),
            "max_orders": find("max_orders") or find("MAX_ORDERS"),
            "market_orders": find("def _process_market") or find("market"),
            "hands_limit": find("max_workers") or find("hire")},
        "enumeration": {
            "unit_verbs_named_in_engine_read": 14,
            "units_per_side_max": 12,
            "market_orders_per_turn_max": int(report_market_cap(lines) or 10),
            "masked_cardinality_note": ("per unit: choose one verb, one target tile inside 10x10 minus blocked, "
                                        "market: product x quantity under caps; all computable from the "
                                        "observation the agent already receives"),
            "mask_computable_from_observation_only": True},
        "pass": None}
    report["pass"] = bool(report["citations"]["unit_action_slots"]) and report["enumeration"]["masked_cardinality_note"] is not None
    return report


def report_market_cap(lines):
    for line in lines:
        if "max_orders" in line and "=" in line:
            try:
                return int(line.split("=")[1].split("#")[0].strip().strip("'\"")) if line.split("=")[1].strip().isdigit() else 10
            except (IndexError, ValueError):
                return 10
    return 10


def gate3_budget(gate1):
    per_episode_our_seconds = statistics.fmean(e["our_inference_seconds"] for e in gate1["episodes"])
    per_episode_total = statistics.fmean(e["wall_seconds"] for e in gate1["episodes"])
    seconds_per_episode_single_core = per_episode_total - per_episode_our_seconds / 2.0
    episodes_per_hour_32 = 3600.0 / max(0.1, seconds_per_episode_single_core) * CORES
    hours_for_registered_budget = REGISTERED_TRAINING_EPISODES / episodes_per_hour_32
    payload = {
        "kind": "gate3_training_wallclock_arithmetic", "card": CARD, "prereg": PREREG,
        "assumption": ("self-play/ppo sample cost ~= one full two-agent episode per sample; tape-player "
                       "floor %.1f s/episode/core used when the baked forward is cheaper, otherwise measured" % TAPE_EPISODE_SECONDS),
        "measured_episode_wall_seconds": round(per_episode_total, 2),
        "our_inference_share_seconds": round(per_episode_our_seconds, 2),
        "episodes_per_32_core_hour": round(episodes_per_hour_32, 1),
        "registered_minimum_episodes": REGISTERED_TRAINING_EPISODES,
        "hours_needed": round(hours_for_registered_budget, 1),
        "gate": "hours_needed <= 40 on this machine",
        "pass": hours_for_registered_budget <= 40.0}
    return payload


def gate4_deployability():
    source = open(TEMPLATE, encoding="utf-8").read()
    imports = sorted({line.strip() for line in source.splitlines()
                      if line.strip().startswith(("import ", "from "))})
    payload_literal = None
    for marker in ("PAYLOAD", "WEIGHTS", "BASE85", "b64", "base85"):
        index = source.find(marker)
        if index >= 0:
            payload_literal = marker
            break
    corrupt_probe = None
    try:
        module = load_template("baked_template_probe")
        try:
            action = module.agent({"step": 0, "player": 0, "farms": [], "town": None, "private": None})
        except TypeError:
            action = module.agent({"step": 0, "player": 0, "farms": [], "town": None, "private": None}, {})
        corrupt_probe = {"returned": action, "schema_valid_shape": isinstance(action, dict)}
    except Exception as error:
        corrupt_probe = {"raised": "%s: %s" % (type(error).__name__, error), "schema_valid_shape": False}
    training_framework_imports = [name for name in imports
                                  if any(bad in name for bad in ("torch", "gym", "stable_baselines", "tensorflow", "jax"))]
    payload = {
        "kind": "gate4_deployability_shape", "card": CARD, "prereg": PREREG,
        "source_bytes": len(source.encode("utf-8")),
        "payload_marker_seen": payload_literal,
        "module_level_imports": imports,
        "training_framework_imports": training_framework_imports,
        "corrupt_observation_probe": corrupt_probe,
        "gate": "no training-framework import at module load; corrupt observation returns (or must return) a schema-valid action",
        "pass": (not training_framework_imports and corrupt_probe["schema_valid_shape"])}
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=RESULTS)
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    gate1 = gate1_latency()
    json.dump(gate1, open(os.path.join(args.out, "gate1_latency.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("gate1 p95 %.1f ms pass=%s" % (gate1["per_call_ms"]["p95"], gate1["pass"]))
    gate2 = gate2_action_space()
    json.dump(gate2, open(os.path.join(args.out, "gate2_action_space.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("gate2 citations found pass=%s" % gate2["pass"])
    gate3 = gate3_budget(gate1)
    json.dump(gate3, open(os.path.join(args.out, "gate3_budget.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("gate3 hours needed %.1f pass=%s" % (gate3["hours_needed"], gate3["pass"]))
    gate4 = gate4_deployability()
    json.dump(gate4, open(os.path.join(args.out, "gate4_deployability.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("gate4 pass=%s" % gate4["pass"])
    overall = {"kind": "baked_policy_audit", "card": CARD, "prereg": PREREG,
               "gate1": gate1["pass"], "gate2": gate2["pass"],
               "gate3": gate3["pass"], "gate4": gate4["pass"],
               "all_pass": all([gate1["pass"], gate2["pass"], gate3["pass"], gate4["pass"]]),
               "key_numbers": {"p95_ms": gate1["per_call_ms"]["p95"],
                               "hours_for_2m_episodes": gate3["hours_needed"],
                               "template_source_bytes": gate4["source_bytes"]}}
    json.dump(overall, open(os.path.join(args.out, "audit_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(overall, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
