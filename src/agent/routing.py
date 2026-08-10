"""Small deterministic assignment kernels for the live unit scheduler.

Tasks are extracted by ``scheduler_turn`` because it owns game semantics.  This
module only solves the rectangular assignment problem while respecting each
task's compatible-unit set.  Keeping the kernel generic lets offline A/B tools
exercise the exact code shipped in the submission.
"""
import math


INCOMPATIBLE_COST = 1_000_000
PASS_COST = 100_000
PRIORITY_SCALE = 1_000


def task_cost(unit_index, position, task):
    compatible = task.get("compatible")
    if compatible is not None and unit_index not in compatible:
        return INCOMPATIBLE_COST
    tx, ty = task["target"]
    return (int(task.get("rank", 0)) * PRIORITY_SCALE
            + abs(position[0] - tx) + abs(position[1] - ty))


def greedy_assignment(units, tasks):
    """Sequential constrained nearest-task baseline."""
    available = set(range(len(tasks)))
    assigned = []
    for unit_index, position in enumerate(units):
        compatible = [index for index in available
                      if task_cost(unit_index, position, tasks[index]) < INCOMPATIBLE_COST]
        if not compatible:
            assigned.append(None)
            continue
        chosen = min(compatible, key=lambda index: (
            task_cost(unit_index, position, tasks[index]), index,
        ))
        available.remove(chosen)
        assigned.append(chosen)
    return assigned


def hungarian_assignment(units, tasks):
    """Minimum-cost assignment with explicit PASS columns, O(U^2*(T+U))."""
    n = len(units)
    if n == 0:
        return []
    real = len(tasks)
    m = real + n

    def cost(i, j):
        if j >= real:
            return PASS_COST
        return task_cost(i, units[i], tasks[j])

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
                cur = cost(i0 - 1, j - 1) - u[i0] - v[j]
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
            unit_index = p[j] - 1
            if cost(unit_index, j - 1) < INCOMPATIBLE_COST:
                assigned[unit_index] = j - 1
    return assigned


def assign(units, tasks, mode):
    if mode == "hungarian":
        return hungarian_assignment(units, tasks)
    return greedy_assignment(units, tasks)
