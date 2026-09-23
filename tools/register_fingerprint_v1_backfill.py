"""Backfill fingerprint_v1 values into the submission artifact register.

tools/submission_guard.py only compares behavior fingerprints written in
fingerprint_v1 grammar; every other row is reported in its
behavior_dedup_blind_spot_artifact_ids list, which means a behavior-equivalent
repackaging of that lineage would pass the equivalence test. This tool recomputes
the fingerprint from the retained package bytes for every row that can still be
found on disk and stores it beside, not instead of, the legacy field.

Offline-only release tooling. The legacy behavior_fingerprint is never overwritten.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import fingerprint_v1 as fp

FINGERPRINT_V1 = re.compile(r"\Afingerprint_v1:[0-9a-f]{16}:[0-9a-f]{16}\Z")
REGISTRY = os.path.join("replay_catalog", "submission_artifacts.json")


def write_registry(path, document):
    """Serialize the way the tracked file is already stored: indent 1, non-ASCII
    kept literal, LF endings. Anything else rewrites all 600 lines in the diff."""
    text = json.dumps(document, indent=1, ensure_ascii=False)
    assert "\r" not in text
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def fingerprint_package(archive, keep_logs=False):
    """Extract one retained package and probe it, returning the fingerprint string."""
    work = tempfile.mkdtemp(prefix="regfp-")
    try:
        with tarfile.open(archive) as handle:
            handle.extractall(work, filter="data")
        mains = [os.path.join(directory, name)
                 for directory, _, names in os.walk(work) for name in names
                 if name == "main.py"]
        if not mains:
            raise ValueError("package contains no main.py")
        if len(mains) > 1:
            raise ValueError("ambiguous package: %d main.py members" % len(mains))
        return fp.fingerprint_main(mains[0])["fingerprint_v1"]
    finally:
        if not keep_logs:
            shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    if os.environ.get("PYTHONHASHSEED") != "0":
        # The probe digest must not depend on hash randomization, and setting the
        # variable after the interpreter started has no effect, so re-exec.
        env = dict(os.environ, PYTHONHASHSEED="0")
        raise SystemExit(subprocess.run([sys.executable, *sys.argv], env=env, cwd=ROOT).returncode)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default=os.path.join(ROOT, REGISTRY))
    parser.add_argument("--package-root", default=ROOT,
                        help="folder the register's relative source paths resolve against")
    parser.add_argument("--only", action="append", default=None,
                        help="artifact_id to process; repeatable")
    parser.add_argument("--list", action="store_true",
                        help="report which rows are comparable and which packages are on disk, probe nothing")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", default=None, help="also write a JSON report here")
    args = parser.parse_args(argv)

    with open(args.registry, encoding="utf-8") as handle:
        document = json.load(handle)

    if args.list:
        for artifact in document["artifacts"]:
            source = artifact.get("source")
            print("%-42s %-8s %s" % (
                artifact.get("artifact_id"),
                "v1" if FINGERPRINT_V1.match(str(artifact.get("behavior_fingerprint") or "")) else "-",
                "package on disk" if source and os.path.isfile(os.path.join(args.package_root, source)) else "no package"))
        return 0

    rows, done, skipped = [], 0, []
    for artifact in document["artifacts"]:
        artifact_id = artifact.get("artifact_id")
        if args.only and artifact_id not in args.only:
            continue
        current = str(artifact.get("behavior_fingerprint_v1") or "")
        if FINGERPRINT_V1.match(current):
            skipped.append({"artifact_id": artifact_id, "reason": "already backfilled"})
            continue
        source = artifact.get("source")
        archive = os.path.join(args.package_root, source) if source else None
        if not source or not os.path.isfile(archive):
            skipped.append({"artifact_id": artifact_id, "reason": "no retained package",
                            "source": source})
            continue
        started = datetime.now(timezone.utc)
        try:
            value = fingerprint_package(archive)
        except Exception as error:
            skipped.append({"artifact_id": artifact_id, "reason": "%s: %s" % (type(error).__name__, error),
                            "source": source})
            print("FAIL %s: %s" % (artifact_id, error), flush=True)
            continue
        rows.append({"artifact_id": artifact_id, "fingerprint_v1": value, "source": source,
                     "captured_at": started.isoformat(timespec="seconds")})
        print("%s %s" % (artifact_id, value), flush=True)
        if not args.dry_run:
            artifact["behavior_fingerprint_v1"] = value
            artifact["behavior_fingerprint_v1_captured_at"] = started.isoformat(timespec="seconds")
            artifact["behavior_fingerprint_v1_source"] = os.path.relpath(archive, args.package_root)
            write_registry(args.registry, document)
        done += 1

    blind = [a.get("artifact_id") for a in document["artifacts"]
             if not FINGERPRINT_V1.match(str(a.get("behavior_fingerprint") or ""))
             and not FINGERPRINT_V1.match(str(a.get("behavior_fingerprint_v1") or ""))]
    report = {"processed": rows, "skipped": skipped,
              "rows_total": len(document["artifacts"]),
              "rows_without_a_comparable_fingerprint_after": blind,
              "dry_run": args.dry_run,
              "package_root": args.package_root}
    if args.out:
        write_registry(args.out, report)
    print(json.dumps({"backfilled": done, "skipped": len(skipped),
                      "still_uncomparable": blind}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
