"""Find where the entry's slow turn actually goes, before writing any fallback for it.

The budget baseline measured one reproducible turn at 97 to 111 ms while every other turn stayed
under 3.3 ms. A reserve-aware level table is only worth building if some named stage of the entry's
own work accounts for that spike, so this diagnostic answers three things in one fresh process:

* how long the focused turns take, measured the same way the baseline card measured all of them;
* what the profiler attributes inside one focused turn, with the profiler's own overhead reported
  separately rather than mixed in;
* whether the turn is interpreter garbage collection rather than entry work, tested by repeating the
  same step with the collector disabled and by reading the generation counters around it.

Run it through a child process so cold start and the tape load match the deployed shape:
    python tools/overage_profile.py --seed 1652000 --opponent <file> --focus 536 537 538 539
"""
from __future__ import annotations

import argparse
import copy
import cProfile
import datetime as dt
import gc
import importlib.util
import json
import pstats
import sys
import time
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ACT_TIMEOUT_MS = 1000.0
NEWLINE = "\n"


def load_entry(path):
    started = time.perf_counter()
    spec = importlib.util.spec_from_file_location("deployed_entry", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, (time.perf_counter() - started) * 1000.0


def gen_counts():
    return list(gc.get_count())


def profile_one_call(call, observation, configuration):
    """Time one turn, once plainly and once under the profiler, and report both."""
    plain_start = time.perf_counter()
    call(observation, configuration)
    plain_ms = (time.perf_counter() - plain_start) * 1000.0

    counts_before = gen_counts()
    profiler = cProfile.Profile()
    started = time.perf_counter()
    action = profiler.runcall(call, observation, configuration)
    profiled_ms = (time.perf_counter() - started) * 1000.0
    report = StringIO()
    pstats.Stats(profiler, stream=report).sort_stats("cumulative").print_stats(12)
    return {"plain_ms": round(plain_ms, 3), "profiled_ms": round(profiled_ms, 3),
            "returned_valid_action": isinstance(action, dict) and "market" in action,
            "gc_counts_before": counts_before, "gc_counts_after": gen_counts(),
            "top_frames": [line.rstrip() for line in report.getvalue().splitlines()[4:20]]}


def timed_run(seed, entry_path, opponent_path, focus, turns=719, disable_gc_on_focus=False):
    entry, cold_start_ms = load_entry(entry_path)
    focus = set(focus)
    durations = {}
    observations = []

    def instrumented(observation, configuration):
        step = len(observations)
        observations.append(observation)
        if step in focus:
            # Repeating the call here would change what the engine sees, so the profiled repeat
            # happens after the game, on the captured observation, and only for the focus steps.
            started = time.perf_counter()
            action = entry.agent(observation, configuration)
            durations[step] = (time.perf_counter() - started) * 1000.0
            return action
        started = time.perf_counter()
        action = entry.agent(observation, configuration)
        durations[step] = (time.perf_counter() - started) * 1000.0
        return action

    if disable_gc_on_focus:
        gc.disable()
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": turns + 1})
    env.run([instrumented, str(opponent_path)])
    if disable_gc_on_focus:
        gc.enable()
    return durations, observations, cold_start_ms


def fallback_probe(entry_path):
    """Call the entry with the payloads a bad deploy or a lean runner could hand it.

    A corrupt tape is the packaging failure that matters most, so it is tested by copying the entry
    into a directory with a truncated actions.json rather than by monkeypatching, which would prove
    nothing about the real load path.
    """
    import shutil
    import tempfile

    workspace = Path(tempfile.mkdtemp(prefix="deployed_fallback_"))
    package = workspace / "pkg"
    package.mkdir()
    shutil.copy(entry_path, package / "main.py")
    (package / "actions.json").write_text('{"tapes": [truncated', encoding="utf-8")
    module_path = package / "main.py"

    def load():
        spec = importlib.util.spec_from_file_location("probe_entry_" + str(abs(hash(str(module_path)))),
                                                      str(module_path))
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module

    observation = {"player": 0, "step": 0, "day": 0, "hour": 0,
                   "farms": [{"money": 3000.0, "tiles": [[None] * 10 for _ in range(10)],
                              "farmer": [4, 4], "hands": [], "unlocked_quadrants": ["NW"],
                              "hires_today": 0}] * 2,
                   "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
                   "market": {"inventory": {"WHEAT": 10000}, "prices": {"WHEAT": 25}},
                   "town": {"unlocked_shops": []}, "remainingOverageTime": 60.0}
    cases = {"corrupt_tape": observation,
             "missing_town_block": {key: value for key, value in observation.items() if key != "town"},
             "no_reserve_field": {key: value for key, value in observation.items()
                                  if key != "remainingOverageTime"},
             "empty_observation": {},
             "reserve_zero_and_negative": dict(observation, remainingOverageTime=-5.0)}
    outcomes = {}
    for name, payload in cases.items():
        try:
            action = load().agent(copy.deepcopy(payload), {})
            valid = isinstance(action, dict) and {"farmer", "hands", "market"} <= set(action)
            outcomes[name] = {"raised": False, "schema_valid": bool(valid),
                              "keys": sorted(action) if isinstance(action, dict) else None}
        except Exception as error:                                       # noqa: BLE001
            outcomes[name] = {"raised": True, "error": "%s: %s" % (type(error).__name__, error)[:160]}
    shutil.rmtree(workspace, ignore_errors=True)
    return {"kind": "deployed_fallback_probe", "entry": str(entry_path),
            "all_cases_survived": all(not value.get("raised") and value.get("schema_valid", False)
                                       for value in outcomes.values()),
            "cases": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1652000)
    parser.add_argument("--entry", type=Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=Path, required=True)
    parser.add_argument("--focus", type=int, nargs="+", default=[536, 537, 538, 539])
    parser.add_argument("--turns", type=int, default=719)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fallback-probe", action="store_true",
                        help="write only the corrupt-payload survival table")
    args = parser.parse_args()

    if args.fallback_probe:
        probe = fallback_probe(ROOT / "main.py")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(probe, ensure_ascii=False, indent=2) + NEWLINE,
                            encoding="utf-8")
        print(json.dumps(probe, ensure_ascii=False, indent=2))
        return 0

    gc.collect()
    durations, observations, cold_start_ms = timed_run(
        args.seed, args.entry, args.opponent, args.focus, args.turns)
    slowest = sorted(durations, key=lambda step: -durations[step])[:5]
    live_entry, _ = load_entry(args.entry)

    gc.collect()
    gc.disable()
    no_collector = {}
    for step in sorted(set(args.focus) | set(slowest[:3])):
        if step >= len(observations):
            continue
        started = time.perf_counter()
        live_entry.agent(observations[step], {})
        no_collector[step] = round((time.perf_counter() - started) * 1000.0, 3)
    gc.enable()

    profiles = {}
    for step in sorted(set(args.focus) | set(slowest[:3])):
        if step < len(observations):
            profiles[step] = profile_one_call(live_entry.agent, observations[step], {})

    report = {
        "kind": "overage_slow_turn_profile",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/overage_profile.py --seed %d --opponent %s" % (args.seed, args.opponent),
        "seed": args.seed, "turns_seen": len(durations),
        "cold_start_ms": round(cold_start_ms, 3),
        "first_pass_durations_ms": {str(step): round(durations[step], 3) for step in durations},
        "slowest_turns_first_pass": {str(step): round(durations[step], 3) for step in slowest},
        "turns_over_50ms_first_pass": sum(1 for value in durations.values() if value > 50.0),
        "repeat_with_collector_disabled_ms": no_collector,
        "per_step_profile": {str(step): value for step, value in profiles.items()},
        "reading_notes": [
            "the first pass runs inside the live game and is the only number comparable to the "
            "budget baseline; every later block repeats the same call on a captured observation, so "
            "it is cheaper or dearer for reasons of its own",
            "profiled_ms always exceeds plain_ms because the profiler costs what it measures, which "
            "is why both are reported",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"slowest_turns_first_pass": report["slowest_turns_first_pass"],
                      "turns_over_50ms_first_pass": report["turns_over_50ms_first_pass"],
                      "repeat_with_collector_disabled_ms": no_collector}, indent=2))
    for step, value in list(profiles.items())[:4]:
        print("step", step, "plain_ms", value["plain_ms"], "gc", value["gc_counts_before"],
              "->", value["gc_counts_after"])
        for line in value["top_frames"][:9]:
            print("   ", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
