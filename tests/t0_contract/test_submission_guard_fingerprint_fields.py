"""Behavior dedup must consult whichever field holds a fingerprint in v1 grammar.

tools/submission_guard.py compares fingerprints only in fingerprint_v1 grammar, so
rows registered before tools/fingerprint_v1.py existed were invisible to the
equivalence test. They are made comparable by recording a recomputed value in
behavior_fingerprint_v1 while keeping the legacy attestation untouched.
"""
import json
import os

import pytest

from tools.submission_guard import comparable_fingerprint, submission_plan

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGISTRY = os.path.join(ROOT, "replay_catalog", "submission_artifacts.json")

V1_A = "fingerprint_v1:aaaaaaaabbbbbbbb:ccccccccdddddddd"
V1_B = "fingerprint_v1:1111222233334444:5555666677778888"
LEGACY = "probe_seed0:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"


def plan(role, fingerprint, artifacts):
    return submission_plan({"numAllowedNow": 3}, role, "ART-NEW", "c" * 64,
                           fingerprint, artifacts, ["1", "2"])


def challenger(artifacts):
    return plan("challenger", V1_A, artifacts)


def test_a_recomputed_v1_field_blocks_a_behavior_duplicate():
    row = {"artifact_id": "ART-OLD", "behavior_fingerprint": LEGACY,
           "behavior_fingerprint_v1": V1_A}
    verdict = challenger([row])
    assert verdict["allowed"] is False
    assert verdict["reason"] == "challenger behavior fingerprint matches a prior artifact"
    assert verdict["duplicate_artifact_ids"] == ["ART-OLD"]


def test_a_legacy_probe_string_alone_still_certifies_nothing():
    row = {"artifact_id": "ART-OLD", "behavior_fingerprint": LEGACY}
    verdict = challenger([row])
    assert verdict["allowed"] is True
    assert verdict["behavior_dedup_blind_spot_artifact_ids"] == ["ART-OLD"]


def test_a_row_with_no_fingerprint_field_counts_as_a_blind_spot():
    """The blind-spot list used to be built from rows that had a fingerprint string,
    so a row with no field at all vanished from it and the gate looked better informed
    than it was."""
    verdict = challenger([{"artifact_id": "ART-NONE"},
                          {"artifact_id": "ART-LEGACY", "behavior_fingerprint": LEGACY}])
    assert set(verdict["behavior_dedup_blind_spot_artifact_ids"]) == {"ART-NONE", "ART-LEGACY"}


def test_the_v1_field_wins_when_the_two_fields_disagree():
    row = {"artifact_id": "ART-OLD", "behavior_fingerprint": LEGACY,
           "behavior_fingerprint_v1": V1_B}
    assert comparable_fingerprint(row) == V1_B
    assert challenger([row])["allowed"] is True


def test_a_v1_grammar_legacy_field_is_read_without_the_new_key():
    row = {"artifact_id": "ART-NEW-STYLE", "behavior_fingerprint": V1_A}
    assert comparable_fingerprint(row) == V1_A
    assert challenger([row])["allowed"] is False


@pytest.mark.skipif(not os.path.isfile(REGISTRY), reason="register not present")
def test_the_shipped_register_has_only_the_lost_packages_left_uncomparable():
    """Six lineages have no retained bytes anywhere, so no probe can ever be
    recomputed for them; every other row must stay comparable."""
    with open(REGISTRY, encoding="utf-8") as handle:
        rows = json.load(handle)["artifacts"]
    uncomparable = sorted(a["artifact_id"] for a in rows
                          if comparable_fingerprint(a) is None)
    assert len(uncomparable) == 6, uncomparable
    assert all(not a.get("behavior_fingerprint_v1") for a in rows
               if a["artifact_id"] in uncomparable)


def restore(incumbent_sha256, version):
    """One restore decision with a deliberate incumbent hash, so the refusal text can be read."""
    row = {"artifact_id": "ART-HELD", "restore_eligible": True, "status": "COMPLETE"}
    return submission_plan({"numAllowedNow": 3}, "incumbent_restore", "ART-HELD", "c" * 64,
                           V1_A, [row], ["1", "2"],
                           incumbent_id="ART-HELD", incumbent_sha256=incumbent_sha256,
                           incumbent_sha256_version=version,
                           canonical_sha256_v1="e" * 64, canonical_sha256_v2="f" * 64,
                           confirm_restore=True, current_incumbent_artifact_id="ART-HELD")


def test_a_wrong_incumbent_hash_names_the_version_and_the_value_that_was_expected():
    """Measured 2026-09-29 while rehearsing the deadline restore.

    Passing the registry's `package_sha256` (the raw tarball hash) instead of `canonical_sha256_v3`
    produced `restore package does not match the frozen incumbent`, which does not say that two
    different hash families are being compared or which value the guard wanted. The operator would
    have met that message with no way to tell a wrong field from a wrong package, at the deadline,
    with the submission limit burning. The refusal must therefore quote the version and the expected
    prefix, and the pass-through case must stay allowed.
    """
    wrong = restore("a" * 64, "v3")
    assert wrong["allowed"] is False
    assert "v3" in wrong["reason"]
    assert "c" * 8 in wrong["reason"], wrong["reason"]
    assert restore("c" * 64, "v3")["allowed"] is True
    assert "v1" in restore("a" * 64, "v1")["reason"]
