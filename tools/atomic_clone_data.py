"""Corpus dump and stage gate for the atomic cloning cards: what a clone would learn, and what it costs.

Two jobs in one pass over recorded episodes. The corpus is the pair the clone needs - the observation
the shipped entry point was handed and the action it issued against it - with the pairing the
replay format actually uses: the action stored in row t+1 is the one decided on the observation in
row t. The probe runs the exported pure-Python forward on those same observations, because a budget
measured on synthetic states is not the budget the package would pay.

Offline tooling. The corpus stays on disk untracked, like raw replays; only the aggregates and the
latency distribution are committed.

Run:  python tools/atomic_clone_data.py --band 1760000 1760007 --max-episodes 8
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy, atomic_random_weights  # noqa: E402
from tools.tape_identity import TapeIdentity  # noqa: E402

CARD = "CARD-CLONE-PLAN-IDENTITY-20260922"
EXAMINER = os.path.join(ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py")
CORPUS_LIMIT_SLOTS = atomic_policy.MAX_WORKERS
P99_LIMIT_SECONDS = atomic_policy.LATENCY_LIMIT_SECONDS
EPISODE_LIMIT_SECONDS = atomic_policy.EPISODE_LIMIT_SECONDS


def bucket_index(values, wanted):
    try:
        return values.index(wanted)
    except ValueError:
        return 0


def encode_targets(action, weight_index):
    """Turn one issued action into per-head targets for the clone to regress against."""
    units = [action.get("farmer") or ["PASS"]] + list(action.get("hands") or [])
    unit_targets = []
    for unit in units[:CORPUS_LIMIT_SLOTS]:
        verb = unit[0] if isinstance(unit, list) and unit else "PASS"
        argument = unit[1] if isinstance(unit, list) and len(unit) > 1 else None
        quantity = unit[2] if isinstance(unit, list) and len(unit) > 2 else 1
        unit_targets.append([weight_index.get(verb, 0),
                             atomic_policy.ITEMS.index(argument) if argument in atomic_policy.ITEMS else 0,
                             bucket_index(atomic_policy.UNIT_COUNT_BUCKETS, quantity)])
    while len(unit_targets) < CORPUS_LIMIT_SLOTS:
        unit_targets.append([0, 0, 0])
    orders = list(action.get("market") or [])
    order_targets = {"verb": [], "item": [], "quantity": []}
    for order in orders[:atomic_policy.ORDER_SLOTS]:
        verb = order[0] if isinstance(order, list) and order else "NONE"
        item = order[1] if isinstance(order, list) and len(order) > 1 else None
        quantity = order[2] if isinstance(order, list) and len(order) > 2 else 1
        order_targets["verb"].append(atomic_policy.ORDER_VERBS.index(verb)
                                    if verb in atomic_policy.ORDER_VERBS else 0)
        order_targets["item"].append(atomic_policy.ITEMS.index(item)
                                     if item in atomic_policy.ITEMS else 0)
        order_targets["quantity"].append(bucket_index(atomic_policy.ORDER_QUANTITY_BUCKETS, quantity))
    padding = atomic_policy.ORDER_SLOTS - len(order_targets["verb"])
    for _ in range(max(0, padding)):
        order_targets["verb"].append(0)
        order_targets["item"].append(0)
        order_targets["quantity"].append(0)
    return unit_targets, order_targets, len(units) > CORPUS_LIMIT_SLOTS, len(orders) > \
        atomic_policy.ORDER_SLOTS


def record_episode(seed, weights, identity):
    import importlib.util

    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    spec = importlib.util.spec_from_file_location("entry_%d" % seed, os.path.join(ROOT, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(ROOT)

    def ours(observation, configuration=None):
        return policy.act(observation)

    rows, shipped, full, problems = [], [], [], []
    with contextlib.redirect_stdout(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)},
                   debug=False)
    with IsolatedFileAgent(EXAMINER, reload_on_reset=True) as examiner:
        env.run([ours, examiner])
    steps = env.steps
    for index in range(1, len(steps) - 1):
        observation = steps[index][0].observation
        action = steps[index + 1][0].action or {}
        if not isinstance(observation, dict) or not isinstance(action, dict):
            problems.append("missing observation or action at step %d" % index)
            continue
        try:
            started = time.perf_counter()
            atomic_policy.act(observation, weights)
            shipped.append(time.perf_counter() - started)
            started = time.perf_counter()
            atomic_policy.forward_turn(observation, weights)
            full.append(time.perf_counter() - started)
            mine, _, features = atomic_policy.turn_state(observation)
        except Exception as error:
            problems.append("step %d: %s: %s" % (index, type(error).__name__, error))
            continue
        unit_targets, order_targets, unit_overflow, order_overflow = encode_targets(
            action, {name: position for position, name in enumerate(atomic_policy.UNIT_VERBS)})
        live_slots = max(1, min(mine["worker_count"], atomic_policy.MAX_WORKERS))
        shops = ((observation.get("town") or {}).get("unlocked_shops")) or []
        plan = identity.plan_index(shops, index)
        tape_verbs = [(unit[0] if isinstance(unit, list) and unit else "PASS")
                      for unit in identity.units(plan, index)][:atomic_policy.MAX_WORKERS]
        rows.append({"seed": int(seed), "step": index, "workers": mine["worker_count"],
                     "plan": plan,
                     "plan_slot": atomic_policy.tape_plan_slot(observation),
                     "tape_verbs": tape_verbs,
                     "units_issued": 1 + len(action.get("hands") or []),
                     "orders_issued": len(action.get("market") or []),
                     "unit_targets": unit_targets, "order_targets": order_targets,
                     "unit_overflow": unit_overflow, "order_overflow": order_overflow,
                     "features": [round(value, 5) for value in features],
                     "slot_vectors": [[round(value, 5) for value in
                                       atomic_policy.slot_features(mine, slot)]
                                      for slot in range(live_slots)],
                     "feature_width": len(features), "terminal": index == len(steps) - 2})
    return rows, shipped, full, problems, float(steps[-1][0].observation["farms"][0]["money"])


def histogram(rows, field):
    counts = {}
    for row in rows:
        counts[str(row[field])] = counts.get(str(row[field]), 0) + 1
    return dict(sorted(counts.items(), key=lambda pair: int(pair[0])))


def quantile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    position = min(len(ordered) - 1, int(fraction * len(ordered)))
    return ordered[position]


def tape_agreement(rows):
    """How often the verb the entry point issued differs from the tape row it was playing.

    The repairs are supposed to be local, so this is the direct read of how much of the script
    survives into the emitted action. Stage P3 of the card reports it; it gates nothing.
    """
    positions = matched = 0
    for row in rows:
        for slot in range(min(len(row["slot_vectors"]), len(row["tape_verbs"]))):
            tape_verb = row["tape_verbs"][slot]
            if tape_verb not in atomic_policy.UNIT_VERBS:
                continue
            positions += 1
            matched += int(row["unit_targets"][slot][0] == atomic_policy.UNIT_VERBS.index(tape_verb))
    return {"slot_positions": positions, "matching_tape_verb": matched,
            "agreement": round(matched / positions, 4) if positions else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--band", type=int, nargs=2, required=True)
    parser.add_argument("--out", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "clone_plan_identity_20260922"))
    parser.add_argument("--max-episodes", type=int, default=8)
    parser.add_argument("--offset", type=int, default=0,
                        help="skip this many seeds of the band, for resuming a chunked run")
    parser.add_argument("--max-seconds", type=float, default=540.0,
                        help="stop cleanly before the wall clock ends the command, and say what is left")
    parser.add_argument("--label", default="p0_corpus_and_identity",
                        help="artifact name to write, so a corpus run cannot overwrite the gate record")
    args = parser.parse_args()

    print("repository root:", ROOT)
    if not os.path.isfile(EXAMINER):
        raise SystemExit("examiner fixture missing: %s" % EXAMINER)
    weights = atomic_random_weights.random_weights(20260922)
    identity = TapeIdentity()
    shapes = atomic_policy.shape_report()
    band = list(range(args.band[0], args.band[1] + 1))
    seeds = band[args.offset:args.offset + args.max_episodes]
    corpus_dir = os.path.join(args.out, "corpus")
    os.makedirs(corpus_dir, exist_ok=True)

    all_rows, shipped, full, failures, cashes, rows_per_episode = [], [], [], [], [], []
    started = time.time()
    stopped_early = False
    for position, seed in enumerate(seeds):
        if position and time.time() - started > args.max_seconds:
            stopped_early = True
            print("stopping at the time limit before seed %d" % seed, flush=True)
            break
        try:
            rows, episode_shipped, episode_full, problems, final_cash = record_episode(
                seed, weights, identity)
        except Exception as error:
            failures.append({"seed": seed, "error": "%s: %s" % (type(error).__name__, error)})
            print("FAILED", seed, failures[-1]["error"], flush=True)
            continue
        shipped += episode_shipped
        full += episode_full
        failures.extend({"seed": seed, "problem": problem} for problem in problems)
        all_rows += rows
        rows_per_episode.append(len(rows))
        cashes.append(final_cash)
        with open(os.path.join(corpus_dir, "seed_%d.jsonl" % seed), "w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")
        print("seed %d rows %d problems %d final %.0f shipped %.2f ms ungated %.2f ms (%.0fs)" % (
            seed, len(rows), len(problems), final_cash,
            1000.0 * (statistics.fmean(episode_shipped) if episode_shipped else float("nan")),
            1000.0 * (statistics.fmean(episode_full) if episode_full else float("nan")),
            time.time() - started), flush=True)
        if problems:
            print("  first problem:", problems[0], flush=True)

    p99 = quantile(shipped, 0.99)
    ungated_p99 = quantile(full, 0.99)
    episode_estimate = sum(shipped) / max(1, len(cashes))
    s0 = {
        "schema_version": 1, "kind": "atomic_clone_corpus_and_stage_s0", "card": CARD,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/atomic_clone_data.py --band %d %d --max-episodes %d "
                  "--offset %d --max-seconds %.0f --label %s" % (
                      args.band[0], args.band[1], args.max_episodes, args.offset,
                      args.max_seconds, args.label),
        "seeds": seeds, "shapes": shapes,
        "coverage": {"decision_rows": len(all_rows), "rows_with_problems": len(failures),
                     "episodes_recorded": len(cashes),
                     "rows_per_episode": rows_per_episode,
                     "feature_widths": sorted({row["feature_width"] for row in all_rows}),
                     "worker_slots_seen": sorted({row["workers"] for row in all_rows}),
                     "units_issued_per_turn": histogram(all_rows, "units_issued"),
                     "orders_issued_per_turn": histogram(all_rows, "orders_issued"),
                     "unit_overflow_rows": sum(1 for row in all_rows if row["unit_overflow"]),
                     "order_overflow_rows": sum(1 for row in all_rows if row["order_overflow"]),
                     "plans_seen": sorted({row["plan"] for row in all_rows}),
                     "pre_route_rows": sum(1 for row in all_rows
                                           if row["plan_slot"] == atomic_policy.PLAN_SLOTS - 1),
                     "tape_vs_emitted": tape_agreement(all_rows),
                     "terminal_rows": sum(1 for row in all_rows if row["terminal"])},
        "teacher_final_cash": {"seeds": len(cashes), "min": min(cashes) if cashes else None,
                               "median": quantile(cashes, 0.5), "mean": statistics.fmean(cashes)
                               if cashes else None, "max": max(cashes) if cashes else None},
        "latency_seconds": {
            "shipped_path": {"samples": len(shipped),
                             "mean": statistics.fmean(shipped) if shipped else None,
                             "p50": quantile(shipped, 0.50), "p95": quantile(shipped, 0.95),
                             "p99": p99, "max": max(shipped) if shipped else None},
            "ungated_path": {"samples": len(full),
                             "mean": statistics.fmean(full) if full else None,
                             "p50": quantile(full, 0.50), "p99": quantile(full, 0.99),
                             "max": max(full) if full else None}},
        "episode_inference_seconds_estimate": episode_estimate,
        "limits": {"p99": P99_LIMIT_SECONDS, "episode": EPISODE_LIMIT_SECONDS},
        "failures": failures[:40],
    }
    s0["verdict"] = ("PARTIAL" if stopped_early else
                     "PASS" if shipped and len(all_rows) > 0 and not failures
                     and p99 <= P99_LIMIT_SECONDS
                     and episode_estimate <= EPISODE_LIMIT_SECONDS
                     and shapes["fits_parameter_cap"] else "FAIL")
    with open(os.path.join(args.out, "%s.json" % args.label), "w", encoding="utf-8") as handle:
        json.dump(s0, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": s0["verdict"], "rows": len(all_rows),
                      "p99_ms": None if p99 is None else round(1000.0 * p99, 4),
                      "ungated_p99_ms": None if ungated_p99 is None else round(
                          1000.0 * ungated_p99, 4),
                      "episode_seconds": round(episode_estimate, 3),
                      "parameters": shapes["parameters"], "problems": len(failures),
                      "order_overflow_rows": s0["coverage"]["order_overflow_rows"],
                      "unit_overflow_rows": s0["coverage"]["unit_overflow_rows"]},
                     indent=1))
    if stopped_early:
        print("resume with: --band %d %d --offset %d --max-episodes %d" % (
            args.band[0], args.band[1], args.offset + len(cashes),
            args.max_episodes - len(cashes)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
