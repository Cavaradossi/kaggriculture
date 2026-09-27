"""What the deployed pure-Python forward costs as the student widens, measured on real turns.

The atomic student was capped at 4,096 parameters by a registered 1 ms-per-turn gate, and that gate is
a budget this lane wrote down, not an engine fact. Two earlier measurements bound the real envelope:
CARD-ONLINE-DECISION-BUDGET-BASELINE-20260921 found the shipped tape entry spends 0.031 ms at the
median and 0.14-0.26 s over a whole episode - a quarter of one percent of the 60 s reserve - so the
reserve binds and not the 1 s turn limit, and it derived a 20.7 ms mean allowance per turn; card 22
found a student network at 602.7 ms mean per turn, which is seven times the whole reserve.

This tool puts the two together. It runs the code that would actually ship - `forward_features` in
tools/atomic_policy.py, the function the baked file vendors - over every recorded turn of the scoring
band at several widths, and reports per-turn and per-episode cost against the 1 ms gate, the 20.7 ms
allowance and the 60 s reserve. It settles whether a wider student is a budget decision or a physical
limit, and it settles that on the CPU, because a bigger training machine buys nothing here: the
deployed forward has no GPU in it and no torch in it.

Turns are also reported per worker count, because a turn's cost is the number of slots decoded, and
the early game has one worker while the late game has thirteen. One arm is a known answer: the shipped
shape replayed with the exported trained weights, which is the same object the baked engine run timed,
so its forward-only mean has to land under that run's whole-turn mean of 0.2273 ms. If it does not, the
harness is wrong and the curve is worthless, so the tool says so and exits non-zero.

Offline tooling: nothing in here is shipped, and no training framework is imported.

Run:  python tools/deploy_latency_curve.py
      python tools/deploy_latency_curve.py --stride 4 --out /tmp/curve.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy  # noqa: E402

CARD = "CARD-CLONE-PLAN-IDENTITY-20260922"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "clone_plan_identity_20260922")
CORPUS = os.path.join(RESULTS, "corpus")
BAKED = os.path.join(RESULTS, "baked_verification.json")

# Engine facts, as pinned by kaggle_environments 1.32.7 and read out of the budget baseline card.
ENGINE_TURN_LIMIT_SECONDS = 1.0
ENGINE_EPISODE_RESERVE_SECONDS = 60.0
TURNS_PER_EPISODE = 719
# Budgets this lane wrote down, listed separately from the facts above so a reader can tell them apart.
REGISTERED_TURN_GATE_SECONDS = atomic_policy.LATENCY_LIMIT_SECONDS
REGISTERED_EPISODE_LIMIT_SECONDS = atomic_policy.EPISODE_LIMIT_SECONDS
# (0.25 x 60 s - 0.26 s already spent) / 719 turns, from the online decision budget baseline.
MEAN_ALLOWANCE_SECONDS = 0.0207
# Widths are (base feature cells, trunk units). 165 is the shipped 79 plus an 86-cell one-hot of the
# step in eight-step cells, which is the addressing the clone probe needed to reach 0.74 agreement.
# The trunk values step through the widths the probe trained plus two wider points to find the knee.
ARMS = [
    ("shipped_shape_random_weights", 79, 10),
    ("shipped_shape_trained_weights", 79, None),
    ("trunk16", 79, 16),
    ("trunk32", 79, 32),
    ("trunk64", 79, 64),
    ("step_addressed_trunk64", 165, 64),
    ("step_addressed_trunk128", 165, 128),
    ("step_addressed_trunk256", 165, 256),
]


def recorded_turns(stride):
    """(base features, slot features) pairs straight out of the recorded corpus, in recorded order.

    The scoring band is used so this diagnostic touches no fitting data. `stride` thins the band for a
    quick pass; the default of 1 times every recorded turn, which is what an episode mean needs, since
    worker count walks from one to thirteen over a season and a slice would freeze it.
    """
    turns = []
    for path in sorted(glob.glob(os.path.join(CORPUS, "seed_*.jsonl"))):
        seed = int(os.path.basename(path)[len("seed_"):-len(".jsonl")])
        if not 1760096 <= seed <= 1760111:
            continue
        with open(path, encoding="utf-8") as handle:
            for index, line in enumerate(handle):
                if line.strip() and index % stride == 0:
                    row = json.loads(line)
                    turns.append((row["features"], row["slot_vectors"]))
    widths = {len(base) for base, _ in turns}
    if widths != {atomic_policy.GLOBAL_WIDTH}:
        raise SystemExit("corpus feature widths %s are not the shipped %d"
                         % (sorted(widths), atomic_policy.GLOBAL_WIDTH))
    if len(turns) < 400:
        raise SystemExit("only %d turns; an episode mean from that is noise" % len(turns))
    return turns


def trained_weights():
    """The exported 4,094-parameter student, which is the object the engine run timed."""
    path = os.path.join(RESULTS, "clone_weights.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)["weights"]


def weights_for(base_width, trunk, seed=20260922):
    """Random weights of one shape, built by the module's own initialiser so shapes cannot drift.

    The values do not matter to the trunk arithmetic, but they do decide which heads the gated
    decoder skips, and a uniform-random policy keeps more of them alive than a trained one does.
    That makes the random arms the expensive end, which is the right end for a budget question.
    """
    if trunk is None:
        trained = trained_weights()
        if trained is None:
            raise SystemExit("arm wants the trained weights but clone_weights.json is missing")
        return trained
    saved_global, saved_trunk = atomic_policy.GLOBAL_WIDTH, atomic_policy.TRUNK
    try:
        atomic_policy.GLOBAL_WIDTH, atomic_policy.TRUNK = base_width, trunk
        return atomic_policy.random_weights(seed)
    finally:
        atomic_policy.GLOBAL_WIDTH, atomic_policy.TRUNK = saved_global, saved_trunk


def measure(turns, weights, base_width):
    """One turn at a time through the shipped forward, over real recorded features."""
    pad = base_width - len(turns[0][0])
    if pad < 0:
        raise SystemExit("arm width %d is narrower than the recorded %d cells"
                         % (base_width, len(turns[0][0])))
    saved_trunk = atomic_policy.TRUNK
    atomic_policy.TRUNK = len(weights["trunk_b"])
    forward = atomic_policy.forward_features
    timed = []
    try:
        for base, slots in turns:
            started = time.perf_counter()
            forward(base + [0.0] * pad, slots, weights, gate=True)
            timed.append((time.perf_counter() - started, len(slots)))
    finally:
        atomic_policy.TRUNK = saved_trunk
    seconds = [value for value, _ in timed]
    ordered = sorted(seconds)

    def share(fraction):
        return 1000.0 * ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]

    def mean_of(slot_count):
        chosen = [value for value, slots in timed if slots == slot_count]
        return round(1000.0 * statistics.fmean(chosen), 4) if chosen else None

    return {
        "parameters": sum(len(values) for values in weights.values()),
        "weights_json_bytes": len(json.dumps(weights)),
        "turns_timed": len(seconds),
        "mean_ms": round(1000.0 * statistics.fmean(seconds), 4),
        "p50_ms": round(share(0.50), 4),
        "p95_ms": round(share(0.95), 4),
        "p99_ms": round(share(0.99), 4),
        "max_ms": round(1000.0 * max(seconds), 4),
        "mean_ms_at_one_worker": mean_of(1),
        "mean_ms_at_thirteen_workers": mean_of(atomic_policy.MAX_WORKERS),
        "mean_ms_per_worker_slot": round(
            1000.0 * statistics.fmean(seconds) / statistics.fmean(
                len(slots) for _, slots in turns), 4),
        "episode_seconds": round(TURNS_PER_EPISODE * statistics.fmean(seconds), 2),
    }


def baked_reference():
    """The whole-turn cost already measured on a live engine, which is the known answer to match."""
    if not os.path.isfile(BAKED):
        return None
    with open(BAKED, encoding="utf-8") as handle:
        report = json.load(handle)
    latency = report.get("turn_latency_seconds") or {}
    return {"mean_ms": round(1000.0 * (latency.get("mean") or 0.0), 4),
            "p50_ms": round(1000.0 * (latency.get("p50") or 0.0), 4),
            "p99_ms": round(1000.0 * (latency.get("p99") or 0.0), 4),
            "episode_seconds": round(report.get("episode_inference_seconds") or 0.0, 3),
            "weights_sha256": (report.get("weights") or {}).get("sha256")}


def ram_gib():
    """Physical memory, so a bigger machine can be compared with this one on the same field."""
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, 1)
    except (ValueError, KeyError, AttributeError):
        pass
    try:
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint32), ("memory_load", ctypes.c_uint32),
                        ("total_physical", ctypes.c_uint64), ("available_physical", ctypes.c_uint64),
                        ("total_page_file", ctypes.c_uint64), ("available_page_file", ctypes.c_uint64),
                        ("total_virtual", ctypes.c_uint64), ("available_virtual", ctypes.c_uint64),
                        ("available_extended", ctypes.c_uint64)]

        status = MemoryStatus()
        status.length = ctypes.sizeof(MemoryStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return round(status.total_physical / 2 ** 30, 1)
    except (AttributeError, OSError, ImportError):
        pass
    return None


def machine():
    return {"platform": platform.platform(), "python": platform.python_version(),
            "cpu": platform.uname().processor, "logical_cpus": os.cpu_count(),
            "ram_gib": ram_gib()}


def budget_verdicts(reading):
    mean_seconds = reading["mean_ms"] / 1000.0
    worst_seconds = reading["p99_ms"] / 1000.0
    return {
        "episode_reserve_fraction": round(reading["episode_seconds"] / ENGINE_EPISODE_RESERVE_SECONDS, 4),
        "fits_registered_turn_gate_p99": worst_seconds <= REGISTERED_TURN_GATE_SECONDS,
        "fits_mean_allowance": mean_seconds <= MEAN_ALLOWANCE_SECONDS,
        "fits_engine_turn_limit_p99": worst_seconds <= ENGINE_TURN_LIMIT_SECONDS,
        "fits_registered_episode_limit": reading["episode_seconds"] <= REGISTERED_EPISODE_LIMIT_SECONDS,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stride", type=int, default=1, help="keep one turn in this many")
    parser.add_argument("--out", default=os.path.join(RESULTS, "deploy_latency_curve.json"))
    args = parser.parse_args()

    reference = baked_reference()
    if reference is None:
        raise SystemExit("no baked_verification.json to check the narrowest arm against")
    turns = recorded_turns(args.stride)
    print("turns %d, workers per turn min %d max %d, baked whole-turn mean %s ms"
          % (len(turns), min(len(s) for _, s in turns), max(len(s) for _, s in turns),
             reference["mean_ms"]))

    report = {
        "schema_version": 1, "kind": "deploy_latency_curve", "card": CARD,
        "class": "UNREGISTERED_POSTHOC_DIAGNOSTIC",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/deploy_latency_curve.py --stride %d" % args.stride,
        "question": "how wide can a pure-Python student get before the 60 s episode reserve, rather "
                    "than the registered 1 ms gate, is what stops it",
        "machine": machine(),
        "engine_facts": {"act_timeout_seconds": ENGINE_TURN_LIMIT_SECONDS,
                         "episode_reserve_seconds": ENGINE_EPISODE_RESERVE_SECONDS},
        "budgets_this_lane_wrote": {
            "registered_turn_gate_p99_seconds": REGISTERED_TURN_GATE_SECONDS,
            "registered_parameter_cap": atomic_policy.PARAMETER_CAP,
            "registered_episode_limit_seconds": REGISTERED_EPISODE_LIMIT_SECONDS,
            "mean_allowance_seconds_from_budget_baseline": MEAN_ALLOWANCE_SECONDS},
        "baked_whole_turn_reference": reference,
        "turns": {"corpus": "scoring band 1760096-1760111", "timed": len(turns),
                  "mean_workers_per_turn": round(
                      statistics.fmean(len(slots) for _, slots in turns), 2)},
        "arms": {},
    }
    started = time.time()
    for name, base_width, trunk in ARMS:
        reading = measure(turns, weights_for(base_width, trunk), base_width)
        reading.update(budget_verdicts(reading))
        report["arms"][name] = reading
        print("%-24s params %-8s mean %7.3f ms p99 %7.3f ms episode %6.2f s reserve %5.2f%%%s"
              % (name, reading["parameters"], reading["mean_ms"], reading["p99_ms"],
                 reading["episode_seconds"], 100.0 * reading["episode_reserve_fraction"],
                 "" if reading["fits_mean_allowance"] else "  OVER THE ALLOWANCE"))

    trained = report["arms"]["shipped_shape_trained_weights"]
    ratio = trained["mean_ms"] / reference["mean_ms"] if reference["mean_ms"] else None
    report["known_answer_check"] = {
        "arm": "the shipped shape replayed with the exported trained weights, the same object the "
               "engine run timed",
        "expectation": "this arm has to land at or under the baked whole-turn mean, because the baked "
                       "run timed feature building and decoding on top of the same forward pass",
        "arm_forward_only_mean_ms": trained["mean_ms"],
        "baked_whole_turn_mean_ms": reference["mean_ms"],
        "ratio": round(ratio, 3) if ratio else None,
        "pass": bool(ratio and 0.05 <= ratio <= 1.0),
        "caveat": "the two runs cover different seeds, so their mean worker counts differ; the per-slot "
                  "figure is the population-free comparison and the ratio above is the coarse one",
    }
    report["random_versus_trained_gating_ms"] = round(
        report["arms"]["shipped_shape_random_weights"]["mean_ms"] - trained["mean_ms"], 4)
    report["feature_and_decoder_cost_ms_per_turn"] = round(
        max(0.0, reference["mean_ms"] - trained["mean_ms"]), 4)
    report["seconds"] = round(time.time() - started, 1)
    report["reading"] = {
        "widest_arm_inside_the_mean_allowance": widest(report, lambda a: a["fits_mean_allowance"]),
        "widest_arm_inside_the_registered_gate": widest(
            report, lambda a: a["fits_registered_turn_gate_p99"]),
        "note": "the allowance is a mean over turns and the gate is a p99, so an arm can clear one and "
                "not the other; the reserve fraction is the number that decides whether a size is "
                "deployable at all",
    }
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print("wrote %s (known-answer check %s)"
          % (args.out, report["known_answer_check"]["pass"]))
    return 0 if report["known_answer_check"]["pass"] else 1


def widest(report, passes):
    candidates = [(name, a["parameters"]) for name, a in report["arms"].items() if passes(a)]
    return max(candidates, key=lambda pair: pair[1])[0] if candidates else None


if __name__ == "__main__":
    sys.exit(main())
