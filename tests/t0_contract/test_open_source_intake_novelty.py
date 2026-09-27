"""Intake novelty: a fresh pull must say whether the code is new before anything ships.

The 2026-09-26 incident this file pins: the same public notebook we uploaded as submission
56506970 was re-pulled, looked new because its bytes had changed, and got packaged for upload
before anyone asked whether we already shipped it. The registry held no row for that upload, and
the intake dedup stage only compared the batch against itself, so nothing caught it.
"""
import json
import os
import pathlib

from tools import open_source_lineage_ingest as intake

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SOVEREIGN_SLUG = "haideptry/the-shepherds-ledger-herd-safe-sovereign"
SOVEREIGN_BYTES_ON_2026_09_26 = \
    "9352d53d4a37b80818bee26268b62ee83e67a952fa7b409dd8b6917277cca9ca"
NB1_SHIPPED_MEMBER_BYTES = \
    "80b97ae30c0fd5ec8ef333c5dfd97ee363a0abff13c1a7481c6ae15d941994a7"


def capture(kernel_id, main_sha=None, digest=None):
    return {"kernel_id": kernel_id,
            "decoded_main_sha256": main_sha,
            "identity_probe": None if digest is None else {"digest": digest}}


def real_indexes():
    return (intake.shipped_identity_index(), intake.library_identity_index())


def no_shipped():
    """A shipped index that was read and found nothing to compare against.

    Empty is not the same as missing: an index whose sources could not be read must refuse to
    call anything new, which is what the companion test below pins.
    """
    return {"hashes": {"0" * 64: ["registry:ART-DECOY"]}, "upstream_slugs": {}, "sources": {}}


def test_repulling_a_shipped_notebook_is_an_update_of_shipping_code():
    shipped, library = real_indexes()
    verdict = intake.novelty(capture(SOVEREIGN_SLUG, SOVEREIGN_BYTES_ON_2026_09_26), shipped, library)
    assert verdict["verdict"] == "UPDATED_VERSION_OF_SHIPPED", verdict
    assert any("ART-OSS-NB1-SHEPHERDS-LEDGER" in item for item in verdict["matched_against"]), verdict
    assert not verdict["registry_gap"], verdict


def test_identical_bytes_to_a_shipped_package_are_matched_even_under_another_slug():
    shipped, library = real_indexes()
    verdict = intake.novelty(capture("someone-else/a-new-title", NB1_SHIPPED_MEMBER_BYTES),
                             shipped, library)
    assert verdict["verdict"] == "ALREADY_SHIPPED_BYTES", verdict


def test_the_ledger_alone_still_blocks_the_upload_and_says_the_registry_lags(tmp_path):
    unseen_hash = "e" * 64
    ledger = tmp_path / "SUBMISSIONS.md"
    ledger.write_text("| 2026-09-24 | `56506970` | hash %s |\n" % unseen_hash, encoding="utf-8")
    registry = tmp_path / "submission_artifacts.json"
    registry.write_text(json.dumps({"artifacts": []}), encoding="utf-8")
    shipped = intake.shipped_identity_index(registry, ledger)
    gap = intake.novelty(capture("author/package", unseen_hash), shipped, {})
    assert gap["verdict"] == "ALREADY_SHIPPED_BYTES", gap
    assert gap["registry_gap"], gap

    registered = tmp_path / "registered.json"
    registered.write_text(json.dumps({"artifacts": [{
        "artifact_id": "ART-TEST-REGISTERED", "source_sha256": unseen_hash,
        "lineage": {"source": "author/package"}}]}), encoding="utf-8")
    clean = intake.novelty(capture("author/package", unseen_hash),
                           intake.shipped_identity_index(registered, ledger), {})
    assert clean["verdict"] == "ALREADY_SHIPPED_BYTES", clean
    assert not clean["registry_gap"], clean


def test_objects_already_held_locally_are_named_by_hash_and_by_probe_digest(tmp_path):
    dag = tmp_path / "oss-lineage-dag.json"
    dag.write_text(json.dumps({"nodes": [
        {"label": "author/held-by-hash", "main_sha256": "a" * 64},
        {"label": "author/held-by-digest", "main_sha256": "b" * 64,
         "identity_probe": {"digest": "c" * 64}},
    ]}), encoding="utf-8")
    library = intake.library_identity_index(dag)
    by_hash = intake.novelty(capture("author/new-title", "a" * 64), no_shipped(), library)
    assert by_hash["verdict"] == "ALREADY_IN_LOCAL_LIBRARY", by_hash
    by_digest = intake.novelty(capture("author/another", "d" * 64, digest="c" * 64), no_shipped(), library)
    assert by_digest["verdict"] == "ALREADY_IN_LOCAL_LIBRARY", by_digest


def test_unseen_code_and_pulls_without_an_agent_are_called_what_they_are():
    shipped, library = real_indexes()
    unseen = intake.novelty(capture("author/never-se-before", "f" * 64, digest="0" * 64),
                            shipped, library)
    assert unseen["verdict"] == "NEW_BYTES_NOT_PREVIOUSLY_HELD", unseen
    assert intake.novelty(capture("author/script-only"), shipped, library)["verdict"] \
        == "NO_LOADABLE_AGENT"


def test_the_committed_2026_09_26_arrivals_are_scored_as_measured():
    """The verdict table this instrument now prints, pinned against the real capture index."""
    index_path = os.path.join(ROOT, "src", "agent", "experiments", "results",
                              "oss_arrivals_refresh_20260926", "captures.json")
    index = json.loads(open(index_path, encoding="utf-8").read())
    shipped, library = real_indexes()
    verdicts = {record["kernel_id"]: intake.novelty(record, shipped, library)["verdict"]
                for record in index["captures"]}
    assert verdicts[SOVEREIGN_SLUG] == "UPDATED_VERSION_OF_SHIPPED", verdicts
    assert verdicts["statma/kaggriculture-herd-safe-sale-window-race-ca25"] \
        == "ALREADY_IN_LOCAL_LIBRARY", verdicts
    assert {name for name, verdict in verdicts.items()
            if verdict == "NEW_BYTES_NOT_PREVIOUSLY_HELD"} == {
                "abhinav0370/cha22-agent",
                "statma/kaggriculture-tetsutani-demand-preserving"}, verdicts
    # Nothing pulled that day is already-shipped byte-for-byte, and no capture matches the
    # lineage node it was itself merged into.
    assert "ALREADY_SHIPPED_BYTES" not in set(verdicts.values()), verdicts
    for record in index["captures"]:
        own_node = "dag:source:%s" % record["kernel_id"]
        assert own_node not in (record.get("novelty") or {}).get("matched_against", []), record


def test_a_real_shipped_row_exists_for_every_submission_id_in_the_recent_ledger():
    """The dedup check is only as good as the registry, so pin the rows that were missing."""
    registry = json.loads(open(os.path.join(ROOT, "replay_catalog", "submission_artifacts.json"),
                               encoding="utf-8").read())
    by_submission = {}
    for row in registry["artifacts"]:
        for submission_id in row.get("submission_ids", []):
            by_submission[str(submission_id)] = row
    for submission_id in ("56506970", "56506987", "56575557"):
        row = by_submission.get(submission_id)
        assert row is not None, "%s has no registry row, so dedup cannot see it" % submission_id
        assert row.get("member_main_sha256"), row["artifact_id"]
        assert (row.get("lineage") or {}).get("source"), "%s records no upstream slug" % row["artifact_id"]
        assert row.get("behavior_fingerprint", "").startswith("fingerprint_v1:"), row["artifact_id"]


def test_an_unreadable_shipped_index_refuses_to_call_anything_new():
    """Fail closed: the 2026-09-26 near-miss came from dedup that had nothing to compare."""
    missing_registry = pathlib.Path("does/not/exist/artifacts.json")
    missing_ledger = pathlib.Path("does/not/exist/SUBMISSIONS.md")
    shipped = intake.shipped_identity_index(missing_registry, missing_ledger)
    verdict = intake.novelty(capture("author/anything", "a" * 64), shipped, {})
    assert verdict["verdict"] == "INDEX_UNREADABLE", verdict
    assert shipped["sources"] == {str(missing_registry): False, str(missing_ledger): False}
    summary = intake.annotate_novelty([capture("author/anything", "a" * 64)], shipped, {})
    assert summary["dedup_computed"] is False, summary
    assert intake._novelty_exit(summary) == 3


def test_paths_outside_the_checkout_are_reported_not_crashed(tmp_path):
    """--pull-root and --out routinely point at a sibling scratch directory."""
    outside = tmp_path / "scratch" / "capture.json"
    assert intake.display_path(outside) == str(outside)
    inside = pathlib.Path(intake.ROOT) / "replay_catalog" / "submission_artifacts.json"
    assert intake.display_path(inside) == "replay_catalog/submission_artifacts.json"
