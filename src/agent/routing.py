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
            + int(task.get("bias", 0))
            + abs(position[0] - tx) + abs(position[1] - ty))


def unit_home_quadrant(unit_index, unlocked_quadrants):
    """Stable cross-turn home quadrant for a unit INDEX.

    Unit indices are STABLE across turns (the farmer is always 0; hired hands
    keep their positions in ``farm['hands']``), so keying the home zone on the
    index -- rather than on the transient unit position -- is what makes a unit
    *stay* in its quadrant from one turn to the next.  Round-robin over the
    currently unlocked quadrants means the mapping only shifts when a new
    quadrant is bought (a one-off realignment), never from frame-to-frame
    jitter.  On a single unlocked quadrant (NW) every unit is homed NW, so the
    zone penalty below can never fire and ``zone`` mode is byte-identical to
    ``hungarian`` -- the production cap1 path is therefore untouched.
    """
    quads = unlocked_quadrants or ["NW"]
    return quads[unit_index % len(quads)]


def zone_task_cost(unit_index, position, task, home_quadrants, quadrant_of,
                   zone_penalty, shed_penalty):
    """Assignment cost with cross-turn quadrant zoning + shed-entry affinity.

    Same urgency ranking as ``task_cost`` (so a dying tile still outranks any
    travel saving -- zoning can never let a crop die for a shorter walk), plus:

      * ZONE PENALTY: tasks outside the unit's home quadrant cost extra.  This
        is what keeps each hand working inside its own quadrant across turns
        instead of crisscrossing the board toward the nearest tile, which is
        the move_share leak ROUTE-ZONE-001 targets.
      * SHED AFFINITY: the four shed-access tiles sit one-per-quadrant at the
        inner corners.  A shed pickup task is discounted for the unit homed in
        THAT corner's quadrant, so each quadrant ferries its own wheat /
        fertilizer / animal load rather than N hands detouring through the
        centre every morning.
    """
    compatible = task.get("compatible")
    if compatible is not None and unit_index not in compatible:
        return INCOMPATIBLE_COST
    tx, ty = task["target"]
    base = (int(task.get("rank", 0)) * PRIORITY_SCALE
            + int(task.get("bias", 0))
            + abs(position[0] - tx) + abs(position[1] - ty))
    tq = quadrant_of(tx, ty)
    hq = home_quadrants[unit_index]
    if tq != hq:
        base += zone_penalty
    kind = task.get("kind", "")
    if kind.startswith("pickup") and tq == hq:
        # local ferrier for this quadrant's shed corner
        base -= shed_penalty
    return base


def zone_assignment(units, tasks, home_quadrants, quadrant_of,
                    zone_penalty=6, shed_penalty=4):
    """Minimum-cost assignment under the zone cost (see ``zone_task_cost``)."""
    def cost_fn(i, j):
        return zone_task_cost(i, units[i], tasks[j], home_quadrants,
                              quadrant_of, zone_penalty, shed_penalty)
    return hungarian_assignment(units, tasks, cost_fn=cost_fn)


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


def hungarian_assignment(units, tasks, cost_fn=None):
    """Minimum-cost assignment with explicit PASS columns, O(U^2*(T+U)).

    ``cost_fn(i, j)`` overrides the default ``task_cost`` (used by the zone
    routing mode to fold in quadrant / shed-affinity penalties).
    """
    n = len(units)
    if n == 0:
        return []
    real = len(tasks)
    m = real + n

    def cost(i, j):
        if j >= real:
            return PASS_COST
        if cost_fn is not None:
            return cost_fn(i, j)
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


def assign(units, tasks, mode, zone_params=None):
    if mode == "hungarian":
        return hungarian_assignment(units, tasks)
    if mode == "zone":
        if zone_params is None:
            return hungarian_assignment(units, tasks)
        return zone_assignment(units, tasks, **zone_params)
    return greedy_assignment(units, tasks)
