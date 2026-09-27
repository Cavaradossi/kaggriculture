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
    SCHEMA_VERSION, ReplayError, accepted_team_names, build_collection,
    collection_summary, discover_episode_files, episode_identity_path,
    episode_record,
)


def manifest(source, kind, collection_id, team=None, lineage=None, snapshot=None,
             skip_unresolvable=False):
    """Build a manifest for the episode raw found under ``source``.

    ``team`` may be one name or the full tuple of names the operator has used
    (``tools.operator_identity.team_name_aliases()``). A team label is mutable
    and a submission outlives the rename, so a directory legitimately holds both
    ``Hoo Woo`` and ``OnlyFarms`` episodes; matching a single literal silently
    drops the rest. The effective match set is recorded as ``team_aliases`` so
    ``audit`` re-matches with exactly the same rule.

    ``skip_unresolvable`` is for explicitly partial, locally scoped catalogs: an
    episode whose two-seat team names match no alias of ours is recorded as
    skipped instead of aborting the whole build. Skipped files are always listed
    under ``snapshot.unresolved_team_episodes`` so the gap is visible, never
    silent.
    """
    paths = discover_episode_files(source, strict=True)
    if not paths:
        raise ReplayError(f"no episode replays found under {source}")
    aliases = list(accepted_team_names(team))
    if skip_unresolvable:
        snapshot = dict(snapshot or {})
        records = []
        skipped = []
        for path in paths:
            try:
                records.append(episode_record(path, raw_root=source, team=team))
            except (ReplayError, json.JSONDecodeError, OSError) as error:
                skipped.append({"path": os.path.basename(path),
                                "error": str(error)[:200]})
        snapshot["unresolved_team_episodes"] = skipped
        snapshot["unresolved_team_count"] = len(skipped)
    else:
        records = build_collection(paths, raw_root=source, team=team)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "collection_id": str(collection_id),
        "team": aliases[0] if aliases else None,
        "team_aliases": aliases,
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
    """Re-derive every catalog row against the raw bytes and find stray raws.

    An audit that examined nothing must not report success. Measured before this
    guard existed: a document with no ``episodes`` key, and a ``--raw-root`` pointing
    at a path that does not exist, both printed
    ``REPLAY CATALOG OK: 0 episodes`` and exited 0 -- ``os.walk`` on a missing
    directory yields no rows, so "every raw is uncataloged" collapsed into "nothing
    to complain about". ``AGENTS.md`` and ``TESTING.md`` RPL-002 both say this audit
    fails closed.
    """
    failures = []
    records = document.get("episodes")
    if not isinstance(records, list) or not records:
        failures.append("manifest lists no episodes, so there is nothing to audit")
    if not os.path.isdir(raw_root):
        failures.append(f"raw root is not a directory: {raw_root}")
    seen = set()
    expected_paths = set()
    # Re-match with the same rule the manifest was built with, otherwise every
    # episode recorded under a former team name would read as metadata drift.
    team = document.get("team_aliases") or document.get("team")
    for expected in records or []:
        episode_id = expected.get("episode_id")
        if episode_id in seen:
            failures.append(f"duplicate catalog episode {episode_id}")
            continue
        seen.add(episode_id)
        expected_paths.add(expected["raw_path"])
        path = os.path.join(raw_root, expected["raw_path"])
        # Retention may have archived this raw. The catalog names episodes, not
        # containers, so either form satisfies the record.
        if not os.path.isfile(path) and os.path.isfile(path + ".gz"):
            path += ".gz"
        if not os.path.isfile(path):
            failures.append(f"missing raw file: {path}")
            continue
        try:
            actual = episode_record(path, raw_root=raw_root, team=team)
        except (ReplayError, json.JSONDecodeError, OSError) as error:
            failures.append(f"invalid raw replay {path}: {error}")
            continue
        if actual != expected:
            failures.append(f"metadata/hash drift: episode {episode_id}")
    try:
        discovered = discover_episode_files(raw_root, strict=True)
    except ReplayError as error:
        failures.append(str(error))
        discovered = []
    actual_paths = set()
    for path in discovered:
        identity = os.path.relpath(
            episode_identity_path(path), raw_root).replace(os.sep, "/")
        if identity in actual_paths:
            failures.append(f"duplicate replay container: {identity}")
        actual_paths.add(identity)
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
