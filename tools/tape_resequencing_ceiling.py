#!/usr/bin/env python3
"""CARD-JOB-ORDER-RESEQUENCING-20260919, stage P0: what is the best possible saving from re-sequencing?

The previous card's census showed the recording's routes are already shortest paths to whatever the
worker decided to do next, so nothing is left in the geometry. The one part of the walking share never
tested is the order: each worker keeps exactly its own recorded set of jobs for a day, but may do them
in any order. This measures how much intra-day travel the best ordering of those same stops could save,
ignoring time windows, other workers and everything else that could stop it from being realised. It is
deliberately an upper bound: the most a feasible re-sequencer could ever free.

Offline tooling. Never imported by online code.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import tape_walking_census as census      # noqa: E402  (shared episode skeleton)

CARD = "CARD-JOB-ORDER-RESEQUENCING-20260919"
TURNS_PER_DAY = 24
IDLE = "PASS"
WALKING = census.WALKING
EXACT_STOP_LIMIT = 12
FUNDING_BAR_POOLED = 0.25
FUNDING_BAR_PER_PLAN = 0.20


def frames(steps, player):
    """Frames where one crew slot means the same unit before and after the action.

    The engine dismisses the hired hands at the end of every day and returns everyone to the shed, so
    the first step of a day carries the previous day's positions and its hand verbs act on nothing.
    Reading those frames as movement invents distance that was never walked, which is exactly what the
    first run of this tool did before the corrected numbers below.
    """
    for index in range(1, len(steps)):
        action = census.state_field(steps[index][player], "action")
        before_obs = census.state_field(steps[index - 1][player], "observation")
        after_obs = census.state_field(steps[index][player], "observation")
        if not action or not before_obs or not after_obs:
            continue
        slots = [action.get("farmer") or [IDLE]] + [hand or [IDLE] for hand in (action.get("hands") or [])]
        before = census.positions_of(before_obs, player)
        after = census.positions_of(after_obs, player)
        if not len(before) == len(after) == len(slots):
            continue
        yield index, slots, before


def work_turns(steps, player):
    """Per worker, the ordered list of (day, tile) for every job the recording has it do."""
    jobs = {}
    for index, slots, positions in frames(steps, player):
        day = index // TURNS_PER_DAY
        for worker in range(len(slots)):
            verb = (slots[worker] or [IDLE])[0]
            if verb in WALKING or verb == IDLE:
                continue
            jobs.setdefault(worker, []).append((day, positions[worker], verb))
    return jobs


def route_length(start, stops):
    """Distance of visiting stops in the given order, starting from start."""
    total, previous = 0, start
    for stop in stops:
        total += census.manhattan(previous, stop)
        previous = stop
    return total


def nearest_neighbour_then_two_opt(start, stops):
    """A good not exact tour, used when there are too many stops for the exhaustive solve."""
    remaining = list(stops)
    order = []
    current = start
    while remaining:
        nxt = min(range(len(remaining)),
                  key=lambda i: (census.manhattan(current, remaining[i]), remaining[i]))
        current = remaining.pop(nxt)
        order.append(current)
    best_order, best_length = order, route_length(start, order)
    improved = True
    while improved and len(best_order) > 2:
        improved = False
        for i in range(len(best_order) - 1):
            for j in range(i + 1, len(best_order)):
            # reversing a segment is the whole two-opt move on an open path
                candidate = best_order[:i] + best_order[i:j + 1][::-1] + best_order[j + 1:]
                length = route_length(start, candidate)
                if length < best_length:
                    best_order, best_length, improved = candidate, length, True
                    break
            if improved:
                break
    return best_length


def optimal_route_length(start, stops):
    """Shortest open path from start through every stop, by Held-Karp when it is small enough."""
    unique = list(dict.fromkeys(stops))
    if len(unique) < 2:
        return route_length(start, unique)
    if len(unique) > EXACT_STOP_LIMIT:
        return nearest_neighbour_then_two_opt(start, unique)
    count = len(unique)
    distance = [[census.manhattan(a, b) for b in unique] for a in unique]
    full = (1 << count) - 1
    states = [{} for _ in range(1 << count)]
    for index, stop in enumerate(unique):
        states[1 << index][index] = census.manhattan(start, stop)
    for mask in range(1 << count):
        for last, length in states[mask].items():
            for nxt in range(count):
                if mask & (1 << nxt):
                    continue
                reached = mask | (1 << nxt)
                candidate = length + distance[last][nxt]
                if candidate < states[reached].get(nxt, 10 ** 9):
                    states[reached][nxt] = candidate
    return min(states[full].values())


def day_saving(start, stops):
    """Recorded intra-day distance against the best ordering of the same stops."""
    recorded = route_length(start, stops)
    if len(stops) < 2:
        return recorded, recorded, True
    best = optimal_route_length(start, stops)
    return recorded, best, len(dict.fromkeys(stops)) <= EXACT_STOP_LIMIT


def analyse_plan(plan, seed, log):
    steps, money, _ = census.run_episode(plan, seed)
    jobs = work_turns(steps, 0)
    starts = {}
    for index, _slots, positions in frames(steps, 0):
        day = index // TURNS_PER_DAY
        for worker, position in enumerate(positions):
            starts.setdefault((worker, day), position)
    recorded_total = best_total = 0
    exact_days = days = 0
    stop_counts = []
    for worker, entries in jobs.items():
        by_day = {}
        for day, tile, _verb in entries:
            by_day.setdefault(day, []).append(tile)
        for day, stops in sorted(by_day.items()):
            if len(stops) < 2:
                continue
            start = starts.get((worker, day), stops[0])
            recorded, best, was_exact = day_saving(start, stops)
            recorded_total += recorded
            best_total += best
            exact_days += 1 if was_exact else 0
            days += 1
            stop_counts.append(len(dict.fromkeys(stops)))
    saving = 1 - best_total / recorded_total if recorded_total else 0.0
    report = {"worker_days": days,
              "exact_solved_worker_days": exact_days,
              "mean_unique_stops_per_worker_day":
                  round(sum(stop_counts) / len(stop_counts), 2) if stop_counts else 0.0,
              "recorded_intra_day_job_distance": recorded_total,
              "best_intra_day_job_distance": best_total,
              "saving_share": round(saving, 4),
              "final_money": money}
    log("plan %2d  worker-days %4d (exact %4d)  mean stops %.1f  recorded %6d  best %6d  "
        "saving %.4f  money %9.1f"
        % (plan, days, exact_days, report["mean_unique_stops_per_worker_day"], recorded_total,
           best_total, saving, money))
    return report


def routing_selection(seeds, log):
    seen = {}
    for seed in seeds:
        _, money, plan = census.run_episode(None, seed)
        seen[str(plan)] = seen.get(str(plan), 0) + 1
        log("routing seed %d -> plan %s (money %.1f)" % (seed, plan, money))
    return seen


def decide(per_plan, routing):
    """Apply the preregistered bar: pooled saving, and per plan for the two most-selected tapes."""
    recorded = sum(row["recorded_intra_day_job_distance"] for row in per_plan.values())
    best = sum(row["best_intra_day_job_distance"] for row in per_plan.values())
    pooled = 1 - best / recorded if recorded else 0.0
    named = [plan for plan, _ in sorted(routing.items(), key=lambda item: -item[1])[:2]] or ["0"]
    per_named = {plan: per_plan[plan]["saving_share"] for plan in named if plan in per_plan}
    funded = bool(pooled >= FUNDING_BAR_POOLED and per_named
                  and all(value >= FUNDING_BAR_PER_PLAN for value in per_named.values()))
    return {"pooled_saving_share": round(pooled, 4),
            "funding_bars": {"pooled": FUNDING_BAR_POOLED, "per_most_selected_plan": FUNDING_BAR_PER_PLAN},
            "most_selected_plans": named, "saving_in_most_selected": per_named,
            "lowest_saving_any_plan": min((row["saving_share"] for row in per_plan.values()), default=0.0),
            "funded": funded}


def self_test():
    checks = []

    def record(name, passed):
        checks.append((name, bool(passed)))

    start = (0, 0)
    # A day whose recorded order zig-zags across the field: (0,9) then (0,1) then (0,2).
    zigzag = [(0, 9), (0, 1), (0, 2)]
    recorded, best, exact = day_saving(start, zigzag)
    record("the zig-zag route is longer than the sane one", recorded == 18 and best == 9)
    record("a day with two stops is solved exactly", exact and recorded > best)
    # A recorded order that is already optimal must show no saving, so the tool cannot invent one.
    direct = [(0, 1), (0, 2), (0, 3)]
    recorded, best, _ = day_saving(start, direct)
    record("an already optimal order saves nothing", recorded == best == 3)
    # Repeats on the same tile must not inflate the tour.
    repeats = [(0, 5), (0, 5), (0, 1)]
    recorded, best, _ = day_saving(start, repeats)
    record("jobs on one tile collapse to one stop for the optimum", best == 5 and recorded == 9)
    # A single stop day contributes nothing.
    recorded, best, _ = day_saving((0, 0), [(4, 4)])
    record("a one-stop day has no order to improve", recorded == best == 8)
    # The heuristic must find the optimum on a case the exhaustive solve can be checked against.
    grid = [(9, 0), (9, 9), (0, 9), (5, 5)]
    exhaustive = optimal_route_length((0, 0), grid)
    heuristic = nearest_neighbour_then_two_opt((0, 0), list(dict.fromkeys(grid)))
    record("nearest neighbour with two opt matches the exhaustive solve here",
           exhaustive == heuristic)
    record("the exhaustive solve never beats the order it is given",
           exhaustive <= route_length((0, 0), grid))
    ok = sum(1 for _, passed in checks if passed)
    for name, passed in checks:
        print(("pass " if passed else "FAIL ") + name)
    print("%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--plans", default=",".join(str(i) for i in range(13)))
    parser.add_argument("--seed", type=int, default=census.REFERENCE_SEED)
    parser.add_argument("--out", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "job_order_resequencing_20260919",
        "p0_resequencing_ceiling.json"))
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    def log(message):
        print(message, flush=True)

    plans = [int(item) for item in args.plans.split(",")]
    started = time.time()
    per_plan = {str(plan): analyse_plan(plan, args.seed, log) for plan in plans}
    routing = routing_selection(census.ROUTING_SAMPLE_SEEDS, log)
    verdict = decide(per_plan, routing)
    record = {
        "schema_version": 1,
        "kind": "p0_resequencing_ceiling",
        "card": CARD,
        "prereg": "src/agent/experiments/prereg/job_order_resequencing_20260919.json",
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tape_file_sha256": census.digest(os.path.join(ROOT, "actions.json")),
        "reference_seed": args.seed,
        "reference_seed_provenance": "reused cluster id from CARD-TAPE-COMPILER-LAYER-20260919; stated "
                                     "because a reused seed is not an independent sample",
        "definitions": {
            "worker_day": "one worker's own recorded jobs inside one in-game day, needs at least two stops",
            "start": "where that worker stood at the first turn of that day",
            "recorded_distance": "walking distance between successive job tiles in the recorded order",
            "best_distance": "shortest open path over the same distinct tiles from the same start, exact "
                             "Held-Karp up to twelve stops and nearest-neighbour with two opt beyond that",
            "upper_bound": "no time windows, no other workers, no engine legality, so this can only "
                           "overstate what a real re-sequencer could realise",
        },
        "per_plan": per_plan,
        "routing_selection_counts": routing,
        "verdict": verdict,
        "wall_seconds": round(time.time() - started, 1),
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=1)
    log("verdict: %s" % json.dumps(verdict, ensure_ascii=False))
    log("wrote %s in %.1fs" % (args.out, time.time() - started))
    return 0


if __name__ == "__main__":
    sys.exit(main())
