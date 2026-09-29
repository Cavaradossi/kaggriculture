"""The shipped-bytes fixtures must reproduce the uploaded member bytes, from the working tree.

`src/agent/experiments/fixtures/shipped_bytes/` exists so a fresh clone can rebuild a package that
was actually uploaded. Measured 2026-09-28 with core.autocrlf=true: the committed blob of the in-slot
valve byte is exactly the uploaded member (sha256 prefix 75fa1c89dde4, 1,033,839 B) while the
checked-out copy had 7,053 CRLF pairs and hashed to aa95cf893b35. A rebuild from the checked-out file
would therefore have produced a package that is not the one in the latest-two slots, and nothing in
the suite noticed because no test compared the fixture to the registry.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "src/agent/experiments/fixtures/shipped_bytes"
REGISTRY = ROOT / "replay_catalog/submission_artifacts.json"


def _member_hashes():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    return {r.get("member_main_sha256") or r.get("source_sha256")
            for r in registry["artifacts"] if r.get("artifact_id")}


def test_the_checkout_rule_for_pinned_bytes_is_still_declared():
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "src/agent/experiments/fixtures/shipped_bytes/* -text" in attributes, (
        "without -text, core.autocrlf rewrites the pinned bytes and the fixture no longer "
        "rebuilds the uploaded package")


def test_every_pinned_fixture_is_a_registered_shipped_member():
    members = _member_hashes()
    files = sorted(FIXTURES.glob("*.py"))
    assert files, "the pinned-bytes fixture directory is empty; a claim of recoverability needs bytes"
    for path in files:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert b"\r\n" not in raw, "%s came out of checkout with CRLF" % path.name
        assert digest in members, (
            "%s hashes to %s which is not any registered shipped member, so it cannot rebuild an "
            "uploaded package" % (path.name, digest[:12]))


MEASURED = ROOT / "src/agent/experiments/fixtures/measured_bytes"


def test_measured_bytes_are_pinned_again_their_own_crlf_and_again_their_card():
    """A measured byte must still hash to the prefix its card quotes, and must not be a shipped member.

    I learned this by breaking it: I first pinned the 4.43 challenger under shipped_bytes/, and
    test_every_pinned_fixture_is_a_registered_shipped_member correctly failed, because that directory
    promises "this rebuilds an uploaded package". The challenger has never been uploaded, so it lives
    here instead, under the same no-conversion rule, with its own invariant.
    """
    research = (ROOT / "docs/RESEARCH.md").read_text(encoding="utf-8")
    members = _member_hashes()
    files = sorted(MEASURED.glob("*.py"))
    assert files, "no measured bytes pinned; a card that measures a payload off-disk leaves no reproducible byte"
    for path in files:
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert b"\r\n" not in raw, "%s came out of checkout with CRLF" % path.name
        assert digest not in members, (
            "%s hashes to %s and that IS a registered shipped member; it belongs under shipped_bytes/"
            % (path.name, digest[:12]))
        assert digest[:12] in research, (
            "%s hashes to %s but no card in docs/RESEARCH.md quotes that prefix, so nothing claims this byte"
            % (path.name, digest[:12]))


def test_the_no_conversion_rule_covers_both_pinned_directories():
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    for directory in ("shipped_bytes", "measured_bytes"):
        assert "src/agent/experiments/fixtures/%s/* -text" % directory in attributes, (
            "core.autocrlf would rewrite the pinned bytes in %s" % directory)
