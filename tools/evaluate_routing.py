"""Offline greedy-vs-min-cost assignment study on public replay states."""
import argparse
import json
import math
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import CROPS  # noqa: E402
from tools.replay_io import find_episode_file  # noqa: E402


EPISODES = (91537595, 91542164, 91600096, 91603791, 91614855, 91620377)
SHED_ACCESS = {(4, 4), (5, 4), (4, 5), (5, 5)}


def _source(replay_dir, episode_id):
    return find_episode_file(replay_dir, episode_id)


def _tasks(farm, day):
    result = []
    for y, row in enumerate(farm.get("tiles", ())):
        for x, tile in enumerate(row):
            if tile is None:
                if (x, y) not in SHED_ACCESS:
                    result.append(((x, y), 3, "free"))
                continue
            if tile == "LOCKED" or not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "WEED":
                if (x, y) not in SHED_ACCESS:
                    result.append(((x, y), 4, "weed"))
                continue
            if kind == "PLANT":
                crop = CROPS.get(tile.get("crop"), {})
                age = day - int(tile.get("planted_day", day))
                if (tile.get("yield_units", 0) > 0
                        and age >= int(crop.get("first_yield_day", 0))):
                    result.append(((x, y), 1, "harvest"))
                elif tile.get("consecutive_unwatered", 0) >= 1:
                    result.append(((x, y), 0, "dying"))
                elif not tile.get("watered_today", False):
                    result.append(((x, y), 2, "water"))
                continue
            if tile.get("animal"):
                if tile.get("yield_units", 0) > 0:
                    result.append(((x, y), 0, "animal_harvest"))
                elif not tile.get("fed_today", False):
                    rank = 0 if tile.get("consecutive_unfed", 0) >= 1 else 2
                    result.append(((x, y), rank, "feed"))
                elif not tile.get("cared_today", False):
                    result.append(((x, y), 2, "care"))
                elif tile.get("fertilizer_available", False):
                    result.append(((x, y), 3, "fertilizer"))
    return result


def _cost(pos, task):
    (x, y), rank, _kind = task
    distance = abs(pos[0] - x) + abs(pos[1] - y)
    return rank * 1000 + distance


def greedy_assignment(units, tasks):
    available = set(range(len(tasks)))
    result = []
    for pos in units:
        if not available:
            result.append(None)
            continue
        chosen = min(available, key=lambda idx: _cost(pos, tasks[idx]))
        available.remove(chosen)
        result.append(chosen)
    return result


def hungarian_assignment(units, tasks):
    """Rectangular Hungarian algorithm; deterministic O(U^2*T)."""
    n = len(units)
    real = len(tasks)
    padded = list(tasks)
    while len(padded) < n:
        padded.append(((0, 0), 9, "pass"))
    m = len(padded)
    u = [0] * (n + 1)
    v = [0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [math.inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = math.inf
            j1 = 0
            for j in range(1, m + 1):
                if used[j]:
                    continue
                cur = _cost(units[i0 - 1], padded[j - 1]) - u[i0] - v[j]
                if cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if minv[j] < delta:
                    delta = minv[j]
                    j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    assigned = [None] * n
    for j in range(1, m + 1):
        if p[j] and j - 1 < real:
            assigned[p[j] - 1] = j - 1
    return assigned


def _metrics(units, tasks, assignment):
    cost = distance = priority = 0
    assigned = 0
    for pos, task_idx in zip(units, assignment):
        if task_idx is None:
            continue
        task = tasks[task_idx]
        assigned += 1
        cost += _cost(pos, task)
        distance += abs(pos[0] - task[0][0]) + abs(pos[1] - task[0][1])
        priority += task[1]
    return {"cost": cost, "distance": distance,
            "priority": priority, "assigned": assigned}


def percentile(values, q):
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(math.ceil(q * len(ordered))) - 1)]


def evaluate(replay_dir, stride):
    rows = []
    latencies = []
    for episode_id in EPISODES:
        with open(_source(replay_dir, episode_id), encoding="utf-8") as handle:
            replay = json.load(handle)
        for step_index in range(0, len(replay["steps"]), max(1, stride)):
            for seat in (0, 1):
                observation = replay["steps"][step_index][seat]["observation"]
                farm = observation["farms"][seat]
                units = [tuple(farm["farmer"])] + [tuple(p) for p in farm.get("hands", ())]
                tasks = _tasks(farm, observation.get("day", 0))
                if not units or not tasks:
                    continue
                greedy = greedy_assignment(units, tasks)
                started = time.perf_counter_ns()
                optimal = hungarian_assignment(units, tasks)
                latency_ms = (time.perf_counter_ns() - started) / 1_000_000
                latencies.append(latency_ms)
                gm = _metrics(units, tasks, greedy)
                om = _metrics(units, tasks, optimal)
                rows.append({
                    "episode_id": episode_id, "step": step_index, "seat": seat,
                    "units": len(units), "tasks": len(tasks),
                    "greedy_cost": gm["cost"], "optimal_cost": om["cost"],
                    "greedy_distance": gm["distance"],
                    "optimal_distance": om["distance"],
                    "greedy_priority": gm["priority"],
                    "optimal_priority": om["priority"],
                    "latency_ms": latency_ms,
                })
    improved = [row for row in rows if row["optimal_cost"] < row["greedy_cost"]]
    return {
        "schema_version": 1, "method": "Hungarian min-cost assignment",
        "state_source": "six completed high-quality public replays",
        "stride": stride, "snapshot_count": len(rows),
        "improved_fraction": len(improved) / len(rows) if rows else 0,
        "mean_cost_reduction": statistics.fmean(
            row["greedy_cost"] - row["optimal_cost"] for row in rows
        ) if rows else 0,
        "mean_distance_reduction": statistics.fmean(
            row["greedy_distance"] - row["optimal_distance"] for row in rows
        ) if rows else 0,
        "p95_latency_ms": percentile(latencies, 0.95),
        "p99_latency_ms": percentile(latencies, 0.99),
        "max_latency_ms": max(latencies, default=0),
        "promotion_status": "kernel-only; live reward ablation required",
        "limitation": (
            "Task extraction uses public tile urgency and ignores private backpack "
            "compatibility. This can establish assignment potential, not reward uplift."
        ),
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay-dir", default="replay")
    parser.add_argument("--stride", type=int, default=12)
    parser.add_argument("--output", default="src/agent/experiments/results/routing_matching.json")
    parser.add_argument("--include-rows", action="store_true")
    args = parser.parse_args()
    report = evaluate(args.replay_dir, args.stride)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    stored = report if args.include_rows else {k: v for k, v in report.items() if k != "rows"}
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(stored, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))


if __name__ == "__main__":
    main()
