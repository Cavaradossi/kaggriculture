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


PINS = MEASURED / "pins.json"


def check_measured_pins(pins, members, research):
    """Return every way the declared measured-byte roster fails to hold. Empty list means it holds."""
    problems = []
    for pin in pins:
        name = pin.get("file")
        path = MEASURED / name
        if not path.exists():
            problems.append("%s is declared but not on disk" % name)
            continue
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if b"\r\n" in raw:
            problems.append("%s came out of checkout with CRLF" % name)
        if digest != pin.get("sha256"):
            problems.append("%s hashes to %s, roster says %s"
                            % (name, digest[:12], str(pin.get("sha256"))[:12]))
        if digest in members:
            problems.append("%s is a registered shipped member and belongs under shipped_bytes/" % name)
        if digest[:12] not in research:
            problems.append("%s (%s) is quoted by no card in docs/RESEARCH.md" % (name, digest[:12]))
    return problems


def test_the_measured_byte_roster_matches_the_directory():
    """The roster, not "is the directory non-empty", is what makes an off-disk measurement reproducible.

    The old assertion was `assert files`, which a byte promotion silently breaks: `36812d632b18` was
    uploaded on 2026-09-29, so its pin had to move to shipped_bytes/, and "the directory is empty" became
    a false report about the research rather than a real defect. A declared roster is stronger: it names
    every byte a card measures off-disk, so a missing file, a stale hash, a promoted byte left behind, or
    a pin no card quotes each fail on their own.
    """
    pins = json.loads(PINS.read_text(encoding="utf-8"))["pins"]
    research = (ROOT / "docs/RESEARCH.md").read_text(encoding="utf-8")
    assert check_measured_pins(pins, _member_hashes(), research) == []
    assert {path.name for path in MEASURED.glob("*.py")} == {pin["file"] for pin in pins}, (
        "a .py file sits in measured_bytes/ without a roster entry, or an entry has no file")


def test_a_stale_or_promoted_or_unquoted_measured_pin_is_reported(tmp_path):
    """Each way the promise can break must be visible, otherwise the roster is decoration."""
    (MEASURED / "roster_probe.py").write_bytes(b"x = 1\n")
    try:
        digest = hashlib.sha256(b"x = 1\n").hexdigest()
        shipped = {digest}
        assert any("shipped member" in problem for problem in
                   check_measured_pins([{"file": "roster_probe.py", "sha256": digest}], shipped, digest))
        assert any("not on disk" in problem for problem in
                   check_measured_pins([{"file": "roster_missing.py", "sha256": "0" * 64}], set(), "abc"))
        assert any("hashes to" in problem for problem in
                   check_measured_pins([{"file": "roster_probe.py", "sha256": "0" * 64}], set(), digest))
        assert any("no card" in problem for problem in
                   check_measured_pins([{"file": "roster_probe.py", "sha256": digest}], set(), "nothing"))
    finally:
        (MEASURED / "roster_probe.py").unlink()



def test_the_no_conversion_rule_covers_both_pinned_directories():
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    for directory in ("shipped_bytes", "measured_bytes"):
        assert "src/agent/experiments/fixtures/%s/* -text" % directory in attributes, (
            "core.autocrlf would rewrite the pinned bytes in %s" % directory)
