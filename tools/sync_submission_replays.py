#!/usr/bin/env python3
"""Incrementally download a submission's episodes and rebuild its catalog."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_catalog import manifest, write_manifest  # noqa: E402
from tools.replay_io import ReplayError  # noqa: E402
from tools.replay_budget import budget_ok  # noqa: E402


def kaggle_executable():
    candidates = (
        os.path.join(ROOT, ".venv", "bin", "kaggle"),
        os.path.join(ROOT, ".venv", "Scripts", "kaggle.exe"),
        os.path.join(ROOT, ".venv", "Scripts", "kaggle"),
    )
    for local in candidates:
        if os.path.isfile(local):
            return local
    found = shutil.which("kaggle")
    if not found:
        raise FileNotFoundError("kaggle CLI not found; install it in .venv or PATH")
    return found


def run_cli(*args, attempts=4, base_backoff=1.5, max_backoff=20.0):
    """Run a Kaggle CLI command, retrying transient failures with backoff (E3).

    Kaggle's API intermittently returns 5xx / network errors that abort the
    whole sync. We retry idempotent read/list commands with exponential backoff
    and a small jitter, giving up only after ``attempts`` tries. A non-zero exit
    that is NOT a transient error (e.g. auth failure) is surfaced immediately on
    the last attempt.
    """
    import time
    last = None
    for attempt in range(1, attempts + 1):
        try:
            result = subprocess.run(
                [kaggle_executable(), *map(str, args)], cwd=ROOT,
                text=True, capture_output=True, check=True,
            )
            return result.stdout
        except subprocess.CalledProcessError as exc:  # noqa: PERF401 - need exc
            last = exc
            if attempt >= attempts:
                break
            # Transient if the server replied 5xx or the process was killed /
            # timed out. Auth/usage errors (4xx) are not worth retrying.
            out = (exc.stderr or "") + (exc.stdout or "")
            transient = ("500" in out or "502" in out or "503" in out
                         or "504" in out or "timed out" in out.lower()
                         or "reset by peer" in out.lower()
                         or "connection" in out.lower())
            if not transient:
                raise
            sleep_for = min(max_backoff, base_backoff * (2 ** (attempt - 1)))
            # deterministic-ish jitter without importing random at module top
            sleep_for += (attempt * 0.137)
            time.sleep(sleep_for)
    raise last


def csv_rows(output, id_field):
    rows = []
    for row in csv.DictReader(io.StringIO(output)):
        value = str(row.get(id_field, ""))
        if value.isdigit():
            rows.append(row)
    return rows


def submission_snapshot(submission_id):
    rows = csv_rows(
        run_cli("competitions", "submissions", "-c", "kaggriculture", "--csv"),
        "ref",
    )
    row = next((item for item in rows if int(item["ref"]) == int(submission_id)), None)
    if row is None:
        raise ValueError(f"submission {submission_id} not found")
    score = row.get("publicScore")
    return {
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "description": row.get("description"),
        "submitted_at": row.get("date"),
        "status": row.get("status"),
        "public_score": float(score) if score not in (None, "") else None,
    }


def episode_listing(submission_id):
    rows = csv_rows(
        run_cli("competitions", "episodes", submission_id, "-v"), "id"
    )
    return sorted(rows, key=lambda row: int(row["id"]))


def require_listing_coverage(document, listing):
    """Require coverage of the API's current window, not lifecycle equality.

    Kaggle's episodes endpoint returns a bounded recent window.  A catalog may
    legitimately contain older episodes that have fallen out of that window.
    """
    listed_ids = {int(row["id"]) for row in listing}
    cataloged_ids = {record["episode_id"] for record in document["episodes"]}
    if not listed_ids <= cataloged_ids:
        raise ReplayError(
            "episode listing/catalog coverage failure: "
            f"missing={sorted(listed_ids - cataloged_ids)}"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("submission_id", type=int)
    parser.add_argument("--team", required=True)
    parser.add_argument("--replay-root", default="replay")
    parser.add_argument("--catalog-root", default="replay_catalog")
    parser.add_argument("--git-commit")
    parser.add_argument("--tag")
    parser.add_argument("--build-id")
    parser.add_argument("--package-sha256")
    parser.add_argument("--no-download", action="store_true")
    parser.add_argument("--budget-gb", type=float, default=8.0,
                        help="Refuse the sync if replay/ would exceed this "
                             "quota after the incoming episodes (review pt 4). "
                             "Lower it to enforce a tighter cap; --force bypasses.")
    parser.add_argument("--force", action="store_true",
                        help="Bypass the budget guard")
    args = parser.parse_args()

    destination = os.path.join(
        args.replay_root, "submissions", str(args.submission_id), "episodes"
    )
    os.makedirs(destination, exist_ok=True)
    listing = episode_listing(args.submission_id)
    # Budget guard: estimate incoming bytes from not-yet-present episodes and
    # refuse the download if it would push replay/ past the quota.
    if not args.no_download and not args.force:
        missing = sum(1 for row in listing
                      if not os.path.isfile(os.path.join(
                          destination, f"episode-{int(row['id'])}-replay.json")))
        est_incoming = missing * 22_000_000  # ~22 MB per episode
        ok, cur_gb, msg = budget_ok(args.replay_root, args.budget_gb, est_incoming)
        if not ok:
            print(f"[budget] REFUSED: {msg} (use --force to override)",
                  file=sys.stderr)
            raise SystemExit(2)
    for row in listing:
        episode_id = int(row["id"])
        path = os.path.join(destination, f"episode-{episode_id}-replay.json")
        if os.path.isfile(path) or args.no_download:
            continue
        print(f"download episode {episode_id}")
        run_cli("competitions", "replay", episode_id, "-p", destination)

    snapshot = submission_snapshot(args.submission_id)
    snapshot["episode_listing_window"] = listing
    snapshot["episode_listing_scope"] = "latest_api_window"
    snapshot["episode_listing_count"] = len(listing)
    # The API does not expose a lifecycle-complete flag or pagination contract.
    snapshot["listing_complete"] = False
    lineage = {key: value for key, value in {
        "git_commit": args.git_commit,
        "tag": args.tag,
        "build_id": args.build_id,
        "package_sha256": args.package_sha256,
    }.items() if value is not None}
    document = manifest(
        destination, "submission", args.submission_id, team=args.team,
        lineage=lineage, snapshot=snapshot,
    )
    require_listing_coverage(document, listing)
    output = os.path.join(
        args.catalog_root, "submissions", f"{args.submission_id}.json"
    )
    write_manifest(document, output)
    print(json.dumps(document["summary"], sort_keys=True))
    print(f"catalog: {output}")


if __name__ == "__main__":
    main()
