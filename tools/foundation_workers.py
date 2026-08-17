#!/usr/bin/env python3
"""Benchmark 2/4/6 workers on a tiny CPU job. Offline."""
from __future__ import annotations

import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.foundation_common import write_json  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "agent", "experiments", "results", "foundation", "workers.json")


def _job(n):
    s = 0
    for i in range(80000):
        s += (n * i) % 97
    return s


def bench(workers, n_jobs=48):
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=int(workers)) as ex:
        list(ex.map(_job, range(n_jobs)))
    elapsed = time.perf_counter() - t0
    return {
        "workers": int(workers),
        "n_jobs": n_jobs,
        "elapsed_s": round(elapsed, 4),
        "jobs_per_s": round(n_jobs / elapsed, 3) if elapsed else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=48)
    args = ap.parse_args()
    rows = [bench(w, args.jobs) for w in (2, 4, 6)]
    best = max(rows, key=lambda r: r["jobs_per_s"] or 0)
    payload = {"rows": rows, "selected_workers": best["workers"], "note": "pick max jobs/s; inspect RAM separately"}
    write_json(OUT, payload)
    print(payload)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main() or 0)
