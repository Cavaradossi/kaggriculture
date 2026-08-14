"""Time-expanded successive shortest path for same-day farm tasks (default OFF).

Units and remaining hours form a time-expanded supply network. Tasks are demand
nodes with release, deadline, duration, Manhattan travel, value and failure cost.
Precedence is encoded as edges that open a successor only after its predecessor
could finish. The solver is successive shortest path on the residual graph
(Johnson potentials). Timeout / infeasible / exception returns None so the
caller keeps Hungarian. No sklearn, no third-party graph library.
"""
import hashlib
import heapq
import time

from src.agent.strategy import is_enabled, params as layer_params, L_DEADLINE_SCHEDULER_V2

_MODEL_HASH = None
_LAST_STATS = {
    "nodes": 0, "edges": 0, "augmentations": 0,
    "fallback": "layer_off", "elapsed_ms": 0.0, "model_hash": None,
}

KIND_DURATION = {
    "water": 1, "feed": 1, "care": 1, "harvest": 1, "animal_harvest": 1,
    "pickup": 1, "drop": 1, "plant": 1, "weed": 1, "fertilize": 1, "place": 1,
}


def model_hash():
    global _MODEL_HASH
    if _MODEL_HASH is None:
        with open(__file__, "rb") as fh:
            _MODEL_HASH = hashlib.sha256(fh.read()).hexdigest()
    return _MODEL_HASH


def reload_model():
    global _MODEL_HASH
    _MODEL_HASH = None
    return model_hash()


def last_stats():
    return dict(_LAST_STATS)


def _manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def annotate_tasks(tasks, state=None):
    """Attach release, deadline, duration, value, fail_cost, pred index."""
    hour = int(getattr(state, "hour", 0) or 0) if state is not None else 0
    hours_left = max(1, 24 - hour)
    out = []
    by_tile = {}
    for idx, task in enumerate(tasks or []):
        item = dict(task)
        kind = str(item.get("kind") or "")
        target = tuple(item.get("target") or (0, 0))
        rank = int(item.get("rank", 9) or 9)
        duration = KIND_DURATION.get(kind, 1)
        release = 0
        deadline = hours_left
        value = max(1, 12 - rank) * 100
        fail = (12 - min(rank, 11)) * 80
        tile = None
        if state is not None and hasattr(state, "tile"):
            try:
                tile = state.tile(*target)
            except Exception:
                tile = None
        if kind == "water":
            unwatered = 0
            if isinstance(tile, dict):
                unwatered = int(tile.get("consecutive_unwatered", 0) or 0)
            deadline = 2 if unwatered >= 1 else hours_left
            fail = 400 if unwatered >= 1 else 80
        elif kind == "feed":
            unfed = 0
            if isinstance(tile, dict):
                unfed = int(tile.get("consecutive_unfed", 0) or 0)
            deadline = 2 if unfed >= 1 else hours_left
            fail = 500 if unfed >= 1 else 90
        elif kind == "care":
            deadline = hours_left
            fail = 120
        elif kind in ("harvest", "animal_harvest"):
            deadline = hours_left
            value = 220
        elif kind == "plant":
            deadline = max(1, hours_left // 2)
            value = 90
        elif kind in ("pickup", "drop"):
            deadline = hours_left
            value = 70
        item["release"] = int(item.get("release", release))
        item["deadline"] = int(item.get("deadline", deadline))
        item["duration"] = int(item.get("duration", duration))
        item["value"] = int(item.get("value", value))
        item["fail_cost"] = int(item.get("fail_cost", fail))
        item["pred"] = item.get("pred")
        item["_idx"] = idx
        item["_target"] = target
        out.append(item)
        by_tile.setdefault((target, kind), []).append(len(out) - 1)

    # Precedence: PLANT -> same-tile WATER; WHEAT harvest -> FEED -> CARE;
    # HARVEST -> pickup/drop (transport). Encoded as pred indices.
    for item in out:
        target = item["_target"]
        kind = item.get("kind")
        if kind == "water":
            for other in out:
                if other.get("kind") == "plant" and other["_target"] == target:
                    item["pred"] = other["_idx"]
        if kind == "feed":
            for other in out:
                if other.get("kind") in ("harvest",) and other["_target"] != target:
                    # wheat harvest anywhere can precede feed (crop->feed chain)
                    if other.get("crop") == "WHEAT" or other.get("kind") == "harvest":
                        pass
            # tighter: if a harvest wheat task exists, feed waits on first harvest
            wheat_h = [o["_idx"] for o in out
                       if o.get("kind") == "harvest" and o.get("crop") == "WHEAT"]
            if wheat_h:
                item["pred"] = wheat_h[0]
        if kind == "care":
            feeds = [o["_idx"] for o in out if o.get("kind") == "feed"
                     and o["_target"] == target]
            if feeds:
                item["pred"] = feeds[0]
        if kind in ("pickup", "drop"):
            harvests = [o["_idx"] for o in out
                        if o.get("kind") in ("harvest", "animal_harvest")]
            if harvests:
                item["pred"] = harvests[0]
    return out


class _SSP:
    """Successive shortest path with potentials. Capacities are 0/1."""

    def __init__(self):
        self.n = 0
        self.g = []
        self.cost = []
        self.cap = []
        self.to = []
        self.adj = []

    def add_node(self):
        idx = self.n
        self.n += 1
        self.adj.append([])
        return idx

    def add_edge(self, u, v, capacity, cost):
        # forward
        self.to.append(v)
        self.cap.append(capacity)
        self.cost.append(cost)
        self.adj[u].append(len(self.to) - 1)
        # residual
        self.to.append(u)
        self.cap.append(0)
        self.cost.append(-cost)
        self.adj[v].append(len(self.to) - 1)

    def min_cost_flow(self, source, sink, maxf, max_aug=64, t_deadline=None):
        n = self.n
        pot = [0] * n
        flow = 0
        cost = 0
        augs = 0
        parent_edge = [-1] * n
        while flow < maxf and augs < max_aug:
            if t_deadline is not None and time.perf_counter() > t_deadline:
                return flow, cost, augs, "timeout"
            dist = [10 ** 15] * n
            dist[source] = 0
            heap = [(0, source)]
            parent_edge = [-1] * n
            while heap:
                d, u = heapq.heappop(heap)
                if d != dist[u]:
                    continue
                for ei in self.adj[u]:
                    if self.cap[ei] <= 0:
                        continue
                    v = self.to[ei]
                    nd = d + self.cost[ei] + pot[u] - pot[v]
                    if nd < dist[v]:
                        dist[v] = nd
                        parent_edge[v] = ei
                        heapq.heappush(heap, (nd, v))
            if dist[sink] >= 10 ** 14:
                break
            for i in range(n):
                if dist[i] < 10 ** 14:
                    pot[i] += dist[i]
            add = maxf - flow
            v = sink
            while v != source:
                ei = parent_edge[v]
                add = min(add, self.cap[ei])
                v = self.to[ei ^ 1]
            v = sink
            while v != source:
                ei = parent_edge[v]
                self.cap[ei] -= add
                self.cap[ei ^ 1] += add
                cost += add * self.cost[ei]
                v = self.to[ei ^ 1]
            flow += add
            augs += 1
        return flow, cost, augs, "ok"


def solve(units, tasks, state=None, timeout_ms=8, max_nodes=4000, max_augmentations=64):
    t0 = time.perf_counter()
    deadline = t0 + max(0.001, timeout_ms / 1000.0)
    hour = int(getattr(state, "hour", 0) or 0) if state is not None else 0
    hours_left = max(1, min(24, 24 - hour))
    # Keep the graph small enough for the turn budget.
    horizon = min(hours_left, 8)
    units = list(units or [])
    annotated = annotate_tasks(tasks, state)
    if len(annotated) > 24:
        annotated = sorted(
            annotated,
            key=lambda t: (t["deadline"], -t["fail_cost"], t.get("rank", 9)),
        )[:24]
    n_u = len(units)
    n_t = len(annotated)
    if n_u == 0 or n_t == 0:
        return [None] * n_u, {
            "nodes": 0, "edges": 0, "augmentations": 0,
            "fallback": "empty", "elapsed_ms": 0.0, "model_hash": model_hash(),
        }

    ssp = _SSP()
    source = ssp.add_node()
    sink = ssp.add_node()
    # unit-time nodes
    ut = [[ssp.add_node() for _ in range(horizon)] for _ in range(n_u)]
    task_nodes = [ssp.add_node() for _ in range(n_t)]
    if ssp.n > max_nodes:
        return None, {
            "nodes": ssp.n, "edges": 0, "augmentations": 0,
            "fallback": "too_large", "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
            "model_hash": model_hash(),
        }

    edges = 0
    for i in range(n_u):
        ssp.add_edge(source, ut[i][0], 1, 0)
        edges += 1
        for t in range(horizon - 1):
            ssp.add_edge(ut[i][t], ut[i][t + 1], 1, 0)  # wait
            edges += 1
    pred_of = {item["_idx"]: item.get("pred") for item in annotated}
    idx_map = {item["_idx"]: k for k, item in enumerate(annotated)}

    for i, pos in enumerate(units):
        pos = tuple(pos)
        for k, item in enumerate(annotated):
            compatible = item.get("compatible")
            if compatible is not None and i not in compatible:
                continue
            travel = _manhattan(pos, item["_target"])
            dur = max(1, item["duration"] + (1 if travel else 0))
            for t in range(horizon):
                if t < item["release"]:
                    continue
                finish = t + dur
                if finish > horizon:
                    continue
                pred = pred_of.get(item["_idx"])
                if pred is not None and pred in idx_map:
                    # successor cannot start at t=0; require t >= 1
                    if t < 1:
                        continue
                late = max(0, finish - item["deadline"])
                cost = travel * 3 + dur * 2 + late * 50 - item["value"] + item["fail_cost"] * late
                # shift to keep costs moderate
                ssp.add_edge(ut[i][t], task_nodes[k], 1, int(cost))
                edges += 1
    for k in range(n_t):
        ssp.add_edge(task_nodes[k], sink, 1, 0)
        edges += 1

    if time.perf_counter() > deadline:
        return None, {
            "nodes": ssp.n, "edges": edges, "augmentations": 0,
            "fallback": "timeout", "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
            "model_hash": model_hash(),
        }

    flow, tot_cost, augs, status = ssp.min_cost_flow(
        source, sink, min(n_u, n_t), max_aug=max_augmentations, t_deadline=deadline,
    )
    assignment = [None] * n_u
    # Recover unit->task from residual: forward unit-time->task edges that are used
    # (residual cap 0 on forward means flow).
    used_tasks = set()
    for i in range(n_u):
        chosen = None
        best_t = 10 ** 9
        for t in range(horizon):
            u = ut[i][t]
            for ei in ssp.adj[u]:
                if ei % 2 != 0:
                    continue
                v = ssp.to[ei]
                if v in task_nodes and ssp.cap[ei] == 0:
                    k = task_nodes.index(v)
                    if k in used_tasks:
                        continue
                    if t < best_t:
                        best_t = t
                        chosen = k
        if chosen is not None:
            orig = annotated[chosen]["_idx"]
            assignment[i] = orig
            used_tasks.add(chosen)

    stats = {
        "nodes": ssp.n,
        "edges": edges,
        "augmentations": augs,
        "flow": flow,
        "cost": tot_cost,
        "fallback": status,
        "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
        "model_hash": model_hash(),
        "horizon": horizon,
    }
    return assignment, stats


def assign_or_none(units, tasks, state=None):
    global _LAST_STATS
    try:
        if not is_enabled(L_DEADLINE_SCHEDULER_V2):
            _LAST_STATS = {
                "nodes": 0, "edges": 0, "augmentations": 0,
                "fallback": "layer_off", "elapsed_ms": 0.0, "model_hash": model_hash(),
            }
            return None
        cfg = layer_params(L_DEADLINE_SCHEDULER_V2)
        assignment, stats = solve(
            units, tasks, state,
            timeout_ms=float(cfg.get("timeout_ms", 8)),
            max_nodes=int(cfg.get("max_nodes", 4000)),
            max_augmentations=int(cfg.get("max_augmentations", 64)),
        )
        _LAST_STATS = stats
        if assignment is None:
            return None
        if stats.get("fallback") == "timeout":
            return None
        # Guard: never emit an index outside tasks.
        clean = []
        n_tasks = len(tasks or [])
        for a in assignment:
            if a is None or not (0 <= int(a) < n_tasks):
                clean.append(None)
            else:
                clean.append(int(a))
        if all(x is None for x in clean):
            stats["fallback"] = "infeasible"
            _LAST_STATS = stats
            return None
        return clean
    except Exception:
        _LAST_STATS = {
            "nodes": 0, "edges": 0, "augmentations": 0,
            "fallback": "exception", "elapsed_ms": 0.0, "model_hash": model_hash(),
        }
        return None
