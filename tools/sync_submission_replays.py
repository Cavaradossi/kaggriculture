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


def kaggle_executable():
    local = os.path.join(ROOT, ".venv", "bin", "kaggle")
    if os.path.isfile(local):
        return local
    found = shutil.which("kaggle")
    if not found:
        raise FileNotFoundError("kaggle CLI not found; install it in .venv or PATH")
    return found


def run_cli(*args):
    result = subprocess.run(
        [kaggle_executable(), *map(str, args)], cwd=ROOT,
        text=True, capture_output=True, check=True,
    )
    return result.stdout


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
    args = parser.parse_args()

    destination = os.path.join(
        args.replay_root, "submissions", str(args.submission_id), "episodes"
    )
    os.makedirs(destination, exist_ok=True)
    listing = episode_listing(args.submission_id)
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
