"""Offline helpers for PRODUCTION-STATE-VALUE-ATLAS-001. Not imported by policy."""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone

ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"
P3_COMMIT = "2c6ea812917ede770e8b4434fef8c8e1379432aa"
P3_TAG = "sub/2026-08-17-p3-lookup-55575319"

SAMPLE_DAYS = (3, 5, 8, 11, 14, 18, 22, 25)
PHASES = {
    "early": (3, 5),
    "mid": (8, 11),
    "late": (14, 18),
    "liquidation": (22, 25),
}
OPTIONS = ("continue", "withhold", "sell_available", "buy_land", "hire")
HORIZONS = (1, 2, 4, 8, "terminal")
SOURCES = ("production", "p3")
SPLITS = {
    "generator_development": (13000, 13031),
    "evaluator_train": (13032, 13095),
    "validation": (13096, 13127),
    "holdout": (13128, 13159),
}
SEALED_SPLITS = frozenset({"holdout"})


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def engine_sha():
    import kaggle_environments.envs.kaggriculture.kaggriculture as kag
    return hashlib.sha256(open(kag.__file__, "rb").read()).hexdigest()


def require_engine():
    got = engine_sha()
    if got != ENGINE_SHA:
        raise SystemExit("engine hash %s != pin %s" % (got, ENGINE_SHA))
    return got


def append_jsonl(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass


def load_jsonl(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, indent=2, fp=fh, default=str)
        fh.write("\n")


class Heartbeat:
    def __init__(self, path, experiment_id, expected, jsonl=None, extra=None):
        self.path = path
        self.experiment_id = experiment_id
        self.expected = int(expected)
        self.jsonl = jsonl
        self.extra = extra or {}
        self.t0 = time.perf_counter()
        self.started = utc_now()
        self.done = 0

    def tick(self, done, last=None, state="running", **more):
        self.done = int(done)
        elapsed = time.perf_counter() - self.t0
        remaining = max(0, self.expected - self.done)
        rate = elapsed / max(1, self.done)
        payload = {
            "experiment_id": self.experiment_id,
            "state": state,
            "pid": os.getpid(),
            "started_at": self.started,
            "heartbeat_at": utc_now(),
            "done": self.done,
            "expected": self.expected,
            "last": last,
            "elapsed_s": round(elapsed, 3),
            "sec_per_new_job": round(rate, 3) if self.done else None,
            "jobs_per_s": round(1.0 / rate, 4) if self.done and rate else None,
            "eta_s": round(rate * remaining, 1) if self.done else None,
            "jsonl": self.jsonl,
            "resume_cmd": "rerun the same command; jsonl keys are skipped",
        }
        payload.update(self.extra)
        payload.update(more)
        write_json(self.path, payload)
        return payload


def phase_for_day(day):
    day = int(day)
    for name, days in PHASES.items():
        if day in days:
            return name
    return None


def split_for_seed(seed):
    seed = int(seed)
    for name, (lo, hi) in SPLITS.items():
        if lo <= seed <= hi:
            return name
    return None


def expand_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def seeds_for_split(name):
    lo, hi = SPLITS[name]
    return expand_range(lo, hi)


def parse_claimed_ranges(registry):
    """Return inclusive (lo, hi) pairs from seed_registry.json."""
    pairs = []
    for spec in registry.get("historical_do_not_reuse") or []:
        if isinstance(spec, str) and "-" in spec:
            lo, hi = spec.split("-", 1)
            pairs.append((int(lo), int(hi)))
    campaigns = registry.get("campaigns") or {}
    for camp in campaigns.values():
        if not isinstance(camp, dict):
            continue
        for block in camp.values():
            if isinstance(block, dict) and "lo" in block and "hi" in block:
                pairs.append((int(block["lo"]), int(block["hi"])))
    return pairs


def ranges_overlap(a, b):
    return not (a[1] < b[0] or b[1] < a[0])


def job_key(source, seed, day, seat, option=None):
    parts = [str(source), str(int(seed)), str(int(day)), str(int(seat))]
    if option is not None:
        parts.append(str(option))
    return "|".join(parts)


def spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0
    rx = [sorted(range(n), key=lambda i, seq=xs: seq[i]).index(i) for i in range(n)]
    ry = [sorted(range(n), key=lambda i, seq=ys: seq[i]).index(i) for i in range(n)]
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = sum((a - mx) ** 2 for a in rx) ** 0.5
    deny = sum((b - my) ** 2 for b in ry) ** 0.5
    if denx == 0 or deny == 0:
        return 0.0
    return num / (denx * deny)


def ndcg_at_k(gains, k=3):
    """gains[i] is the terminal-rank relevance of the i-th predicted option (best first)."""
    k = min(int(k), len(gains))
    if k <= 0:
        return 0.0

    def dcg(vals):
        total = 0.0
        for i, g in enumerate(vals[:k]):
            total += float(g) / _log2(i + 2)
        return total

    ideal = dcg(sorted(gains, reverse=True))
    if ideal == 0:
        return 0.0
    return dcg(gains) / ideal


def _log2(n):
    from math import log
    return log(n) / log(2)
