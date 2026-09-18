"""Oracle ceiling probe: how much could any member of an intervention class ever win?

CARD-ORACLE-CEILING-PROBE-20260919. The probe records a frozen parent's submitted action
stream against a live examiner, applies one narrow perturbation class inside a pinned window,
re-executes each perturbed stream from step zero against the same live examiner, and reports the
best cash gain found. That gain bounds what a planner in the class could achieve, so it can be
compared against the measurement floor before a full experiment is funded.

Offline research instrument. It never runs online, never touches production, and yields no
promotion or acceptance evidence: the oracle is chosen using future information.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from copy import deepcopy
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

TERMINAL_PLAN_STEP = 648
LAST_STEP = 718
WORK_OPERATIONS = (
    "PLANT", "WATER", "HARVEST", "FERTILIZE", "DIG",
    "BUILD_COOP", "BUILD_PASTURE", "FEED", "COLLECT_FERTILIZER", "CARE",
    "PICKUP", "PLACE", "DROP",
)
MEASURABLE_GAIN_PERCENT = 2.0


def source_hash(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def require_source_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s source: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit(
            "%s identity mismatch: %s sha256=%s registered=%s" % (label, path, actual, expected))
    return actual


def now_utc():
    return datetime.now(timezone.utc).isoformat()


# ------------------------------------------------------------- perturbation class


def worker_operation(action, worker):
    """One worker's action at one step, or None when that worker does not exist yet."""
    if worker == 0:
        return list(action.get("farmer") or ["PASS"])
    hands = action.get("hands") or []
    if worker - 1 >= len(hands):
        return None
    return list(hands[worker - 1] or ["PASS"])


def maximum_worker_count(actions):
    return max((len(action.get("hands") or []) for action in actions), default=0)


def segment_bundles(series):
    """Split a worker's series into runs of movement terminated by one work action."""
    bundles = []
    current = []
    for step, operation in series:
        current.append((step, operation))
        if (operation[0] if operation else "PASS") in WORK_OPERATIONS:
            bundles.append(current)
            current = []
    return bundles


def find_eligible_swaps(actions, window_start, window_end):
    """Every same-worker adjacent bundle swap fully inside the window, deterministically ordered."""
    window_end = min(window_end, len(actions) - 1)
    eligible = []
    for worker in range(0, 1 + maximum_worker_count(actions)):
        run_start = None
        for step in range(window_start, window_end + 1):
            present = worker_operation(actions[step], worker) is not None
            if present and run_start is None:
                run_start = step
            if not present and run_start is not None:
                eligible.extend(_swaps_in_run(actions, worker, run_start, step - 1))
                run_start = None
        if run_start is not None:
            eligible.extend(_swaps_in_run(actions, worker, run_start, window_end))
    eligible.sort(key=lambda item: (item["worker"], item["start_step"], item["pair_index"]))
    return eligible


def _swaps_in_run(actions, worker, run_start, run_end):
    series = [(step, worker_operation(actions[step], worker)) for step in range(run_start, run_end + 1)]
    bundles = segment_bundles(series)
    found = []
    for pair_index in range(len(bundles) - 1):
        first, second = bundles[pair_index], bundles[pair_index + 1]
        found.append({
            "worker": worker,
            "pair_index": pair_index,
            "start_step": first[0][0],
            "end_step": second[-1][0],
            "first_operation": first[-1][1][0],
            "second_operation": second[-1][1][0],
            "first_steps": [step for step, _ in first],
            "second_steps": [step for step, _ in second],
            "first_actions": [operation for _, operation in first],
            "second_actions": [operation for _, operation in second],
        })
    return found


def build_swapped_stream(actions, swap):
    """Copy the recorded stream with exactly one adjacent bundle pair exchanged for one worker."""
    rebuilt = deepcopy(actions)
    steps = list(swap["first_steps"]) + list(swap["second_steps"])
    operations = list(swap["second_actions"]) + list(swap["first_actions"])
    worker = swap["worker"]
    for step, operation in zip(steps, operations):
        if worker == 0:
            rebuilt[step]["farmer"] = list(operation)
        else:
            rebuilt[step]["hands"][worker - 1] = list(operation)
    return rebuilt


def without_market_orders(actions):
    """Validity control: keep all farm work, drop every market order."""
    rebuilt = deepcopy(actions)
    for action in rebuilt:
        action["market"] = []
    return rebuilt


# ------------------------------------------------------------- engine execution


def farm_fingerprint(farm):
    """Cheap per-step identity of our own farm, used to measure how far a variant drifted."""
    kinds = {}
    yield_units = 0
    for row in farm["tiles"]:
        for tile in row:
            if tile is None:
                key = "empty"
            elif tile == "LOCKED":
                key = "locked"
            elif isinstance(tile, dict):
                key = tile.get("kind") or tile.get("crop") or "animal"
                yield_units += int(tile.get("yield_units", 0) or 0)
            else:
                key = "other"
            kinds[key] = kinds.get(key, 0) + 1
    return "%d|%d|%d|%s|%s" % (
        int(farm["money"]), len(farm["hands"]), yield_units,
        ",".join(sorted(farm["unlocked_quadrants"])),
        ",".join("%s=%d" % item for item in sorted(kinds.items())),
    )


class StreamPlayer:
    """Plays a fixed action stream and fingerprints our own farm from a chosen step."""

    def __init__(self, actions, capture_from=0):
        self.actions = actions
        self.capture_from = capture_from
        self.fingerprints = {}
        self.final_shops = []

    def __call__(self, observation, configuration=None):
        step = int(observation.get("step", 0) or 0)
        player = int(observation.get("player", 0) or 0)
        farms = observation.get("farms") or []
        farm = farms[player] if 0 <= player < len(farms) else None
        if farm is not None and step >= self.capture_from:
            self.fingerprints[step] = farm_fingerprint(farm)
            self.final_shops = list((observation.get("town") or {}).get("unlocked_shops") or [])
        if 0 <= step < len(self.actions):
            return deepcopy(self.actions[step])
        hands = (farm or {}).get("hands") or [] if farm is not None else []
        return {"farmer": ["PASS"], "hands": [["PASS"] for _ in hands], "market": []}


class ParentRecorder:
    """Wraps a live parent agent, capturing its submitted actions and farm states."""

    def __init__(self, inner):
        self.inner = inner
        self.actions = []
        self.fingerprints = {}
        self.failure = None

    def __call__(self, observation, configuration=None):
        try:
            action = self.inner(observation, configuration)
        except BaseException as exc:
            self.failure = repr(exc)
            action = {"farmer": ["PASS"], "hands": [], "market": []}
        normalised = json.loads(json.dumps(action))
        self.actions.append(normalised)
        step = int(observation.get("step", 0) or 0)
        player = int(observation.get("player", 0) or 0)
        farms = observation.get("farms") or []
        if 0 <= player < len(farms):
            self.fingerprints[step] = farm_fingerprint(farms[player])
        return normalised


def play_episode(our_side, examiner_path, seed, seat):
    """One episode: our_side plays the pinned seed against a live examiner at ``seat``."""
    from tools.isolated_file_agent import IsolatedFileAgent

    if examiner_path == "pass":
        opponent, opener = "pass", None
    else:
        opponent = IsolatedFileAgent(examiner_path, reload_on_reset=True)
        opener = opponent
    try:
        pair = [our_side, opponent] if seat == 0 else [opponent, our_side]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)
        final = env.steps[-1]
        observation = final[seat].observation
        return {
            "cash": float(final[seat].reward),
            "opponent_cash": float(final[1 - seat].reward),
            "statuses": [str(state.status) for state in final],
            "shops": list((observation.get("town") or {}).get("unlocked_shops") or []),
        }
    finally:
        if opener is not None:
            opener.close()


def divergence_fraction(parent_fingerprints, variant_fingerprints, from_step):
    steps = [step for step in parent_fingerprints if step >= from_step]
    if not steps:
        return 0.0
    differing = sum(1 for step in steps
                    if parent_fingerprints.get(step) != variant_fingerprints.get(step))
    return differing / len(steps)


# ------------------------------------------------------------- per-cell worker


def process_cell(job):
    parent_path, examiner_path, seed, seat, variant_cap = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    record = {"seed": seed, "seat": seat, "examiner": examiner_path, "status": "unknown"}

    recorder = None
    with IsolatedFileAgent(parent_path, reload_on_reset=True) as parent_agent:
        recorder = ParentRecorder(parent_agent)
        parent_result = play_episode(recorder, examiner_path, seed, seat)
    record["parent_cash"] = parent_result["cash"]
    record["parent_statuses"] = parent_result["statuses"]
    record["parent_shops"] = parent_result["shops"]
    if recorder.failure:
        record["status"] = "parent_crash"
        record["failure"] = recorder.failure
        return record
    if parent_result["statuses"] != ["DONE", "DONE"]:
        record["status"] = "parent_not_done"
        return record

    actions = recorder.actions
    eligible = find_eligible_swaps(actions, TERMINAL_PLAN_STEP, LAST_STEP)
    record["eligible_swap_count"] = len(eligible)

    divergences = []
    best_gain = 0.0
    best_detail = None
    world_changed_count = 0
    for swap in eligible[:variant_cap]:
        stream = build_swapped_stream(actions, swap)
        player = StreamPlayer(stream, capture_from=swap["start_step"])
        result = play_episode(player, examiner_path, seed, seat)
        if result["statuses"] != ["DONE", "DONE"]:
            continue
        gain = result["cash"] - parent_result["cash"]
        divergence = divergence_fraction(recorder.fingerprints, player.fingerprints,
                                         swap["start_step"])
        divergences.append(divergence)
        changed_world = result["shops"] != parent_result["shops"]
        world_changed_count += int(changed_world)
        if gain > best_gain:
            best_gain = gain
            best_detail = {
                "worker": swap["worker"], "start_step": swap["start_step"],
                "first_operation": swap["first_operation"],
                "second_operation": swap["second_operation"],
                "cash": result["cash"], "gain": gain,
                "gain_pct_of_parent": 100.0 * gain / parent_result["cash"] if parent_result["cash"] else 0.0,
                "divergence_fraction": divergence, "realised_shops": result["shops"],
                "world_changed": changed_world,
            }
    record["variants_tested"] = min(len(eligible), variant_cap)
    record["episodes_used"] = 1 + record["variants_tested"] + 2
    record["world_changed_variants"] = world_changed_count
    record["oracle_best_gain"] = best_gain
    record["oracle_best_gain_pct"] = (
        100.0 * best_gain / parent_result["cash"]) if parent_result["cash"] else 0.0
    record["median_divergence"] = (
        sorted(divergences)[len(divergences) // 2] if divergences else 0.0)
    record["oracle_detail"] = best_detail

    noop = play_episode(StreamPlayer(actions), examiner_path, seed, seat)
    record["noop_replay_cash"] = noop["cash"]
    record["noop_replay_matches_parent"] = abs(noop["cash"] - parent_result["cash"]) < 0.5

    ablation = play_episode(StreamPlayer(without_market_orders(actions)), examiner_path, seed, seat)
    record["market_ablation_cash"] = ablation["cash"]
    record["market_ablation_delta"] = ablation["cash"] - parent_result["cash"]
    record["status"] = "done"
    return record


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def summarise(records):
    finished = [r for r in records if r["status"] == "done"]
    triggered = [r for r in finished if r["eligible_swap_count"] > 0]
    reaching = [r for r in triggered if r["oracle_best_gain_pct"] >= MEASURABLE_GAIN_PERCENT]
    return {
        "cells": len(records),
        "cells_done": len(finished),
        "parent_crash": sum(1 for r in records if r["status"] == "parent_crash"),
        "trigger_rate": len(triggered) / len(finished) if finished else 0.0,
        "cells_reaching_measurable_gain": len(reaching),
        "share_reaching_measurable_gain": len(reaching) / len(triggered) if triggered else 0.0,
        "median_oracle_gain_pct": median([r["oracle_best_gain_pct"] for r in triggered]),
        "median_divergence": median([r["median_divergence"] for r in triggered]),
        "noop_replay_exact": sum(1 for r in finished if r["noop_replay_matches_parent"]),
        "median_market_ablation_delta": median([r["market_ablation_delta"] for r in finished]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True, help="frozen parent main.py")
    parser.add_argument("--parent-sha", required=True)
    parser.add_argument("--examiner", action="append", required=True,
                        help="absolute path to examiner main.py, repeatable")
    parser.add_argument("--seeds", required=True, help="inclusive lo-hi")
    parser.add_argument("--variant-cap", type=int, default=8)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit-cells", type=int, default=0)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    require_source_hash(arguments.parent, arguments.parent_sha, "parent")
    examiners = []
    for path in arguments.examiner:
        if path == "pass":
            examiners.append("pass")
            continue
        absolute = os.path.abspath(path)
        require_source_hash(absolute, "", "examiner")
        examiners.append(absolute)

    low, high = (int(value) for value in arguments.seeds.split("-"))
    jobs = [(arguments.parent, examiner, seed, seat, arguments.variant_cap)
            for seed in range(low, high + 1) for seat in (0, 1) for examiner in examiners]
    if arguments.limit_cells:
        jobs = jobs[: arguments.limit_cells]

    os.makedirs(arguments.out, exist_ok=True)
    started = time.perf_counter()
    if arguments.workers <= 1:
        records = [process_cell(job) for job in jobs]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as executor:
            records = list(executor.map(process_cell, jobs))
    elapsed = time.perf_counter() - started

    summary = summarise(records)
    summary.update({
        "wall_seconds": elapsed,
        "episodes": sum(1 + r.get("episodes_used", 0) for r in records),
    })
    payload = {
        "schema_version": 1,
        "kind": "oracle_ceiling_probe",
        "card": "CARD-ORACLE-CEILING-PROBE-20260919",
        "captured_at": now_utc(),
        "source": " ".join(sys.argv),
        "parent": {"path": arguments.parent, "source_sha256": source_hash(arguments.parent)},
        "examiners": [{"path": path,
                       "source_sha256": source_hash(path) if path != "pass" else None}
                      for path in examiners],
        "window": {"start_step": TERMINAL_PLAN_STEP, "end_step": LAST_STEP},
        "measurable_gain_percent": MEASURABLE_GAIN_PERCENT,
        "summary": summary,
        "records": records,
    }
    destination = os.path.join(arguments.out, "ceiling.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print(json.dumps(summary, indent=1))
    print("wrote %s elapsed %.1fs" % (destination, elapsed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
