#!/usr/bin/env python3
"""Build and audit small, versioned manifests for gitignored replay JSON."""
from __future__ import annotations

import argparse
import json
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import (  # noqa: E402
    SCHEMA_VERSION, ReplayError, build_collection, collection_summary,
    discover_episode_files, episode_record,
)


def manifest(source, kind, collection_id, team=None, lineage=None, snapshot=None):
    paths = discover_episode_files(source, strict=True)
    if not paths:
        raise ReplayError(f"no episode replays found under {source}")
    records = build_collection(paths, raw_root=source, team=team)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "collection_id": str(collection_id),
        "team": team,
        "lineage": lineage or {},
        "submission_snapshot": snapshot or {},
        "summary": collection_summary(records),
        "episodes": records,
    }


def write_manifest(document, output):
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as destination:
        json.dump(document, destination, indent=2, sort_keys=True)
        destination.write("\n")


def audit(document, raw_root):
    failures = []
    seen = set()
    expected_paths = set()
    for expected in document.get("episodes", []):
        episode_id = expected.get("episode_id")
        if episode_id in seen:
            failures.append(f"duplicate catalog episode {episode_id}")
            continue
        seen.add(episode_id)
        expected_paths.add(expected["raw_path"])
        path = os.path.join(raw_root, expected["raw_path"])
        if not os.path.isfile(path):
            failures.append(f"missing raw file: {path}")
            continue
        try:
            actual = episode_record(path, raw_root=raw_root, team=document.get("team"))
        except (ReplayError, json.JSONDecodeError, OSError) as error:
            failures.append(f"invalid raw replay {path}: {error}")
            continue
        if actual != expected:
            failures.append(f"metadata/hash drift: episode {episode_id}")
    try:
        actual_paths = {
            os.path.relpath(path, raw_root).replace(os.sep, "/")
            for path in discover_episode_files(raw_root, strict=True)
        }
    except ReplayError as error:
        failures.append(str(error))
        actual_paths = set()
    for relative in sorted(actual_paths - expected_paths):
        failures.append(f"uncataloged raw replay: {relative}")
    return failures


def _lineage(args):
    return {key: value for key, value in {
        "git_commit": getattr(args, "git_commit", None),
        "tag": getattr(args, "tag", None),
        "build_id": getattr(args, "build_id", None),
        "package_sha256": getattr(args, "package_sha256", None),
    }.items() if value is not None}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="build a deterministic replay manifest")
    build.add_argument("--source", required=True)
    build.add_argument("--kind", choices=("submission", "reference"), required=True)
    build.add_argument("--id", required=True)
    build.add_argument("--team")
    build.add_argument("--git-commit")
    build.add_argument("--tag")
    build.add_argument("--build-id")
    build.add_argument("--package-sha256")
    build.add_argument("--public-score", type=float)
    build.add_argument("--status")
    build.add_argument("--captured-at")
    build.add_argument("--output", required=True)

    check = sub.add_parser("audit", help="verify a manifest against local raw files")
    check.add_argument("manifest")
    check.add_argument("--raw-root", required=True)

    args = parser.parse_args()
    if args.command == "build":
        snapshot = {key: value for key, value in {
            "public_score": args.public_score,
            "status": args.status,
            "captured_at": args.captured_at,
        }.items() if value is not None}
        document = manifest(args.source, args.kind, args.id, team=args.team,
                            lineage=_lineage(args), snapshot=snapshot)
        write_manifest(document, args.output)
        print(json.dumps(document["summary"], sort_keys=True))
        return

    with open(args.manifest, encoding="utf-8") as source:
        document = json.load(source)
    failures = audit(document, args.raw_root)
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"REPLAY CATALOG OK: {len(document.get('episodes', []))} episodes")


if __name__ == "__main__":
    main()
