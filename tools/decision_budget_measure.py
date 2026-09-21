"""Measure what the deployed entry actually costs against the online time allowance.

The engine gives one second per turn and a sixty second overage reserve for the whole episode, and
this repository requires any layer that ships to be measured for cold start, worst turn and episode
total. Until now the only figures on file were fragments measured for other questions: a network
student's mean and p95 (card 22), an overlay's own p99 (card 29), a simulator's throughput
(card 30). Nothing established the entry's distribution, so no candidate had a denominator.

A child process does the timing because cold start is part of the question: the entry loads a five
megabyte action tape at import, and a parent loop would measure that work once and then hide it.
The child plays a real episode with the entry wrapped by one of the measured shapes, records the
wall time of every `agent` call, and reports a digest of the submitted action stream so the
harness can prove the wrapper changed nothing but the clock.

Usage:
    python tools/decision_budget_measure.py --seeds 1652000 1652001 --out budget.json
    python tools/decision_budget_measure.py --child --seed 1652000 --variant table --out one.json
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ACT_TIMEOUT_SECONDS = 1.0
EPISODE_RESERVE_SECONDS = 60.0
TURNS = 719
VARIANTS = ("none", "copy", "table", "edit")


def load_entry(path):
    """Import the submission entry the way the online runner would, in this fresh process.

    Refuses anything that is not the shipped package shape. The default entry is the branch's own
    root main.py, and on some integration lines that file is the legacy policy rather than the tape
    agent that ships, so the first reading of this card priced the wrong agent for 16 episodes
    without anything in the report saying which file it had been.
    """
    package = Path(path).resolve().parent
    if not (package / "actions.json").exists():
        raise RuntimeError("%s has no actions.json beside it, so it is not the deployed package "
                           "shape and its cost must not be reported as the entry's" % path)
    started = time.perf_counter()
    spec = importlib.util.spec_from_file_location("deployed_entry", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, (time.perf_counter() - started) * 1000.0


PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL",
            "FERTILIZER")


def build_table(days=30):
    """A lookup table the size a compiled rule would realistically ship with: product by day."""
    return {(product, day): index * 0.37
            for index, (product, day) in enumerate((product, day)
                                                   for day in range(days)
                                                   for product in PRODUCTS)}


def wrap(entry_agent, variant):
    """Return an agent that behaves identically and costs the shape of a real additive layer.

    Anything a layer would prepare once, like its lookup table, is prepared here at build time and
    not inside the timed call. A first version built the table on every turn, which inflated the
    entry's own per-turn cost about twenty times and was caught by the profiling card.
    """
    table = build_table()

    def timed(*args):
        action = entry_agent(*args)
        if variant == "none":
            return action
        if variant == "copy":
            clone = copy.deepcopy(action)
            for order in (clone.get("market") or []):
                if order:
                    _ = str(order[0])
            return action
        if variant == "table":
            observation = args[0] if args else {}
            day = int((observation or {}).get("day", 0) or 0)
            for item in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK",
                         "WOOL", "FERTILIZER"):
                _ = table.get((item, day % 30), 0.0)
            return action
        if variant == "edit":
            clone = dict(action or {})
            orders = list(clone.get("market") or [])
            for _ in range(10):
                orders.append(["SELL", "WHEAT", 0])
                orders.pop()
            clone["market"] = orders
            return action
        raise ValueError("unknown variant %r" % variant)
    return timed


def digest(actions):
    """A stable fingerprint of the submitted stream, so equivalence is checkable without size."""
    blob = json.dumps(actions, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def timed_episode(seed, entry_path, opponent_path, variant, turns=TURNS):
    """Play one episode and return per-turn milliseconds, the action digest and the terminal cash."""
    from kaggle_environments import make
    entry, cold_start_ms = load_entry(entry_path)
    durations = []
    actions = []

    wrapped = wrap(entry.agent, variant)

    def instrumented(observation, configuration):
        started = time.perf_counter()
        action = wrapped(observation, configuration)
        durations.append((time.perf_counter() - started) * 1000.0)
        actions.append(action)
        return action

    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": turns + 1})
    env.run([instrumented, str(opponent_path)])
    # The engine swallows anything an agent raises and keeps playing, which would show up here as a
    # short or empty timing list rather than as an error. Fail closed instead of reporting a budget
    # measured on zero calls.
    if len(durations) < turns:
        raise RuntimeError("the timed run issued %d of %d turns, so a wrapper raised and the "
                           "engine swallowed it" % (len(durations), turns))
    final = env.steps[-1]
    return {"seed": seed, "variant": variant, "cold_start_ms": round(cold_start_ms, 3),
            "turns": len(durations), "turn_ms": [round(value, 4) for value in durations],
            "action_digest": digest(actions),
            "cash_seat0": final[0].reward, "cash_seat1": final[1].reward,
            "statuses": [final[0].status, final[1].status]}


def corrupt_observations():
    """The inputs that must reach the safe path, for measuring the worst case of the fallback."""
    bare = {"step": 40, "day": 1, "player": 0, "remainingOverageTime": 60.0}
    return [{"player": 0}, bare, {"player": 0, "farms": [], "market": None, "town": None},
            {"player": 0, "farms": [{"money": 10, "tiles": [], "farmer": [0, 0], "hands": [],
                                    "unlocked_quadrants": ["NW"]}],
             "private": {}, "market": {"inventory": {}, "prices": {}},
             "town": {"unlocked_shops": ["NOT_A_SHOP"]}}]


def fallback_timed(entry_path, repetitions=200):
    agent, cold_start_ms = load_entry(entry_path)
    cases = corrupt_observations()
    durations = []
    valid = 0
    for _ in range(repetitions):
        for case in cases:
            started = time.perf_counter()
            try:
                action = agent.agent(copy.deepcopy(case), {})
            except Exception as error:                                    # noqa: BLE001
                durations.append((time.perf_counter() - started) * 1000.0)
                return {"error": "%s: %s" % (type(error).__name__, error), "cold_start_ms":
                        round(cold_start_ms, 3)}
            durations.append((time.perf_counter() - started) * 1000.0)
            if isinstance(action, dict) and ("farmer" in action or "market" in action):
                valid += 1
    return {"cold_start_ms": round(cold_start_ms, 3), "calls": len(durations),
            "schema_valid_fallbacks": valid,
            "worst_ms": round(max(durations), 4), "p99_ms": round(quantile(durations, 0.99), 4)}


def quantile(values, fraction):
    """Nearest order statistic: the value at round(fraction x (n - 1)) of the sorted sample."""
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
    return ordered[index]


def describe(child):
    turns = child["turn_ms"]
    return {"variant": child["variant"], "seed": child["seed"], "turns": len(turns),
            "cold_start_ms": child["cold_start_ms"],
            "p50_ms": round(quantile(turns, 0.50), 4),
            "p95_ms": round(quantile(turns, 0.95), 4),
            "p99_ms": round(quantile(turns, 0.99), 4),
            "max_ms": round(max(turns), 4) if turns else 0.0,
            "turns_over_one_second": sum(1 for value in turns if value > ACT_TIMEOUT_SECONDS * 1e3),
            "episode_act_seconds": round(sum(turns) / 1000.0, 3),
            "reserve_fraction": round((sum(turns) / 1000.0 + child["cold_start_ms"] / 1000.0)
                                      / EPISODE_RESERVE_SECONDS, 5),
            "action_digest": child["action_digest"], "cash_seat0": child["cash_seat0"],
            "statuses": child["statuses"]}


def run_child(args):
    report = timed_episode(args.seed, args.entry, args.opponent, args.variant, args.turns)
    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report), encoding="utf-8")
    return 0


def run_parent(args):
    children = []
    for variant in VARIANTS:
        for seed in args.seeds:
            for attempt in (1, 2):
                out = args.scratch / ("child_%s_%d_%d.json" % (variant, seed, attempt))
                out.parent.mkdir(parents=True, exist_ok=True)
                command = [sys.executable, str(Path(__file__).resolve()), "--child",
                           "--seed", str(seed), "--variant", variant, "--entry", str(args.entry),
                           "--opponent", str(args.opponent), "--out", str(out),
                           "--turns", str(args.turns)]
                if attempt == 1:
                    command.append("--include-fallback")
                subprocess.run(command, check=True, cwd=str(ROOT), timeout=args.timeout)
                payload = json.loads(out.read_text(encoding="utf-8"))
                children.append(payload)
    described = [describe(child) for child in children]
    equivalence = check_equivalence(described)
    report = {
        "kind": "online_decision_budget_baseline",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/decision_budget_measure.py --seeds %s --opponent %s"
                  % (" ".join(str(seed) for seed in args.seeds), args.opponent),
        "machine": {"platform": platform.platform(), "python": platform.python_version(),
                    "processor": platform.processor()},
        "engine_pin": {"act_timeout_seconds": ACT_TIMEOUT_SECONDS,
                       "episode_reserve_seconds": EPISODE_RESERVE_SECONDS},
        "entry_sha256": hashlib.sha256(Path(args.entry).read_bytes()).hexdigest(),
        "tape_sha256": hashlib.sha256(
            (Path(args.entry).resolve().parent / "actions.json").read_bytes()).hexdigest(),
        "equivalence": equivalence,
        "runs": described,
        "fallback": [child.get("fallback") for child in children if child.get("fallback")][:1],
    }
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"equivalence": equivalence,
                      "summary": {variant: [row for row in described if row["variant"] == variant]
                                  for variant in VARIANTS}}, ensure_ascii=False, indent=2))
    return 0


def check_equivalence(described):
    """The wrapper may only cost time. Any divergence in the stream or the cash voids the reading."""
    out = {}
    for row in described:
        key = (row["seed"], row["action_digest"], str(row["cash_seat0"]))
        out.setdefault((row["seed"],), set()).add((row["action_digest"], str(row["cash_seat0"])))
    return {"seeds": {str(seed): sorted(digests) for seed, digests in out.items()},
            "all_variants_identical_per_seed": all(len(values) == 1 for values in out.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1652000, 1652001])
    parser.add_argument("--variant", choices=VARIANTS, default="none")
    parser.add_argument("--entry", type=Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=Path, required=True)
    parser.add_argument("--turns", type=int, default=TURNS)
    parser.add_argument("--scratch", type=Path, default=ROOT / ".budget_scratch")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--include-fallback", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.child:
        code = run_child(args)
        if args.include_fallback:
            path = Path(args.out)
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["fallback"] = fallback_timed(args.entry)
            path.write_text(json.dumps(payload), encoding="utf-8")
        return code
    return run_parent(args)


if __name__ == "__main__":
    raise SystemExit(main())
