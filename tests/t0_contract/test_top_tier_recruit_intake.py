"""Contract tests for the recruitment intake. The pulls are network work; these are not.

They cover the parts that decide whether a candidate is admitted: the spec split, the
hash book that decides "already held", and the load probe that decides "this is an agent".
"""
from __future__ import annotations

import hashlib
import tarfile
import tempfile
from pathlib import Path

import pytest

from tools.top_tier_recruit_intake import (
    hashes_we_already_hold, loads_in_isolated_interpreter, parse_candidate_spec,
)

ROOT = Path(__file__).resolve().parents[2]


def test_a_candidate_spec_needs_both_halves():
    assert parse_candidate_spec("arm_a::aurax7/kaggriculture-reactive-router") == (
        "arm_a", "aurax7/kaggriculture-reactive-router")


@pytest.mark.parametrize("bad", ["just-a-name", "arm::", "::ref", "a::b::c"])
def test_a_malformed_candidate_spec_is_refused(bad):
    with pytest.raises(ValueError, match="ARM_NAME::OWNER/SLUG"):
        parse_candidate_spec(bad)


def test_the_load_probe_reports_a_module_that_does_not_import():
    broken = broken_target()
    verdict = loads_in_isolated_interpreter(broken)
    assert verdict["loads"] is False and "SyntaxError" in verdict["reason"]


def test_the_load_probe_finds_the_agent_binding_and_notes_the_others(tmp_path):
    module = tmp_path / "main.py"
    module.write_text("def helper():\n    return 1\n\n\ndef agent(obs, config):\n"
                      "    return 'noop'\n", encoding="utf-8")
    verdict = loads_in_isolated_interpreter(module)
    assert verdict["loads"] is True and verdict["defines_agent"] is True
    assert "helper" in verdict["module_level_callables"]


def broken_target():
    directory = Path(tempfile.mkdtemp())
    handle = directory / "main.py"
    handle.write_text("def agent(:\n    pass\n", encoding="utf-8")
    return handle


def test_the_hash_book_knows_the_archives_and_fixtures_we_already_carry():
    held = hashes_we_already_hold(["deadbeefdeadbeef"])
    assert any(token.startswith("deadbeef") for token in held)
    with tarfile.open(ROOT / "dist" / "oss-refresh-20260922" / "pipe18.tar.gz", "r:gz") as archive:
        reference_member = hashlib.sha256(archive.extractfile("main.py").read()).hexdigest()
    assert reference_member in held, "the reference package must count as already held"
    fixture = hashlib.sha256(
        (ROOT / "tests" / "fixtures" / "opponents" / "king-buy30-sell25" / "main.py")
        .read_bytes()).hexdigest()
    assert fixture in held, "a committed examiner fixture must count as already held"
