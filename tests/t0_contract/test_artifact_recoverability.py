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
import json
import os
import subprocess

from tools import package


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGISTRY = os.path.join(ROOT, "replay_catalog", "submission_artifacts.json")


def artifact_rows():
    with open(REGISTRY, encoding="utf-8") as handle:
        return json.load(handle)["artifacts"]


def tracked_paths():
    listed = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    return set(listed.stdout.split())


def test_a_present_archive_still_matches_its_recorded_canonical_hash():
    """Only rows whose archive is actually in the working tree can be re-hashed here."""
    checked = 0
    for row in artifact_rows():
        source = str(row.get("source", ""))
        path = os.path.join(ROOT, source.replace("\\", "/"))
        if not source or not os.path.isfile(path):
            continue
        recorded = row.get("canonical_sha256_v3") or row.get("canonical_sha256")
        if not recorded:
            continue
        assert package.canonical_content_sha256(path) == recorded, (
            "%s: archive content no longer matches the registry" % row["artifact_id"])
        checked += 1
    assert checked >= 1, "no registry row had a readable archive; the check proved nothing"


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
