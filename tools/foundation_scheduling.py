#!/usr/bin/env python3
"""SCHEDULING-ORACLE-001. Exact tiny-farm oracles. Not imported by policy."""
from __future__ import annotations

import argparse
import heapq
import itertools
import os
import sys
import time
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.routing import assign  # noqa: E402
from tools.foundation_common import Heartbeat, append_jsonl, load_jsonl, require_engine, write_json  # noqa: E402

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "foundation", "scheduling",
)
DIRS = ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 0))


def in_bounds(x, y, w, h):
    return 0 <= x < w and 0 <= y < h


def bfs_path(start, goal, blocked, w, h):
    if start == goal:
        return 0
    q = deque([(start[0], start[1], 0)])
    seen = {start}
    while q:
        x, y, d = q.popleft()
        for dx, dy in DIRS[:4]:
            nx, ny = x + dx, y + dy
            if not in_bounds(nx, ny, w, h) or (nx, ny) in blocked or (nx, ny) in seen:
                continue
            if (nx, ny) == goal:
                return d + 1
            seen.add((nx, ny))
            q.append((nx, ny, d + 1))
    return None


def astar_path(start, goal, blocked, w, h):
    if start == goal:
        return 0
    def hmn(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
    heap = [(hmn(start, goal), 0, start)]
    best = {start: 0}
    while heap:
        _, g, cur = heapq.heappop(heap)
        if cur == goal:
            return g
        if g != best.get(cur):
            continue
        x, y = cur
        for dx, dy in DIRS[:4]:
            nxt = (x + dx, y + dy)
            if not in_bounds(nxt[0], nxt[1], w, h) or nxt in blocked:
                continue
            ng = g + 1
            if ng < best.get(nxt, 10 ** 9):
                best[nxt] = ng
                heapq.heappush(heap, (ng + hmn(nxt, goal), ng, nxt))
    return None


def greedy_assign(units, tasks):
    used = set()
    cost = 0
    missed = 0
    for ui, pos in enumerate(units):
        best = None
        for ti, task in enumerate(tasks):
            if ti in used:
                continue
            c = abs(pos[0] - task["target"][0]) + abs(pos[1] - task["target"][1])
            if best is None or c < best[0]:
                best = (c, ti)
        if best is None:
            missed += 1
        else:
            used.add(best[1])
            cost += best[0]
    missed += len(tasks) - len(used)
    return {"cost": cost, "missed": missed, "kind": "greedy"}


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def hungarian_assign(units, tasks):
    mapping = assign(units, tasks, mode="hungarian")
    cost = 0
    missed = 0
    used = set()
    for ui, ti in enumerate(mapping):
        if ti is None or ti < 0 or ti >= len(tasks):
            missed += 1
            continue
        used.add(ti)
        cost += manhattan(units[ui], tasks[ti]["target"])
    missed += sum(1 for i in range(len(tasks)) if i not in used)
    return {"cost": cost, "missed": missed, "kind": "hungarian", "mapping": list(mapping)}


def exact_assign(units, tasks):
    n = len(units)
    m = len(tasks)
    if n == 0:
        return {"cost": 0, "missed": m, "kind": "exact"}
    best = None
    k = min(n, m)
    for chosen in itertools.permutations(range(m), k):
        for unit_perm in itertools.permutations(range(n), k):
            cost = 0
            missed = 0
            for ui, ti in zip(unit_perm, chosen):
                task = tasks[ti]
                c = manhattan(units[ui], task["target"])
                cost += c
                if task.get("deadline") is not None and c > task["deadline"]:
                    missed += 1
            missed += m - k
            rec = {"cost": cost, "missed": missed, "kind": "exact"}
            if best is None or (missed, cost) < (best["missed"], best["cost"]):
                best = rec
    return best or {"cost": 10 ** 9, "missed": m, "kind": "exact"}


def chain_path_cost(start, waypoints, blocked, w, h):
    total = 0
    cur = start
    for wp in waypoints:
        d = bfs_path(cur, tuple(wp), blocked, w, h)
        if d is None:
            return None
        total += d
        cur = tuple(wp)
    return total


def mission_aware(units, tasks, prev=None):
    prev = prev or [None] * len(units)
    mapping = list(prev)
    claimed = {t for t in mapping if t is not None}
    for ui, pos in enumerate(units):
        if mapping[ui] is not None and mapping[ui] < len(tasks):
            continue
        best = None
        for ti, task in enumerate(tasks):
            if ti in claimed:
                continue
            c = abs(pos[0] - task["target"][0]) + abs(pos[1] - task["target"][1]) + 10 * int(task.get("rank", 0) or 0)
            if best is None or c < best[0]:
                best = (c, ti)
        if best is not None:
            mapping[ui] = best[1]
            claimed.add(best[1])
    cost = 0
    missed = 0
    used = set()
    for ui, ti in enumerate(mapping):
        if ti is None or ti >= len(tasks):
            missed += 1
            continue
        used.add(ti)
        cost += abs(units[ui][0] - tasks[ti]["target"][0]) + abs(units[ui][1] - tasks[ti]["target"][1])
    missed += len(tasks) - len(used)
    return {"cost": cost, "missed": missed, "kind": "mission_aware"}


def scenario_unit_to_single_task():
    return {"name": "unit_to_single_task", "w": 5, "h": 5, "blocked": set(),
            "units": [(0, 0)], "tasks": [{"target": (4, 4), "rank": 0}]}


def scenario_multi_unit_same_task():
    return {"name": "multi_unit_same_task", "w": 5, "h": 5, "blocked": set(),
            "units": [(0, 0), (4, 0)], "tasks": [{"target": (2, 2), "rank": 0}]}


def scenario_obstacle():
    blocked = {(1, 0), (1, 1), (1, 2)}
    return {"name": "obstacle_shortest_path", "w": 5, "h": 5, "blocked": blocked,
            "units": [(0, 0)], "tasks": [{"target": (2, 0), "rank": 0}]}


def scenario_deadline():
    return {"name": "water_harvest_deadline", "w": 4, "h": 4, "blocked": set(),
            "units": [(0, 0)], "tasks": [{"target": (3, 3), "rank": 0, "deadline": 4}]}


def scenario_pickup_place():
    return {"name": "pickup_move_place", "w": 4, "h": 4, "blocked": set(),
            "units": [(0, 0)], "tasks": [
                {"target": (0, 3), "rank": 0, "kind": "pickup"},
                {"target": (3, 3), "rank": 1, "kind": "place"},
            ]}


def scenario_harvest_sell():
    return {"name": "harvest_drop_sell", "w": 4, "h": 4, "blocked": set(),
            "units": [(1, 1)], "tasks": [
                {"target": (1, 2), "rank": 0, "kind": "harvest"},
                {"target": (2, 2), "rank": 1, "kind": "drop"},
                {"target": (2, 1), "rank": 2, "kind": "sell"},
            ]}


def scenario_feed():
    return {"name": "feed_requires_resource", "w": 4, "h": 4, "blocked": set(),
            "units": [(0, 0)], "tasks": [
                {"target": (0, 1), "rank": 0, "kind": "pickup_wheat"},
                {"target": (3, 3), "rank": 1, "kind": "feed"},
            ]}


def scenario_invalidation():
    return {"name": "target_invalidation", "w": 4, "h": 4, "blocked": {(3, 3)},
            "units": [(0, 0)], "tasks": [{"target": (3, 3), "rank": 0}]}


def scenario_preempt():
    return {"name": "mission_preempt", "w": 5, "h": 5, "blocked": set(),
            "units": [(0, 0)], "tasks": [
                {"target": (4, 4), "rank": 2},
                {"target": (0, 1), "rank": 0},
            ]}


def scenario_shed():
    return {"name": "shed_entry_congestion", "w": 5, "h": 5, "blocked": set(),
            "units": [(4, 0), (4, 1), (3, 0)],
            "tasks": [{"target": (4, 4), "rank": 0} for _ in range(3)]}


HAND = [
    scenario_unit_to_single_task, scenario_multi_unit_same_task, scenario_obstacle,
    scenario_deadline, scenario_pickup_place, scenario_harvest_sell, scenario_feed,
    scenario_invalidation, scenario_preempt, scenario_shed,
]


def evaluate_instance(inst):
    w, h = inst["w"], inst["h"]
    blocked = inst["blocked"]
    units, tasks = inst["units"], inst["tasks"]
    path_costs = []
    illegal = 0
    for task in tasks:
        d_bfs = bfs_path(units[0], tuple(task["target"]), blocked, w, h)
        d_a = astar_path(units[0], tuple(task["target"]), blocked, w, h)
        if d_bfs != d_a:
            illegal += 1
        path_costs.append(d_bfs)
    exact = exact_assign(units, tasks)
    greedy = greedy_assign(units, tasks)
    hung = hungarian_assign(units, tasks)
    miss = mission_aware(units, tasks)
    chain = None
    if any(t.get("kind") in ("pickup", "place", "harvest", "drop", "sell", "pickup_wheat", "feed") for t in tasks):
        chain = chain_path_cost(units[0], [t["target"] for t in tasks], blocked, w, h)
    gap = None
    if exact and hung:
        gap = hung["cost"] - exact["cost"]
    return {
        "name": inst["name"],
        "n_units": len(units),
        "n_tasks": len(tasks),
        "bfs_astar_agree": illegal == 0,
        "path_unreachable": sum(1 for d in path_costs if d is None),
        "exact": exact,
        "greedy": greedy,
        "hungarian": hung,
        "mission_aware": miss,
        "chain_cost": chain,
        "optimality_gap_hungarian": gap,
        "illegal": illegal,
        "blocked": [list(p) for p in blocked],
    }


def random_instance(rng, n_units=2, n_tasks=3, w=6, h=6, n_block=3):
    blocked = set()
    while len(blocked) < n_block:
        blocked.add((rng.randrange(w), rng.randrange(h)))
    units = []
    while len(units) < n_units:
        p = (rng.randrange(w), rng.randrange(h))
        if p not in blocked and p not in units:
            units.append(p)
    tasks = []
    while len(tasks) < n_tasks:
        p = (rng.randrange(w), rng.randrange(h))
        if p not in blocked:
            tasks.append({"target": p, "rank": rng.randrange(3)})
    return {"name": "random", "w": w, "h": h, "blocked": blocked, "units": units, "tasks": tasks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--random", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=2201)
    args = ap.parse_args()
    require_engine()
    os.makedirs(RESULTS, exist_ok=True)
    jsonl = os.path.join(RESULTS, "instances.jsonl")
    status = os.path.join(RESULTS, "status.json")
    prior = load_jsonl(jsonl)
    done = {r.get("id") for r in prior}
    rows = list(prior)
    expected = len(HAND) + int(args.random)
    hb = Heartbeat(status, "SCHEDULING-ORACLE-001", expected, jsonl=jsonl)
    t0 = time.perf_counter()
    for fn in HAND:
        inst = fn()
        iid = "hand:%s" % inst["name"]
        if iid in done:
            continue
        rec = evaluate_instance(inst)
        rec["id"] = iid
        rec["family"] = "hand"
        rows.append(rec)
        done.add(iid)
        append_jsonl(jsonl, rec)
        hb.tick(len(rows), last=iid)
    import random
    rng = random.Random(int(args.seed))
    for i in range(int(args.random)):
        iid = "rand:%s:%s" % (args.seed, i)
        if iid in done:
            continue
        inst = random_instance(rng)
        rec = evaluate_instance(inst)
        rec["id"] = iid
        rec["family"] = "random"
        rows.append(rec)
        done.add(iid)
        append_jsonl(jsonl, rec)
        if i % 200 == 0:
            hb.tick(len(rows), last=iid)
    gaps = [r.get("optimality_gap_hungarian") for r in rows if r.get("optimality_gap_hungarian") is not None]
    fail = [r for r in rows if (r.get("optimality_gap_hungarian") or 0) > 0]
    bfs_fail = [r for r in rows if not r.get("bfs_astar_agree")]
    payload = {
        "experiment_id": "SCHEDULING-ORACLE-001",
        "n": len(rows),
        "hungarian_gap_mean": (sum(gaps) / len(gaps)) if gaps else 0,
        "n_positive_gap": len(fail),
        "bfs_astar_mismatch": len(bfs_fail),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "common_failures": {
            "hungarian_suboptimal": len(fail),
            "unreachable_target": sum(1 for r in rows if r.get("path_unreachable")),
        },
        "wired_to_production": False,
    }
    write_json(os.path.join(RESULTS, "summary.json"), payload)
    hb.tick(len(rows), state="complete")
    print("wrote scheduling n=%d gap_mean=%s" % (len(rows), payload["hungarian_gap_mean"]))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
