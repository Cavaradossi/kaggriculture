#!/usr/bin/env python3
"""CARD-TAPE-SEQUENCE-EXECUTOR-20260919, stage P0: how much of the recording's walking is slack?

The card's premise is that the plan lives in the order of a worker's jobs. Before writing an executor
that keeps that order and re-decides targets, this measures the only thing such a layer can buy: turns
spent walking that do not bring the worker closer to the tile where its next job lands. The
preregistered funding bar is 8.0 percent of all worker-turns, pooled and again inside each of the two
plans the router selects most often.

Two distances are reported for the same turns. The preregistered one is crow-flies Manhattan. The
second is a breadth-first distance over tiles a worker can actually stand on, which is what separates
a genuine detour from a walk that has to go round locked ground.

Offline tooling. Reads actions.json and the pinned engine; never imported by online code.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from collections import deque
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-TAPE-SEQUENCE-EXECUTOR-20260919"
TURNS_PER_DAY = 24
WALKING = ("NORTH", "SOUTH", "EAST", "WEST")
IDLE = "PASS"
REFERENCE_SEED = 34000          # registered by CARD-TAPE-COMPILER-LAYER-20260919
ROUTING_SAMPLE_SEEDS = (34000, 34001, 34002, 34003, 34004, 34005, 34006, 34007)
FUNDING_BAR = 0.08
PROGRESS = "progress"
AWAY = "away_from_job"
STUCK = "blocked_no_move"
UNREACHABLE = "job_tile_unreachable"
IDLE_WITH_JOB = "idle_with_pending_job"
IDLE_WITHOUT_JOB = "idle_no_job_left"
WALK_WITHOUT_JOB = "walk_no_job_left"
TURN_KEYS = (PROGRESS, AWAY, STUCK, UNREACHABLE, IDLE_WITH_JOB, "work", WALK_WITHOUT_JOB,
             IDLE_WITHOUT_JOB)


def load_parent_entry(folder=ROOT):
    spec = importlib.util.spec_from_file_location("parent_entry", os.path.join(folder, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def state_field(state, name):
    if isinstance(state, dict):
        return state.get(name)
    return getattr(state, name, None)


def positions_of(observation, player):
    farm = observation["farms"][player]
    return [tuple(farm["farmer"]), *(tuple(hand) for hand in (farm.get("hands") or []))]


def tiles_of(observation, player):
    return observation["farms"][player]["tiles"]


def manhattan(one, two):
    return abs(one[0] - two[0]) + abs(one[1] - two[1])


def walkable(tiles, position):
    x, y = position
    return 0 <= y < len(tiles) and 0 <= x < len(tiles[y]) and not isinstance(tiles[y][x], str)


def steps_to_job(tiles, start, target, limit=80):
    """Breadth-first distance over standable tiles, or None when the target cannot be reached."""
    if start == target:
        return 0
    if not walkable(tiles, start) or not walkable(tiles, target):
        return None
    seen = {start}
    frontier = deque([(start, 0)])
    while frontier:
        (x, y), depth = frontier.popleft()
        if depth >= limit:
            return None
        for neighbour in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if neighbour in seen or not walkable(tiles, neighbour):
                continue
            if neighbour == target:
                return depth + 1
            seen.add(neighbour)
            frontier.append((neighbour, depth + 1))
    return None


def classify_worker_turn(before, after, target, tiles):
    """One walking turn, judged both crow-flies and over standable ground."""
    if before == after:
        return STUCK, STUCK
    crow_flies = PROGRESS if manhattan(after, target) < manhattan(before, target) else AWAY
    route_before = steps_to_job(tiles, before, target)
    route_after = steps_to_job(tiles, after, target)
    if route_before is None or route_after is None:
        return crow_flies, UNREACHABLE
    if route_after > route_before:
        return crow_flies, AWAY
    return crow_flies, PROGRESS


def new_counts():
    return {key: 0 for key in TURN_KEYS}


def tally_turns(steps, player):
    """Classify every worker-turn of one episode.

    The engine records, at index i, the action issued from observation i-1 together with the world
    after that action, so the tile a work verb acts on is the worker's position in observation i-1.
    """
    frames = []
    for index in range(1, len(steps)):
        action = state_field(steps[index][player], "action")
        before_obs = state_field(steps[index - 1][player], "observation")
        after_obs = state_field(steps[index][player], "observation")
        if not action or not before_obs or not after_obs:
            continue
        frames.append((index, [action.get("farmer") or [IDLE]]
                       + [hand or [IDLE] for hand in (action.get("hands") or [])],
                       positions_of(before_obs, player), positions_of(after_obs, player),
                       tiles_of(before_obs, player)))
    crow_flies = new_counts()
    routed = new_counts()
    worker_count = max((len(frame[2]) for frame in frames), default=0)
    for worker in range(worker_count):
        target = None
        for index, slots, before, after, tiles in reversed(frames):
            if worker >= len(slots) or worker >= len(before) or worker >= len(after):
                continue
            verb = (slots[worker] or [IDLE])[0]
            if verb in WALKING:
                if target is None:
                    crow_flies[WALK_WITHOUT_JOB] += 1
                    routed[WALK_WITHOUT_JOB] += 1
                    continue
                straight, around = classify_worker_turn(before[worker], after[worker], target, tiles)
            else:
                if verb == IDLE:
                    straight = around = IDLE_WITH_JOB if target is not None else IDLE_WITHOUT_JOB
                else:
                    straight = around = "work"
                    target = before[worker]          # the tile this job actually happened on
            crow_flies[straight] += 1
            routed[around] += 1
    total = sum(crow_flies.values())
    return {"worker_turns": total, "counts": crow_flies, "route_counts": routed,
            "shares": {name: _shares(counts, total) for name, counts in
                       (("crow_flies", crow_flies), ("route", routed))}}


def _shares(counts, total):
    slack = counts[AWAY] + counts[STUCK] + counts[UNREACHABLE]
    walking = counts[PROGRESS] + slack
    return {"slack_share_of_worker_turns": round(slack / total, 4) if total else 0.0,
            "walking_share_of_worker_turns": round(walking / total, 4) if total else 0.0,
            "slack_share_of_walking_turns": round(slack / walking, 4) if walking else 0.0}


def run_episode(forced_plan, seed, opponent="pass"):
    """One episode with the parent entry point, optionally pinned to a single tape.

    The plan the router lands on has to be read at the routing step: the entry point overwrites it
    with the final-plan tape at step 648, so the value still in the state at the end is always that one.
    """
    parent = load_parent_entry()
    policy = parent.Policy(ROOT)
    routed = {}

    def agent(observation, configuration=None):
        step = int(observation["step"])
        action = policy.act(observation)
        state = policy.players[int(observation["player"])]
        if forced_plan is None:
            if step == parent.ROUTE_STEP and str(step) not in routed:
                routed[str(step)] = state.plan
        else:
            state.plan = forced_plan
        return action

    from kaggle_environments import make

    environment = make("kaggriculture", configuration={"seed": int(seed)})
    environment.run([agent, opponent])
    final = state_field(environment.steps[-1][0], "observation")
    money = float((final["farms"][0] or {}).get("money") or 0.0)
    plan = next(iter(routed.values()), None)
    return environment.steps, money, plan


def census(plans, seed, log):
    per_plan = {}
    for plan in plans:
        started = time.time()
        steps, money, _ = run_episode(plan, seed)
        report = tally_turns(steps, 0)
        report["final_money"] = money
        per_plan[str(plan)] = report
        log("plan %2d  turns %6d  walking %.3f  slack crow-flies %.4f  route %.4f  "
            "away %5d stuck %5d unreachable %5d  money %9.1f  %.1fs"
            % (plan, report["worker_turns"], report["shares"]["crow_flies"]["walking_share_of_worker_turns"],
               report["shares"]["crow_flies"]["slack_share_of_worker_turns"],
               report["shares"]["route"]["slack_share_of_worker_turns"],
               report["counts"][AWAY], report["counts"][STUCK], report["counts"][UNREACHABLE],
               money, time.time() - started))
    return per_plan


def routing_sample(seeds, log):
    """Which tape the inherited router actually lands on, and how often."""
    seen = {}
    for seed in seeds:
        _, money, plan = run_episode(None, seed)
        seen[str(plan)] = seen.get(str(plan), 0) + 1
        log("routing seed %d -> plan %s (money %.1f)" % (seed, plan, money))
    return seen


def decide(per_plan, routing):
    """Apply the preregistered bar: pooled, and again inside the two most-selected plans."""
    total_turns = sum(row["worker_turns"] for row in per_plan.values())
    total_slack = sum(row["counts"][AWAY] + row["counts"][STUCK] + row["counts"][UNREACHABLE]
                      for row in per_plan.values())
    pooled = total_slack / total_turns if total_turns else 0.0
    most_selected = [plan for plan, _ in sorted(routing.items(), key=lambda item: -item[1])[:2]]
    named = most_selected or ["0"]
    per_named = {plan: per_plan[plan]["shares"]["crow_flies"]["slack_share_of_worker_turns"]
                 for plan in named if plan in per_plan}
    funded = bool(pooled >= FUNDING_BAR and per_named
                  and all(value >= FUNDING_BAR for value in per_named.values()))
    return {"pooled_slack_share": round(pooled, 4), "funding_bar": FUNDING_BAR,
            "most_selected_plans": named, "slack_share_in_most_selected": per_named,
            "funded": funded}


class Frame:
    """Minimal stand-in for the engine's per-seat state object."""

    def __init__(self, observation, action):
        self.observation = observation
        self.action = action


def _fixture_observation(positions):
    tiles = [[None for _ in range(6)] for _ in range(6)]
    tiles[3][3] = "LOCKED"
    return {"farms": [{"farmer": list(positions[0]), "hands": [list(p) for p in positions[1:]],
                       "tiles": tiles}],
            "player": 0, "private": {}, "market": {"prices": {}}, "town": {"unlocked_shops": []}}


def _fixture_steps():
    """A hand-built episode: two jobs at (3,0), with an inserted detour, a blocked step, a second
    worker that idles while it has a job ahead, and a job whose tile is behind locked ground."""
    frames = [
        (["WEST"], [(4, 0)], [(3, 0)]),         # progress toward job one
        (["WATER"], [(3, 0)], [(3, 0)]),        # job one lands on the worker's own tile
        (["NORTH"], [(3, 0)], [(3, 1)]),        # planted detour away from job two
        (["SOUTH"], [(3, 1)], [(3, 0)]),        # and the walk back
        (["EAST"], [(3, 0)], [(3, 0)]),         # blocked: no movement at all
        (["WATER"], [(3, 0)], [(3, 0)]),        # job two
        (["PASS"], [(3, 0)], [(3, 0)]),         # idle with nothing left to do
    ]
    steps = [[Frame(_fixture_observation(frames[0][1]), None)]]
    for action, before, after in frames:
        steps.append([Frame(_fixture_observation(after),
                            {"farmer": action, "hands": [], "market": []})])
    return steps


def self_test():
    checks = []

    def record(name, passed):
        checks.append((name, bool(passed)))

    record("a direct approach is progress",
           classify_worker_turn((4, 0), (3, 0), (2, 0), [[None]]) [0] == PROGRESS)
    record("a step away from the job is slack",
           classify_worker_turn((3, 0), (3, 1), (2, 0), [[None]])[0] == AWAY)
    record("a step that does not move is slack",
           classify_worker_turn((3, 0), (3, 0), (2, 0), [[None]])[0] == STUCK)
    report = tally_turns(_fixture_steps(), 0)
    record("fixture sees two work turns", report["counts"]["work"] == 2)
    record("fixture catches the planted detour", report["counts"][AWAY] == 1)
    record("fixture calls a blocked move slack", report["counts"][STUCK] == 1)
    record("the idle turn after the last job is not counted as slack",
           report["counts"][IDLE_WITHOUT_JOB] == 1)
    record("every worker turn is counted exactly once",
           sum(report["counts"].values()) == report["worker_turns"] == 7)
    record("the detour shows up in the slack share",
           abs(report["shares"]["crow_flies"]["slack_share_of_worker_turns"] - 2 / 7) < 1e-4)
    walled = [[None, None, None], ["LOCKED", "LOCKED", None], [None, None, None]]
    record("a locked target is unreachable", steps_to_job(walled, (0, 0), (1, 1)) is None)
    record("going round a wall costs the extra steps",
           steps_to_job(walled, (0, 0), (2, 2)) == 4)
    record("crow-flies can be blind to a wall it cannot see",
           manhattan((0, 0), (1, 1)) == 2 and steps_to_job(walled, (0, 0), (1, 1)) is None)
    ring = [[None] * 5 for _ in range(5)]
    for x in range(5):
        ring[2][x] = "LOCKED"
    ring[2][2] = None
    record("a wall with one gap is walked through the gap",
           steps_to_job(ring, (1, 1), (1, 3)) == 4)
    record("a sealed job tile is unreachable even while the step is crow-flies progress",
           classify_worker_turn((0, 0), (1, 0), (1, 1), walled) == (PROGRESS, UNREACHABLE))
    record("walking toward the gap is progress on both measures",
           classify_worker_turn((0, 1), (1, 1), (3, 3), ring) == (PROGRESS, PROGRESS))
    ok = sum(1 for _, passed in checks if passed)
    for name, passed in checks:
        print(("pass " if passed else "FAIL ") + name)
    print("%d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--plans", default=",".join(str(i) for i in range(13)))
    parser.add_argument("--seed", type=int, default=REFERENCE_SEED)
    parser.add_argument("--routing-seeds", type=int, default=len(ROUTING_SAMPLE_SEEDS))
    parser.add_argument("--out", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "tape_sequence_executor_20260919",
        "p0_walking_census.json"))
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    def log(message):
        print(message, flush=True)

    import kaggle_environments.envs.kaggriculture.kaggriculture as engine

    plans = [int(item) for item in args.plans.split(",")]
    started = time.time()
    per_plan = census(plans, args.seed, log)
    routing = routing_sample(ROUTING_SAMPLE_SEEDS[:args.routing_seeds], log)
    verdict = decide(per_plan, routing)
    record = {
        "schema_version": 1,
        "kind": "p0_walking_census",
        "card": CARD,
        "prereg": "src/agent/experiments/prereg/tape_sequence_executor_20260919.json",
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "engine_source": engine.__file__,
        "engine_source_sha256": digest(engine.__file__),
        "tape_file_sha256": digest(os.path.join(ROOT, "actions.json")),
        "reference_seed": args.seed,
        "reference_seed_provenance": "reused cluster id from CARD-TAPE-COMPILER-LAYER-20260919; stated "
                                     "because a reused seed is not an independent sample",
        "routing_sample_seeds": list(ROUTING_SAMPLE_SEEDS[:args.routing_seeds]),
        "definitions": {
            "worker_turn": "one slot (farmer or hand) at one decision step of one episode",
            "job_tile": "the tile that worker stands on when it issues its next non-walking, non-PASS "
                        "verb, read from the observation before that verb",
            "slack": "a walking turn whose crow-flies distance to that tile does not strictly fall; a "
                     "turn that does not move at all, and a turn whose tile is not standable, count too",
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
