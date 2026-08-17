#!/usr/bin/env python3
"""Print CHAMP long-run heartbeat. Offline only."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
    "phase4_wide_status.json",
)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    if not os.path.isfile(path):
        print("missing %s" % path)
        return 1
    with open(path, encoding="utf-8") as fh:
        rec = json.load(fh)
    eta = rec.get("eta_s")
    eta_h = (float(eta) / 3600.0) if eta is not None else None
    print("state=%s done=%s/%s last=%s elapsed_s=%s eta_h=%s verdict=%s" % (
        rec.get("state"), rec.get("done"), rec.get("expected"),
        rec.get("last"), rec.get("elapsed_s"),
        round(eta_h, 2) if eta_h is not None else None,
        rec.get("verdict"),
    ))
    print(json.dumps({
        k: rec.get(k) for k in (
            "experiment_id", "pid", "heartbeat_at", "sec_per_new_game",
            "jsonl", "labels", "wide", "search_days", "forward_days",
            "workers", "per_opponent",
        )
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
