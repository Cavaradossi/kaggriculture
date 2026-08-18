"""CARD-MARKET-02 frozen constants. Offline only. Not imported by policy."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = ROOT / "src" / "agent" / "experiments" / "prereg" / "market_bellman_repair.json"
ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"
PRODUCT = "WHEAT"
MELON = "MELON"
TYPES = ("withhold", "persist", "dump")
RESIDUAL_TOL = 1e-9
CVAR_ALPHA = 0.4
SNAPSHOT_SEEDS = range(13200, 13208)
MICRO_SEEDS = {
    "price": 13400,
    "empty_sell": 13400,
    "buy_sell": 13401,
    "lockstep": 13402,
    "order_cap": 13402,
    "cash": 13403,
    "town": 13400,
    "terminal": 13400,
}


def load_prereg():
    return json.loads(PREREG_PATH.read_text(encoding="utf-8"))


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def require_engine():
    import hashlib
    import kaggle_environments.envs.kaggriculture.kaggriculture as kag

    got = hashlib.sha256(open(kag.__file__, "rb").read()).hexdigest()
    if got != ENGINE_SHA:
        raise SystemExit("engine hash %s != pin %s" % (got, ENGINE_SHA))
    return got


def beliefs_from_prereg(prereg=None):
    prereg = prereg or load_prereg()
    step = float(prereg["opponent_transition"]["belief_simplex_step"])
    n = int(round(1.0 / step))
    out = []
    for i in range(n + 1):
        for j in range(n + 1 - i):
            k = n - i - j
            out.append((i, j, k, n))
    return tuple(out)


def belief_weights(cell):
    i, j, k, n = cell
    return (i / n, j / n, k / n)


def project_belief(weights, cells):
    best = None
    best_d = 1e18
    for cell in cells:
        bw = belief_weights(cell)
        dist = sum((a - b) ** 2 for a, b in zip(weights, bw))
        if dist < best_d:
            best_d = dist
            best = cell
    return best


def one_hot_belief(type_index, cells):
    n = cells[0][3]
    counts = [0, 0, 0]
    counts[type_index] = n
    target = (counts[0], counts[1], counts[2], n)
    return target if target in cells else project_belief(
        tuple(c / n for c in counts), cells
    )
