"""Fail-closed pre-upload guard for challenger and incumbent-restore artifacts.

This tool never uploads. It rejects exact package reuse, behavior-equivalent
challengers, and unnecessary incumbent restores before an agent reaches the
Kaggle CLI. Package identity uses package.canonical_content_sha256_v3 by
default; v1/v2 remain available for explicit compatibility checks.
"""
import argparse
import json
import os
import re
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

# fingerprint_v1: pinned env 1.32.7, seats [candidate, "pass"], seeds 424242 and
# 777001, sha256 over the sorted-key both-seat action stream, hex16 per seed.
# Fingerprints recorded under older ad-hoc probes (bare hex without the prefix)
# are not comparable with v1 digests and never authorize a dedup block.
FINGERPRINT_V1 = re.compile(r"\Afingerprint_v1:[0-9a-f]{16}:[0-9a-f]{16}\Z")


def _is_fingerprint_v1(value):
    return bool(value) and FINGERPRINT_V1.match(value) is not None


def comparable_fingerprint(artifact):
    """The row's fingerprint in v1 grammar, from either field.

    Rows registered before tools/fingerprint_v1.py existed carry an ad-hoc probe
    string in behavior_fingerprint that cannot be compared with anything. Those
    lineages can still be made comparable by recomputing the probe from the
    retained package bytes and recording it in behavior_fingerprint_v1; the
    legacy string is kept because it is what the original upload attested to.
    """
    for key in ("behavior_fingerprint_v1", "behavior_fingerprint"):
        value = artifact.get(key)
        if _is_fingerprint_v1(value):
            return value
    return None


def _blocked(reason, **facts):
    result = {"allowed": False, "reason": reason}
    result.update(facts)
    return result


def submission_plan(limits, role, artifact_id, canonical_sha256,
                    behavior_fingerprint, known_artifacts, latest_two,
                    incumbent_id=None, incumbent_sha256=None,
                    canonical_sha256_v1=None, canonical_sha256_v2=None,
                    incumbent_sha256_version=None,
                    confirm_restore=False,
                    current_incumbent_artifact_id=None):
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
                     if _is_fingerprint_v1(behavior_fingerprint)
                     and comparable_fingerprint(a) == behavior_fingerprint]
    blind_spots = [a.get("artifact_id") for a in known_artifacts
                   if comparable_fingerprint(a) is None]

    if role == "challenger":
        if not behavior_fingerprint:
            return _blocked("challenger requires a fixed-probe behavior fingerprint")
        if not _is_fingerprint_v1(behavior_fingerprint):
            return _blocked(
                "challenger fingerprint is not fingerprint_v1 grammar "
                "(fingerprint_v1:<16hex>:<16hex>); string equality across probe "
                "definitions certifies nothing")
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
            "behavior_dedup_blind_spot_artifact_ids": blind_spots,
        }

    # Restore is an exception to duplicate rejection, never a standing upload order.
    if not confirm_restore:
        return _blocked("restore requires --confirm-restore; ledger role is not an upload order")
    if not current_incumbent_artifact_id:
        return _blocked("restore requires registry current_incumbent_artifact_id")
    if artifact_id != current_incumbent_artifact_id:
        return _blocked("restore artifact is not the registry current incumbent")
    row = next((item for item in known_artifacts
                if item.get("artifact_id") == artifact_id), None)
    if row is not None and row.get("restore_eligible") is False:
        return _blocked("artifact is not restore-eligible")
    if row is not None and row.get("status") == "RETIRED_LEGACY":
        return _blocked("artifact is RETIRED_LEGACY")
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
        return _blocked(
            "restore package does not match the frozen incumbent: expected the canonical_%s value %s "
            "(registry field canonical_sha256%s), got %s - the row's package_sha256 is the raw tarball "
            "hash and is not what this comparison uses"
            % (incumbent_sha256_version, package_hashes[incumbent_sha256_version][:12],
               "" if incumbent_sha256_version == "v3" else "_%s" % incumbent_sha256_version,
               str(incumbent_sha256)[:12]))
    return {
        "allowed": True,
        "reason": "operator-confirmed restore of registry current incumbent",
        "role": role,
        "artifact_id": artifact_id,
    }


def load_registry_document(path=DEFAULT_REGISTRY):
    if not os.path.isfile(path):
        raise ValueError("artifact registry is missing: %s" % path)
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if data.get("schema_version") != 1 or not isinstance(data.get("artifacts"), list):
        raise ValueError("artifact registry has an unsupported schema")
    return data


def load_registry(path=DEFAULT_REGISTRY):
    return load_registry_document(path)["artifacts"]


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
    parser.add_argument("--confirm-restore", action="store_true",
                        help="required for incumbent_restore; never implied")
    args = parser.parse_args(argv)

    limits = ({"numAllowedNow": args.num_allowed_now}
              if args.num_allowed_now is not None else _read_limits_via_cli())
    if limits is None:
        print(json.dumps(_blocked("submission limits could not be queried"), indent=2))
        return 2

    try:
        document = load_registry_document(args.registry)
        known = document["artifacts"]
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
        confirm_restore=args.confirm_restore,
        current_incumbent_artifact_id=document.get("current_incumbent_artifact_id"),
    )
    decision["canonical_sha256"] = package_sha
    decision["canonical_sha256_v1"] = package_sha_v1
    decision["canonical_sha256_v2"] = package_sha_v2
    decision["canonical_sha256_v3"] = package_sha_v3
    print(json.dumps(decision, indent=2, sort_keys=True))
    return 0 if decision["allowed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
