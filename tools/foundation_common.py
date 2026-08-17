"""Shared offline helpers for foundation oracles. Not imported by policy."""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone

ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"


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
        json.dump(payload, fh, indent=2, default=str)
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
