"""Paired closed-loop eval for core-planner v2. One game = one real env.run."""
import hashlib
import json
import math
import os
import random
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_prereg():
    path = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                        "windows_core_planner_v2.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def config_hash(layers):
    blob = json.dumps(layers, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def wilson_ci(k, n, z=1.96):
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def bootstrap_lb(values, n_boot=2000, seed=202608142, q=0.025):
    rng = random.Random(seed)
    if not values:
        return 0.0
    means = []
    n = len(values)
    for _ in range(n_boot):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    idx = min(n_boot - 1, max(0, int(q * n_boot)))
    return means[idx]


def percentile(xs, p):
    if not xs:
        return 0.0
    ys = sorted(xs)
    k = (len(ys) - 1) * p
    f = int(math.floor(k))
    c = min(len(ys) - 1, f + 1)
    if f == c:
        return float(ys[f])
    return float(ys[f] * (c - k) + ys[c] * (k - f))
