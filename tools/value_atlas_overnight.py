#!/usr/bin/env python3
"""Overnight CARD-VALUE-02 driver. Offline. Stops at 12h or 2000 labels."""
from __future__ import annotations

import json
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.value_atlas import (  # noqa: E402
    RESULTS, SAMPLE_DAYS, SOURCES, cmd_generate, cmd_label, cmd_prove_distinct,
    cmd_prove_fork, cmd_score, prove_distinct, prove_fork,
)
from tools.value_atlas_common import utc_now, write_json  # noqa: E402

MAX_HOURS = 12
SMOKE_LIMIT = 100
MAX_LABELS = 2000
RSS_FRAC = 0.75
LOG = os.path.join(RESULTS, "overnight.log")
STATUS = os.path.join(RESULTS, "overnight_status.json")


def log(msg):
    os.makedirs(RESULTS, exist_ok=True)
    line = "%s %s" % (utc_now(), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
        fh.flush()


def rss_frac():
    try:
        import ctypes
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        used = stat.ullTotalPhys - stat.ullAvailPhys
        return used / float(stat.ullTotalPhys or 1)
    except Exception:
        return 0.0


def write_status(**payload):
    payload.setdefault("heartbeat_at", utc_now())
    payload.setdefault("rss_frac", round(rss_frac(), 4))
    write_json(STATUS, payload)


def ns(**kwargs):
    return type("Args", (), kwargs)()


def main():
    t0 = time.time()
    deadline = t0 + MAX_HOURS * 3600
    os.environ["VALUE_ATLAS_DEADLINE"] = str(deadline)
    write_status(state="starting", pid=os.getpid())
    log("overnight start pid=%s" % os.getpid())
    try:
        log("prove-fork production seed 13000 day 3")
        fork = prove_fork("production", 13000, steps_after=8, sample_day=3)
        write_json(os.path.join(RESULTS, "fork_production_13000.json"), fork)
        log("fork status=%s" % fork.get("status"))
        if fork.get("status") != "OK":
            write_status(state="stop_fork", fork=fork)
            return 2
        if time.time() > deadline:
            write_status(state="stop_time")
            return 0

        log("prove-distinct production seed 13000 days 3,11,22")
        distinct_ok = True
        for day in (3, 11, 22):
            rep = prove_distinct("production", 13000, day)
            write_json(os.path.join(RESULTS, "distinct_production_13000_d%s.json" % day), rep)
            log("distinct day=%s status=%s n=%s" % (day, rep.get("status"), rep.get("n_distinct")))
            if rep.get("status") != "OK":
                distinct_ok = False
        if not distinct_ok:
            write_status(state="stop_distinct")
            return 2

        log("generate smoke <=%s both sources" % SMOKE_LIMIT)
        rc = cmd_generate(ns(
            source="both", split="generator_development", limit=SMOKE_LIMIT,
            max_seeds=32, unlock_holdout=False, dry_run=False,
        ))
        log("generate rc=%s rss=%.3f" % (rc, rss_frac()))
        if rc:
            write_status(state="stop_generate", rc=rc)
            return rc
        if rss_frac() >= RSS_FRAC:
            log("RSS cap hit after generate; skip label scale")
            write_status(state="stop_rss")
            cmd_score(ns(split="generator_development", unlock_holdout=False))
            return 0

        remaining_h = max(0.1, (deadline - time.time()) / 3600)
        log("label development remaining_h=%.2f max_labels=%s" % (remaining_h, MAX_LABELS))
        rc = cmd_label(ns(
            split="generator_development", limit=MAX_LABELS, unlock_holdout=False,
        ))
        log("label rc=%s elapsed_h=%.2f" % (rc, (time.time() - t0) / 3600))
        cmd_score(ns(split="generator_development", unlock_holdout=False))
        write_status(state="done", elapsed_s=round(time.time() - t0, 1))
        log("overnight done")
        return int(rc or 0)
    except Exception:
        log(traceback.format_exc())
        write_status(state="error")
        return 1


if __name__ == "__main__":
    sys.exit(main())
