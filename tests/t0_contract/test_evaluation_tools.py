"""Unit tests for the takeover E1/E2 operational tools (pure functions).

These cover the importable decision logic of:
  * tools/retain_replays.py  -- Hot/Warm/Cold retention (E1)
  * tools/submission_guard.py -- duplicate and restore upload guard (E2)

No test here performs destructive filesystem work: ``retain_replays.plan`` is
invoked against a throwaway ``tmp_path`` tree, and the CLI entrypoints are
exercised only through their pure helpers.
"""
import os
import sys
import json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.retain_replays import list_submission_ids, tier_for, plan  # noqa: E402
from tools.submission_guard import submission_plan  # noqa: E402

FINGERPRINT_OLD = "fingerprint_v1:" + "0" * 16 + ":" + "1" * 16
FINGERPRINT_NEW = "fingerprint_v1:" + "2" * 16 + ":" + "3" * 16


# --------------------------------------------------------------------------- #
# E1: retain_replays.py
# --------------------------------------------------------------------------- #
def test_list_submission_ids_sorts_descending():
    ids = list_submission_ids(os.path.join(ROOT, "replay_catalog", "submissions"))
    # Catalog is non-empty in this repo; ordering must be by integer, newest first.
    assert ids, "expected real catalog ids"
    int_ids = [int(i) for i in ids if i.isdigit()]
    assert int_ids == sorted(int_ids, reverse=True), "must sort newest-first"


def test_list_submission_ids_empty_for_missing_dir(tmp_path):
    assert list_submission_ids(os.path.join(str(tmp_path), "nope")) == []


def test_tier_for_hot_warm_cold():
    ids = ["10", "9", "8", "7", "6", "5", "4"]  # descending
    # hot_n=2 -> 10,9 hot; warm_n=3 -> 8,7,6 warm; 5,4 cold
    assert tier_for("10", ids, hot_n=2, warm_n=3) == "hot"
    assert tier_for("9", ids, hot_n=2, warm_n=3) == "hot"
    assert tier_for("8", ids, hot_n=2, warm_n=3) == "warm"
    assert tier_for("6", ids, hot_n=2, warm_n=3) == "warm"
    assert tier_for("5", ids, hot_n=2, warm_n=3) == "cold"
    assert tier_for("4", ids, hot_n=2, warm_n=3) == "cold"


def test_tier_for_unknown_id_is_coldest():
    # Fallback rank = len(ids); only "cold" when that exceeds hot_n+warm_n.
    ids = ["10", "9", "8", "7", "6", "5"]  # len 6 > hot(2)+warm(3)
    assert tier_for("999", ids, hot_n=2, warm_n=3) == "cold"
    # A fallback rank that still fits inside hot+warm is warm, not cold.
    small = ["10", "9"]
    assert tier_for("999", small, hot_n=2, warm_n=5) == "warm"


def test_plan_tags_tiers_and_keeps_cold_as_compress(tmp_path):
    submissions = os.path.join(str(tmp_path), "submissions")
    catalog = os.path.join(str(tmp_path), "catalog")
    os.makedirs(submissions)
    os.makedirs(catalog)
    # Three submissions; catalog lists all three newest-first.
    for sid in ["3", "2", "1"]:
        os.makedirs(os.path.join(submissions, sid, "episodes"))
        with open(os.path.join(submissions, sid, "episodes", "ep1.json"), "w") as f:
            f.write("{}")
        with open(os.path.join(catalog, sid + ".json"), "w") as f:
            f.write("{}")
    actions = plan(submissions, catalog, hot_n=1, warm_n=1)
    tiers = {a["id"]: a["tier"] for a in actions}
    assert tiers == {"3": "hot", "2": "warm", "1": "cold"}
    by_id = {a["id"]: a for a in actions}
    assert by_id["3"]["action"] == "keep"
    assert by_id["2"]["action"] == "keep"
    assert by_id["1"]["action"] == "compress"
    assert by_id["1"]["episodes"] == ["ep1.json"]


def test_plan_fail_closed_keeps_uncataloged_raw(tmp_path):
    submissions = os.path.join(str(tmp_path), "submissions")
    catalog = os.path.join(str(tmp_path), "catalog")
    os.makedirs(os.path.join(submissions, "999", "episodes"))
    os.makedirs(catalog)
    with open(os.path.join(submissions, "999", "episodes", "ep1.json"), "w") as f:
        f.write("{}")

    row = plan(submissions, catalog)[0]

    assert row["action"] == "keep"
    assert row["catalog_file"] is None
    assert row["protection_reason"] == "uncataloged_raw"


# --------------------------------------------------------------------------- #
# E2: submission_guard.py
# --------------------------------------------------------------------------- #
def test_submission_plan_blocks_when_limit_reached():
    limits = {"numToday": 5, "numAllowedNow": 0, "numTotal": 30}
    r = submission_plan(limits, "challenger", "X", "new", "new-behavior", [], [])
    assert r["allowed"] is False


def test_new_challenger_requires_new_package_and_behavior():
    limits = {"numAllowedNow": 2}
    known = [{"artifact_id": "OLD", "canonical_sha256": "old-sha",
              "behavior_fingerprint": FINGERPRINT_OLD}]
    exact = submission_plan(limits, "challenger", "X", "old-sha",
                            FINGERPRINT_NEW, known, [])
    same_behavior = submission_plan(
        limits, "challenger", "X", "new-sha", FINGERPRINT_OLD, known, [])
    fresh = submission_plan(
        limits, "challenger", "X", "new-sha", FINGERPRINT_NEW, known, [])
    assert exact["allowed"] is False
    assert same_behavior["allowed"] is False
    assert fresh["allowed"] is True


def test_challenger_fingerprint_must_use_fingerprint_v1_grammar():
    """Equality of digests computed under different probe definitions certifies nothing."""
    result = submission_plan(
        {"numAllowedNow": 1}, "challenger", "X", "new-sha", "old-behavior", [], [])
    assert result["allowed"] is False
    assert "fingerprint_v1" in result["reason"]


def test_legacy_registry_fingerprints_are_blind_spots_not_evidence():
    """Bare-hex rows predate fingerprint_v1: they neither block nor certify equality."""
    legacy = "a" * 60
    known = [{"artifact_id": "OLD60", "behavior_fingerprint": legacy}]
    decision = submission_plan(
        {"numAllowedNow": 1}, "challenger", "X", "new-sha", FINGERPRINT_NEW,
        known, [])
    assert decision["allowed"] is True
    assert decision["behavior_dedup_blind_spot_artifact_ids"] == ["OLD60"]


def test_challenger_requires_behavior_fingerprint():
    result = submission_plan(
        {"numAllowedNow": 1}, "challenger", "X", "new-sha", None, [], [])
    assert result["allowed"] is False


def _restore_ok(**extra):
    kwargs = dict(
        confirm_restore=True,
        current_incumbent_artifact_id="INC",
    )
    kwargs.update(extra)
    return kwargs


def test_restore_blocked_when_incumbent_already_in_latest_two():
    result = submission_plan(
        {"numAllowedNow": 1}, "incumbent_restore", "INC", "inc-sha", None,
        [], ["555"], incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3", **_restore_ok())
    assert result["allowed"] is False


def test_restore_blocked_when_no_incumbent_is_designated():
    """A null registry pointer freezes the restore channel on purpose."""
    result = submission_plan(
        {"numAllowedNow": 1}, "incumbent_restore", "INC", "inc-sha", None,
        [], ["NEW"], incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3",
        confirm_restore=True, current_incumbent_artifact_id=None)
    assert result["allowed"] is False
    assert "current_incumbent_artifact_id" in result["reason"]


def test_restore_allowed_only_for_exact_missing_incumbent():
    limits = {"numAllowedNow": 1}
    wrong = submission_plan(
        limits, "incumbent_restore", "INC", "other", None, [], ["NEW"],
        incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3", **_restore_ok())
    exact = submission_plan(
        limits, "incumbent_restore", "INC", "inc-sha", None, [], ["NEW"],
        incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3", **_restore_ok())
    assert wrong["allowed"] is False
    assert exact["allowed"] is True


def test_restore_requires_confirm_flag():
    result = submission_plan(
        {"numAllowedNow": 1}, "incumbent_restore", "INC", "inc-sha", None,
        [], ["NEW"], incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3",
        current_incumbent_artifact_id="INC", confirm_restore=False)
    assert result["allowed"] is False
    assert "confirm-restore" in result["reason"]


def test_restore_rejects_non_current_and_retired_artifacts():
    limits = {"numAllowedNow": 1}
    wrong_id = submission_plan(
        limits, "incumbent_restore", "TOP1", "inc-sha", None,
        [{"artifact_id": "TOP1", "restore_eligible": False, "status": "RETIRED_LEGACY"}],
        ["NEW"], incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3",
        confirm_restore=True, current_incumbent_artifact_id="INC")
    retired = submission_plan(
        limits, "incumbent_restore", "INC", "inc-sha", None,
        [{"artifact_id": "INC", "restore_eligible": False, "status": "RETIRED_LEGACY"}],
        ["NEW"], incumbent_id="555", incumbent_sha256="inc-sha",
        incumbent_sha256_version="v3", **_restore_ok())
    assert wrong_id["allowed"] is False
    assert retired["allowed"] is False


def test_submission_plan_accepts_v3_artifact_identity():
    limits = {"numAllowedNow": 1}
    known = [{
        "artifact_id": "OLD",
        "canonical_sha256": "legacy-sha",
        "canonical_sha256_v1": "v1-sha",
        "canonical_sha256_v2": "v2-sha",
        "canonical_sha256_v3": "v3-sha",
    }]
    fresh = submission_plan(
        limits, "challenger", "X", "new-sha", FINGERPRINT_NEW, known, []
    )
    match = submission_plan(
        limits, "challenger", "X", "v3-sha", FINGERPRINT_NEW, known, []
    )
    assert fresh["allowed"] is True
    assert match["allowed"] is False


def test_submission_plan_accepts_versioned_restore_hashes():
    limits = {"numAllowedNow": 1}
    allowed = submission_plan(
        limits, "incumbent_restore", "INC", "v2-sha", None, [], ["NEW"],
        incumbent_id="555", incumbent_sha256="v2-sha",
        incumbent_sha256_version="v2",
        canonical_sha256_v1="v1-sha", canonical_sha256_v2="v2-sha",
        **_restore_ok(),
    )
    assert allowed["allowed"] is True


def test_restore_rejects_cross_version_hash_match():
    result = submission_plan(
        {"numAllowedNow": 1}, "incumbent_restore", "INC", "v3-sha", None,
        [], ["NEW"], incumbent_id="555", incumbent_sha256="v2-sha",
        incumbent_sha256_version="v2",
        canonical_sha256_v1="v1-sha", canonical_sha256_v2="different-v2",
        **_restore_ok())
    assert result["allowed"] is False


def test_restore_requires_explicit_hash_version():
    result = submission_plan(
        {"numAllowedNow": 1}, "incumbent_restore", "INC", "inc-sha", None,
        [], ["NEW"], incumbent_id="555", incumbent_sha256="inc-sha")
    assert result["allowed"] is False


def test_artifact_registry_contains_audited_full_hashes():
    path = os.path.join(ROOT, "replay_catalog", "submission_artifacts.json")
    with open(path, encoding="utf-8") as handle:
        registry = json.load(handle)
    assert registry["schema_version"] == 1
    # Until 2026-12-02 these two lines pinned `None` and a policy sentence beginning "No named
    # incumbent", which was the right pin while uploads were still live: a half-armed restore path
    # is worse than a frozen one. The competition closed, and the operator designated the byte that
    # produced the displayed score, so the pin moves to the property that still has to hold: whatever
    # is named must be restorable, and the policy must say what the naming is for.
    incumbent = registry["current_incumbent_artifact_id"]
    assert incumbent == "ART-HARVEST-LEDGER-DEADSTOCK-547E5C2E27C4", incumbent
    assert "no further upload follows" in registry["current_incumbent_policy"].lower()
    named_row = next(a for a in registry["artifacts"] if a["artifact_id"] == incumbent)
    assert named_row["restore_eligible"] is True
    assert registry["anchor_submission_ids"]
    assert registry["anchor_captured_at"]
    assert registry["artifacts"]
    top1 = next(a for a in registry["artifacts"]
                if a["artifact_id"] == "ART-TOP1-CAP2")
    assert top1["restore_eligible"] is False
    assert top1["status"] == "RETIRED_LEGACY"
    for artifact in registry["artifacts"]:
        value = artifact["canonical_sha256"]
        assert len(value) == 64
        int(value, 16)
    prod = next(a for a in registry["artifacts"]
                if a["artifact_id"] == "ART-SHIP-MAIN-PRODUCTION")
    assert prod["canonical_sha256_v2"] == "UNVERIFIED_LEGACY"
    assert prod["canonical_sha256_v3"] == prod["canonical_sha256"]
    assert prod["legacy_canonical_sha256_status"] == "UNVERIFIED_LEGACY"
