"""Card 29 driver (offline-only): paired base/overlay engine rollouts for the harvest-timing
overlay, with a resumable jsonl ledger at (kind, seed, seat, table_id) grain.

Per (seed, seat):
  base    - run [production entry, examiner]; record our per-step action stream (the tape),
            terminal cash, statuses, and a harvest census (pattern, clean-eligible at
            delay 1/2 = guard clear AND tile still standing one step later in the base run).
  overlay - run [tape player wrapped by decide(tape[step], obs, step, table, pending,
            tape=[tape]), same examiner]; record cash, event counts, latency quantiles.
Return (gamma=1): overlay cash minus base cash for the same (seed, seat); cluster = seed.

Gates wired: g0 (empty-table identity, two-process determinism, census, p99 latency),
p0 (fixed delay_1 on every wheat quartile), and `fitcell` mode used by the G1 fitter
(one --table-file arm per invocation, fresh seeds supplied by the fitter).

Launch with PYTHONHASHSEED=0 on the command line; the process re-execs itself otherwise
so spawned workers inherit it.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import multiprocessing
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

EXAMINER = os.path.join(ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py")
DEFAULT_LEDGER = os.path.join(ROOT, "src", "agent", "experiments", "results",
                              "harvest_timing_overlay_20260921", "ledger.jsonl")
WHEAT_ARMS = dict([("WHEAT|d%d" % q, "delay_1") for q in range(4)])
ONE_SIDED_Z = 1.6449


def ensure_hashseed():
    if os.environ.get("PYTHONHASHSEED") != "0":
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)


def table_id(table):
    canon = json.dumps(sorted((k, v) for k, v in table.items()), sort_keys=True)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


def load_ledger(path):
    rows = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                rows[(row.get("kind"), row.get("seed"), row.get("seat"),
                      row.get("table_id"))] = row
    return rows


def append_rows(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        for row in rows:
            persisted = {key: value for key, value in row.items()
                         if not (key == "stream" and row.get("kind") == "overlay")}
            handle.write(json.dumps(persisted, sort_keys=True) + "\n")
            handle.flush()


def latency_quantiles(values):
    if not values:
        return {}
    ordered = sorted(values)

    def at(fraction):
        return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]
    return {"p50_ms": round(at(0.5) * 1000, 4), "p99_ms": round(at(0.99) * 1000, 4),
            "max_ms": round(ordered[-1] * 1000, 4)}


def run_base(job):
    """(seed, seat) -> base row: live policy vs examiner, tape + census.

    The census reads the agent's OWN callback observations: stored per-seat step entries
    may not carry the same observation the agent saw (seat 1's stored observation lacks
    the step field), so only callback input is authoritative.
    """
    seed, seat = job
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from tools.harvest_timing_overlay import _slot_position, _tile_at_position
    from tools.harvest_timing_overlay import look_ahead_clear

    spec = importlib.util.spec_from_file_location(
        "hvo_entry_%s_%s" % (os.getpid(), seed), os.path.join(ROOT, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(ROOT)

    actions_by_step = {}
    tiles_by_step = {}
    positions_by_step = {}
    started = time.time()
    with IsolatedFileAgent(EXAMINER, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})

        def ours(observation, configuration=None):
            step = int(observation.get("step", len(actions_by_step)))
            action = policy.act(observation)
            actions_by_step[step] = copy.deepcopy(action)
            slots = [(-1, (action or {}).get("farmer"))]
            slots += [(i, h) for i, h in enumerate((action or {}).get("hands") or [])]
            positions, tiles = {}, {}
            for slot, _verbs in slots:
                position = _slot_position(observation, slot)
                positions[slot] = position
                tiles[slot] = copy.deepcopy(_tile_at_position(observation, position)) \
                    if position is not None else None
            tiles_by_step[step] = tiles
            positions_by_step[step] = positions
            return action

        players = [ours, examiner] if seat == 0 else [examiner, ours]
        environment.run(players)
    stream = [copy.deepcopy(environment.steps[index][seat].get("action"))
              for index in range(1, len(environment.steps))]
    cash = float(environment.steps[-1][seat].get("observation")["farms"][seat]["money"])
    statuses = [str(environment.steps[-1][who].get("status")) for who in (seat, 1 - seat)]

    # callback step origin must match the tape index origin, else the guard misreads it
    aligned = all(actions_by_step.get(index - 1) == stream[index - 1]
                  for index in range(1, len(environment.steps)))

    # census: every harvest event with its pattern cell and clean-eligibility at each
    # delay depth = lookahead parked AND the due tape turn is PASS for that slot AND the
    # worker still stands at the same position then. (Tile standing after the swap is
    # verified live at re-emit; the base world already harvested, so census cannot test it.)
    events = []
    for step in sorted(actions_by_step):
        action = actions_by_step[step]
        slots = [(-1, action.get("farmer"))]
        slots += [(i, h) for i, h in enumerate(action.get("hands") or [])]
        for slot, verbs in slots:
            if not verbs or str(verbs[0]) != "HARVEST":
                continue
            pattern = _pattern_from_snapshot(tiles_by_step[step].get(slot), step)
            entry_row = {"step": step, "slot": slot, "pattern": pattern}
            for depth in (1, 2):
                guard = look_ahead_clear([stream], 0, step, slot, depth)
                due = stream[step + depth] if step + depth < len(stream) else None
                due_parked = False
                due_position = None
                if isinstance(due, dict):
                    if slot == -1:
                        due_verbs = due.get("farmer")
                    else:
                        due_hands = due.get("hands") or []
                        due_verbs = due_hands[slot] if slot < len(due_hands) else None
                    due_parked = bool(due_verbs) and str(due_verbs[0]) == "PASS"
                    due_positions = positions_by_step.get(step + depth)
                    due_position = due_positions.get(slot) if due_positions else None
                entry_row["eligible_delay%d" % depth] = bool(
                    pattern is not None and guard and due_parked
                    and due_position is not None
                    and due_position == positions_by_step[step].get(slot))
            events.append(entry_row)
    return {"kind": "base", "seed": int(seed), "seat": int(seat), "table_id": "",
            "pid": os.getpid(), "cash": cash, "statuses": statuses,
            "steps": len(stream), "aligned": aligned,
            "stream_sha": stream_sha(stream), "stream": stream, "harvest_events": events,
            "seconds": round(time.time() - started, 2)}


def _pattern_from_snapshot(tile, step):
    if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
        return None
    crop = tile.get("crop")
    if crop is None or tile.get("yield_units", 0) <= 0:
        return None
    day = step // 24
    quartile = 0 if day <= 7 else (1 if day <= 15 else (2 if day <= 22 else 3))
    return "%s|d%d" % (crop, quartile)


def run_overlay(job):
    """(seed, seat, table, tape) -> overlay row: tape player wrapped by decide()."""
    seed, seat, table, tape = job
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from tools.harvest_timing_overlay import decide

    pending = {}
    latencies = []
    events = defaultdict(int)
    started = time.time()
    with IsolatedFileAgent(EXAMINER, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})

        def ours(observation, configuration=None):
            step = int(observation.get("step", 0))
            tape_action = tape[step] if step < len(tape) else {"farmer": ["PASS"], "hands": []}
            call_started = time.perf_counter()
            emitted, event = decide(tape_action, observation, step, table, pending,
                                    tape=[tape])
            latencies.append(time.perf_counter() - call_started)
            if event is not None:
                events[event["kind"]] += 1
            return emitted

        players = [ours, examiner] if seat == 0 else [examiner, ours]
        environment.run(players)
    stream = [copy.deepcopy(environment.steps[index][seat].get("action"))
              for index in range(1, len(environment.steps))]
    cash = float(environment.steps[-1][seat].get("observation")["farms"][seat]["money"])
    statuses = [str(environment.steps[-1][who].get("status")) for who in (seat, 1 - seat)]
    return {"kind": "overlay", "seed": int(seed), "seat": int(seat),
            "table_id": table_id(table), "pid": os.getpid(), "cash": cash,
            "statuses": statuses, "steps": len(stream), "stream_sha": stream_sha(stream),
            "stream": stream, "events": dict(events),
            "latency": latency_quantiles(latencies),
            "seconds": round(time.time() - started, 2)}


def stream_sha(stream):
    return hashlib.sha256(json.dumps(stream, sort_keys=True).encode("utf-8")).hexdigest()


def cluster_margins(rows_by_seed):
    margins = []
    for seed, seat_rows in sorted(rows_by_seed.items()):
        values = [row["margin"] for row in seat_rows]
        margins.append(sum(values) / len(values))
    count = len(margins)
    mean = sum(margins) / count
    sd = (sum((m - mean) ** 2 for m in margins) / max(1, count - 1)) ** 0.5
    se = sd / math.sqrt(count) if count else 0.0
    return {"clusters": count, "mean": round(mean, 1), "cluster_sd": round(sd, 1),
            "se": round(se, 1), "one_sided_95_lower": round(mean - ONE_SIDED_Z * se, 1),
            "clusters_positive": sum(1 for m in margins if m > 0),
            "margin_per_cluster": [round(m, 1) for m in margins]}


def pooled_quantile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]


def run_pool(jobs, kind, workers):
    results = []
    with ProcessPoolExecutor(max_workers=workers,
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        for index, row in enumerate(pool.map(kind, jobs, chunksize=1)):
            results.append(row)
            print("  %s %d/%d seed=%s seat=%s %.0fs" % (
                kind.__name__, index + 1, len(jobs), row.get("seed"), row.get("seat"),
                time.time()), flush=True)
    return results


def needed_base_rows(rows, seeds, seats, ledger):
    missing = []
    for seed in seeds:
        for seat in seats:
            if ("base", seed, seat, "") not in ledger:
                missing.append((seed, seat))
    return missing


def summarize_gate(gate, ledger, seeds, table, extra=None):
    tid = table_id(table)
    per_seed = defaultdict(list)
    crash = 0
    delayed_per_game = []
    latency_values = []
    for seed in seeds:
        for seat in (0, 1):
            base = ledger.get(("base", seed, seat, ""))
            overlay = ledger.get(("overlay", seed, seat, tid))
            if not base or not overlay:
                continue
            if base["statuses"][0] != "DONE" or overlay["statuses"][0] != "DONE":
                crash += 1
            per_seed[seed].append({"margin": overlay["cash"] - base["cash"]})
            delayed_per_game.append(overlay["events"].get("delayed", 0))
            if overlay.get("latency"):
                latency_values.append(overlay["latency"]["p99_ms"])
    stats = cluster_margins(per_seed)
    stats["crash_or_incomplete"] = crash
    stats["delayed_events_per_game_min"] = min(delayed_per_game) if delayed_per_game else None
    stats["delayed_events_per_game_mean"] = (round(sum(delayed_per_game) / len(delayed_per_game), 1)
                                             if delayed_per_game else None)
    stats["overlay_p99_ms_max"] = max(latency_values) if latency_values else None
    payload = {"kind": "card29_harvest_timing_gate", "gate": gate,
               "captured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "table": table, "table_id": tid, "seeds": list(seeds), **stats}
    if extra:
        payload.update(extra)
    return payload


def main(argv=None):
    ensure_hashseed()
    parser = argparse.ArgumentParser(description="card 29 paired driver")
    parser.add_argument("--gate", required=True, choices=("g0", "p0", "arm"))
    parser.add_argument("--seeds", type=int, nargs="*", required=True)
    parser.add_argument("--table-file", help="arm gate only: JSON table for this arm")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--ledger", default=DEFAULT_LEDGER)
    parser.add_argument("--out", help="gate summary JSON path")
    args = parser.parse_args(argv)
    os.environ["HARVEST_OVERLAY_RERAISE"] = "1"
    ledger_path = args.ledger
    ledger = load_ledger(ledger_path)

    if args.gate == "g0":
        # determinism: the same base job executed twice must land in two different worker
        # processes AND agree byte-for-byte; run two one-worker pools sequentially.
        first_two = args.seeds[:2]
        jobs = [(seed, seat) for seed in first_two for seat in (0, 1)]
        pass_a = run_pool(jobs, run_base, 1)
        pass_b = run_pool(jobs, run_base, 1)
        identity = []
        for row_a, row_b in zip(pass_a, pass_b):
            identity.append({"seed": row_a["seed"], "seat": row_a["seat"],
                             "byte_identical": row_a["stream_sha"] == row_b["stream_sha"],
                             "distinct_pids": row_a["pid"] != row_b["pid"],
                             "aligned": row_a["aligned"]})
        append_rows(ledger_path, pass_a)
        for row in pass_a:
            ledger[("base", row["seed"], row["seat"], "")] = row
        empty = {}
        overlay_jobs = [(row["seed"], row["seat"], empty, row["stream"]) for row in pass_a]
        overlays = run_pool(overlay_jobs, run_overlay, args.workers)
        append_rows(ledger_path, overlays)
        for row in overlays:
            ledger[("overlay", row["seed"], row["seat"], row["table_id"])] = row
        census = defaultdict(int)
        eligible1 = defaultdict(int)
        for row in pass_a:
            for event in row["harvest_events"]:
                census[event["pattern"] or "ungrouped"] += 1
                if event["eligible_delay1"]:
                    eligible1[event["pattern"] or "ungrouped"] += 1
        summary = summarize_gate("g0", ledger, first_two, empty, extra={
            "identity_and_determinism": identity,
            "empty_table_byte_identity": all(
                row["stream_sha"] == ledger[("base", row["seed"], row["seat"], "")]["stream_sha"]
                for row in overlays),
            "harvest_census_per_base_game_sum": dict(census),
            "eligible_delay1_per_base_game_sum": dict(eligible1),
        })
        print(json.dumps(summary, indent=1))
        if args.out:
            with open(args.out, "w", encoding="utf-8") as handle:
                json.dump(summary, handle, indent=1)
        return 0

    table = WHEAT_ARMS if args.gate == "p0" else json.load(open(args.table_file, encoding="utf-8"))
    missing = [(seed, seat) for seed in args.seeds for seat in (0, 1)
               if ("base", seed, seat, "") not in ledger]
    if missing:
        base_rows = run_pool(missing, run_base, args.workers)
        append_rows(ledger_path, base_rows)
        for row in base_rows:
            ledger[("base", row["seed"], row["seat"], "")] = row
    overlay_jobs = [(seed, seat, table,
                     ledger[("base", seed, seat, "")]["stream"])
                    for seed in args.seeds for seat in (0, 1)
                    if ("overlay", seed, seat, table_id(table)) not in ledger]
    if overlay_jobs:
        overlay_rows = run_pool(overlay_jobs, run_overlay, args.workers)
        append_rows(ledger_path, overlay_rows)
        for row in overlay_rows:
            ledger[("overlay", row["seed"], row["seat"], row["table_id"])] = row
    summary = summarize_gate(args.gate, ledger, args.seeds, table)
    print(json.dumps(summary, indent=1))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
