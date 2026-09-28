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
