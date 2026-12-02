"""Archive recoverability: a ledger row may only promise what the repository can reproduce.

The submission rules require a frozen recoverable incumbent before a new upload, and the restore
chain reads `replay_catalog/submission_artifacts.json`. This module checks the two claims that file
makes about bytes rather than trusting prose about them:

* an archive the row points at and that is present must still hash to the value the row records;
* a row marked `restore_eligible` must point at an archive committed to Git, because a file that
  exists only on one machine's `dist/` directory cannot be restored from a fresh clone.

The second check passes vacuously today, and that is the finding: no artifact is currently marked
restorable and most rows point at `dist/` archives that are neither present nor tracked. Which
artifact becomes the recoverable incumbent is an operator decision, so this reports the shape of
the gap instead of choosing for them.
"""
import hashlib
import json
import os
import re
import subprocess

from tools import package, submission_guard


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGISTRY = os.path.join(ROOT, "replay_catalog", "submission_artifacts.json")


def artifact_rows():
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)["artifacts"]


def tracked_paths():
    listed = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    return set(listed.stdout.split())


def ledger_upload_rows():
    """`docs/SUBMISSIONS.md` table rows as (date, submission id, artifact id, package hash prefix).

    The ledger is the one-row-per-actual-upload record, and its `package <hex>...` cell is the claim
    about which bytes went up. Rows written before that cell existed carry no hash; they are returned
    with None so the caller can count them instead of silently dropping them.
    """
    path = os.path.join(ROOT, "docs", "SUBMISSIONS.md")
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not re.match(r"^\| 2026-", line):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            submission = re.search(r"`(\d{8})`", cells[1]) if len(cells) > 1 else None
            if not submission:
                continue
            artifact = re.search(r"`(ART-[A-Z0-9-]+)`", cells[2]) if len(cells) > 2 else None
            package = re.search(r"package `([0-9a-f]{8,})", " ".join(cells))
            rows.append({"date": cells[0], "submission_id": submission.group(1),
                         "artifact_id": artifact.group(1) if artifact else None,
                         "package_sha256_prefix": package.group(1) if package else None})
    return rows


def test_a_ledger_row_that_promises_package_bytes_has_a_register_row_naming_that_upload():
    """The register is what `submission_guard` can restore, so a promised package must be in it.

    Measured on 2026-09-29 before this test existed: of the 75 ledger rows, 15 record a package hash
    and 3 of those 15 had no register row - `56681645`, `56682503` and `56683565`. The last two are
    the bytes sitting in the latest-two slots at the time, and neither was named by any register row,
    so the only in-slot uploads the guard could not resolve were the two that mattered. A slotted
    upload with no register row cannot be hash-verified, named as the incumbent, or rebuilt after an
    eviction, so the promise in the ledger was worth nothing at the point it mattered most. The 60
    hashless rows predate that cell and are reported, not asserted on; the count of hash-bearing rows
    is pinned so a new upload cannot join them by leaving its hash out.
    """
    rows = ledger_upload_rows()
    register = {(str(identifier), artifact["artifact_id"]): artifact
                for artifact in artifact_rows()
                for identifier in (artifact.get("submission_ids") or [])}
    promised = [row for row in rows if row["package_sha256_prefix"]]
    unregistered = [row for row in promised
                    if not any(identifier == row["submission_id"] for identifier, _ in register)]
    assert not unregistered, "ledger uploads that promise bytes but have no register row: " + ", ".join(
        "%s (%s, package %s...)" % (row["submission_id"], row["artifact_id"],
                                    row["package_sha256_prefix"]) for row in unregistered)
    for row in promised:
        artifact = register[(row["submission_id"], row["artifact_id"])] if (
            row["submission_id"], row["artifact_id"]) in register else None
        if artifact is not None and artifact.get("package_sha256"):
            assert artifact["package_sha256"].startswith(row["package_sha256_prefix"]), (
                "%s: ledger records package %s but the register says %s"
                % (row["artifact_id"], row["package_sha256_prefix"],
                   artifact["package_sha256"][:12]))
    # 15 until 2026-12-02: the backfill of the last five uploads added three hash-bearing rows
    # (56683565, 56720725, 56720825). The other two could not carry a hash because their archives
    # are gone, and they are marked UNRECOVERABLE_NO_LOCAL_ARCHIVE instead of guessing one.
    assert len(promised) == 18, "the hash-bearing ledger rows changed count (%d); a new upload " \
                                "must get a register row, not a hashless ledger row" % len(promised)


def test_a_present_archive_still_matches_its_recorded_hashes():
    """Only rows whose archive is actually in the working tree can be re-hashed here."""
    checked = 0
    for row in artifact_rows():
        source = str(row.get("source", ""))
        path = os.path.join(ROOT, source.replace("\\", "/"))
        if not source or not os.path.isfile(path):
            continue
        recorded_canonical = row.get("canonical_sha256_v3") or row.get("canonical_sha256")
        if not recorded_canonical:
            continue
        actual_canonical = package.canonical_content_sha256(path)
        if actual_canonical != recorded_canonical:
            # A second build of one artifact id is allowed only when the row says so and can prove
            # which bytes it is talking about; otherwise "the archive was replaced" is invisible.
            declared = row.get("working_tree_archive") or {}
            assert declared.get("canonical_sha256_v3") == actual_canonical, (
                "%s: archive matches neither the registered canonical nor its recorded "
                "working-tree identity (%s != %s), so these bytes were swapped without being "
                "written down" % (row["artifact_id"], actual_canonical[:12],
                                  str(declared.get("canonical_sha256_v3"))[:12]))
            assert row.get("archive_matches_registered_build") is False, (
                "%s: diverging archive without archive_matches_registered_build=False"
                % row["artifact_id"])
            assert row.get("identity_divergence_reason"), (
                "%s: diverging archive with no stated reason" % row["artifact_id"])
        recorded_package = row.get("package_sha256")
        if recorded_package:
            actual_bytes = hashlib.sha256(open(path, "rb").read()).hexdigest()
            declared_bytes = (row.get("working_tree_archive") or {}).get("package_sha256")
            assert actual_bytes in (recorded_package, declared_bytes), (
                "%s: archive bytes no longer match the uploaded package" % row["artifact_id"])
        checked += 1
    assert checked >= 1, "no registry row had a readable archive; the check proved nothing"


def test_the_restore_path_is_blocked_only_by_the_flag_and_the_naming():
    """For the two in-slot archives the bytes already verify, so say precisely what does not.

    `tools/submission_guard.py` refuses a restore when the registry still says the artifact is not
    restore-eligible. This runs the guard's pure decision function over the real row, then over the
    same row with only that flag flipped: if the flipped copy is allowed, the missing piece is a
    governance decision by the operator, not a rebuild. The registry on disk is not touched.
    """
    row = next(item for item in artifact_rows()
               if str(item.get("source", "")).startswith("dist/oss-refresh-20260922")
               and os.path.isfile(os.path.join(ROOT, item["source"])))
    digest = row["canonical_sha256_v3"]
    arguments = {"role": "incumbent_restore", "artifact_id": row["artifact_id"],
                 "canonical_sha256": digest, "behavior_fingerprint": row["behavior_fingerprint"],
                 "incumbent_id": row["artifact_id"], "incumbent_sha256": digest,
                 "incumbent_sha256_version": "v3", "confirm_restore": True,
                 "current_incumbent_artifact_id": row["artifact_id"], "latest_two": [56445007],
                 "limits": {"numAllowedNow": 1}}

    blocked = submission_guard.submission_plan(known_artifacts=[row], **arguments)
    assert not blocked["allowed"] and "not restore-eligible" in blocked["reason"], blocked

    eligible = dict(row, restore_eligible=True)
    allowed = submission_guard.submission_plan(known_artifacts=[eligible], **arguments)
    assert allowed["allowed"], allowed


def test_a_restore_eligible_row_must_point_at_a_committed_archive():
    committed = tracked_paths()
    for row in artifact_rows():
        if not row.get("restore_eligible"):
            continue
        source = str(row.get("source", "")).replace("\\", "/")
        assert source in committed, (
            "%s claims restore eligibility but %s is not committed" % (row["artifact_id"], source))


def test_an_incumbent_may_only_be_named_if_it_can_actually_be_restored():
    """The registry's own two claims have to agree: a named incumbent must be a restorable artifact.

    `current_incumbent_artifact_id` is null today, and the number of rows pointing at `dist/`
    archives this checkout cannot reproduce at all is stated in docs/RESEARCH.md. Choosing which
    artifact becomes the recoverable incumbent belongs to the operator; this only refuses a registry
    that names one it cannot restore.
    """
    registry = json.loads(open(REGISTRY, encoding="utf-8").read())
    named = registry.get("current_incumbent_artifact_id")
    if not named:
        return
    row = next((item for item in registry["artifacts"]
                if item["artifact_id"] == named), None)
    assert row is not None, "%s is named but has no row" % named
    assert row.get("restore_eligible"), "%s is the incumbent but not restorable" % named
    assert str(row.get("source", "")).replace("\\", "/") in tracked_paths(), (
        "%s is the incumbent but its archive is not committed" % named)
