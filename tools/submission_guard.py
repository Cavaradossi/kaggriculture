"""Fail-closed pre-upload guard for challenger and incumbent-restore artifacts.

This tool never uploads. It rejects exact package reuse, behavior-equivalent
challengers, and unnecessary incumbent restores before an agent reaches the
Kaggle CLI. Package identity uses package.canonical_content_sha256_v3 by
default; v1/v2 remain available for explicit compatibility checks.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.package import (canonical_content_sha256,  # noqa: E402
                           canonical_content_sha256_v1,
                           canonical_content_sha256_v2,
                           canonical_content_sha256_v3)


DEFAULT_REGISTRY = os.path.join(ROOT, "replay_catalog", "submission_artifacts.json")
ROLES = ("challenger", "incumbent_restore")


def _blocked(reason, **facts):
    result = {"allowed": False, "reason": reason}
    result.update(facts)
    return result


def submission_plan(limits, role, artifact_id, canonical_sha256,
                    behavior_fingerprint, known_artifacts, latest_two,
                    incumbent_id=None, incumbent_sha256=None,
                    canonical_sha256_v1=None, canonical_sha256_v2=None,
                    incumbent_sha256_version=None):
    """Return an upload decision from explicit artifact and latest-two facts."""
    if int(limits.get("numAllowedNow", 0)) <= 0:
        return _blocked("no submission slot is currently available")
    if role not in ROLES:
        return _blocked("role must be challenger or incumbent_restore")
    if not artifact_id or not canonical_sha256:
        return _blocked("artifact id and canonical package sha256 are required")

    exact = [a for a in known_artifacts
        if (a.get("canonical_sha256_v3") == canonical_sha256 or
                a.get("canonical_sha256") == canonical_sha256 or
                (canonical_sha256_v2 is not None
                 and a.get("canonical_sha256_v2") == canonical_sha256_v2
                 and a.get("canonical_sha256_v2") != "UNVERIFIED_LEGACY") or
                (canonical_sha256_v1 is not None
                 and a.get("canonical_sha256_v1") == canonical_sha256_v1))]
    same_behavior = [a for a in known_artifacts
                     if behavior_fingerprint
                     and a.get("behavior_fingerprint") == behavior_fingerprint]

    if role == "challenger":
        if not behavior_fingerprint:
            return _blocked("challenger requires a fixed-probe behavior fingerprint")
        if exact:
            return _blocked("exact package was already submitted",
                            duplicate_artifact_ids=[a.get("artifact_id") for a in exact])
        if same_behavior:
            return _blocked("challenger behavior fingerprint matches a prior artifact",
                            duplicate_artifact_ids=[a.get("artifact_id") for a in same_behavior])
        return {
            "allowed": True,
            "reason": "new challenger package and behavior fingerprint",
            "role": role,
            "artifact_id": artifact_id,
        }

    # A restore is an explicit exception to duplicate rejection, not a daily slot.
    if (not incumbent_id or not incumbent_sha256
            or incumbent_sha256_version not in ("v1", "v2", "v3")):
        return _blocked("restore requires the frozen incumbent id, package sha256, and hash version")
    if str(incumbent_id) in {str(item) for item in latest_two}:
        return _blocked("latest-two already contains the frozen incumbent")
    package_hashes = {
        "v1": canonical_sha256_v1,
        "v2": canonical_sha256_v2,
        "v3": canonical_sha256,
    }
    if incumbent_sha256 != package_hashes[incumbent_sha256_version]:
        return _blocked("restore package does not match the frozen incumbent")
    return {
        "allowed": True,
        "reason": "latest-two lacks the frozen incumbent; exact restore allowed",
        "role": role,
        "artifact_id": artifact_id,
    }


def load_registry(path=DEFAULT_REGISTRY):
    if not os.path.isfile(path):
        raise ValueError("artifact registry is missing: %s" % path)
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if data.get("schema_version") != 1 or not isinstance(data.get("artifacts"), list):
        raise ValueError("artifact registry has an unsupported schema")
    return data["artifacts"]


def _read_limits_via_cli():
    try:
        from tools.kaggle_cli import run_kaggle
        proc = run_kaggle(
            "competitions", "submission-limits", "kaggriculture", "--json",
            timeout=60, check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout)
    except Exception:
        return None
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fail-closed submission guard")
    parser.add_argument("archive")
    parser.add_argument("--role", required=True, choices=ROLES)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--behavior-fingerprint")
    parser.add_argument("--registry", default=DEFAULT_REGISTRY)
    parser.add_argument("--latest-two", nargs="*", default=[])
    parser.add_argument("--incumbent-id")
    parser.add_argument("--incumbent-sha256")
    parser.add_argument("--incumbent-sha256-version", choices=("v1", "v2", "v3"))
    parser.add_argument("--num-allowed-now", type=int)
    args = parser.parse_args(argv)

    limits = ({"numAllowedNow": args.num_allowed_now}
              if args.num_allowed_now is not None else _read_limits_via_cli())
    if limits is None:
        print(json.dumps(_blocked("submission limits could not be queried"), indent=2))
        return 2

    try:
        known = load_registry(args.registry)
        package_sha = canonical_content_sha256(args.archive)
        package_sha_v1 = canonical_content_sha256_v1(args.archive)
        package_sha_v2 = canonical_content_sha256_v2(args.archive)
        package_sha_v3 = canonical_content_sha256_v3(args.archive)
    except (OSError, ValueError) as exc:
        print(json.dumps(_blocked(str(exc)), indent=2))
        return 2

    decision = submission_plan(
        limits, args.role, args.artifact_id, package_sha,
        args.behavior_fingerprint, known, args.latest_two,
        incumbent_id=args.incumbent_id,
        incumbent_sha256=args.incumbent_sha256,
        incumbent_sha256_version=args.incumbent_sha256_version,
        canonical_sha256_v1=package_sha_v1,
        canonical_sha256_v2=package_sha_v2,
    )
    decision["canonical_sha256"] = package_sha
    decision["canonical_sha256_v1"] = package_sha_v1
    decision["canonical_sha256_v2"] = package_sha_v2
    decision["canonical_sha256_v3"] = package_sha_v3
    print(json.dumps(decision, indent=2, sort_keys=True))
    return 0 if decision["allowed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
