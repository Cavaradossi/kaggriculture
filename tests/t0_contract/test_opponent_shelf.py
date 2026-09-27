"""Opponent shelf catalog: hash pins, append-only rows, uncataloged mains fail."""
from __future__ import annotations

import json
import base64
import gzip
import zlib
import hashlib
from copy import deepcopy
from pathlib import Path

import pytest

from tools import opponent_shelf as shelf

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "replay_catalog" / "opponent_shelf.json"
MANIFEST = ROOT / "tests" / "fixtures" / "submissions" / "manifest.json"
GIT_IDS = ("king-buy30", "tschinkel-router", "q32-buy32-hold5", "buy16-hold0")


def load_shelf():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def test_git_rows_match_pinned_bytes():
    document = load_shelf()
    by_id = {row["agent_id"]: row for row in document["agents"]}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["sources"]
    for agent_id, fixture_name in (
        ("king-buy30", "king"),
        ("tschinkel-router", "tschinkel"),
    ):
        row = by_id[agent_id]
        path = ROOT / row["path"]
        assert shelf.sha256_file(path) == row["source_sha256"]
        assert row["source_sha256"] == manifest[fixture_name]["source_sha256"]
        assert row["kind"] == "file"
        for key in shelf.REQUIRED:
            assert row.get(key)
    for agent_id in ("q32-buy32-hold5", "buy16-hold0"):
        row = by_id[agent_id]
        path = ROOT / row["path"]
        assert path.is_file()
        assert shelf.sha256_file(path) == row["source_sha256"]
        assert "tests/fixtures/opponents/" in row["path"]


def test_king_and_tschinkel_are_references_not_copies():
    document = load_shelf()
    by_id = {row["agent_id"]: row for row in document["agents"]}
    assert by_id["king-buy30"]["path"] == "tests/fixtures/submissions/king/main.py"
    assert by_id["tschinkel-router"]["path"] == "tests/fixtures/submissions/tschinkel/main.py"
    opponent_mains = list((ROOT / "tests/fixtures/opponents").rglob("main.py"))
    names = {path.parent.name for path in opponent_mains}
    assert "king" not in names and "tschinkel" not in names


def test_default_audit_passes_without_research_cache():
    failures = shelf.audit(load_shelf(), include_untracked=False)
    assert failures == []


def test_uncataloged_opponent_main_fails(tmp_path):
    known = tmp_path / "tests" / "fixtures" / "opponents" / "known"
    known.mkdir(parents=True)
    (known / "main.py").write_text("def agent(o, c): return {}\n", encoding="utf-8")
    stray = tmp_path / "tests" / "fixtures" / "opponents" / "stray"
    stray.mkdir(parents=True)
    (stray / "main.py").write_text("def agent(o, c): return {}\n", encoding="utf-8")
    digest = shelf.sha256_file(known / "main.py")
    document = {
        "agents": [{
            "agent_id": "known",
            "kind": "file",
            "path": "tests/fixtures/opponents/known/main.py",
            "source_sha256": digest,
            "captured_at": "2026-09-10T00:00:00+08:00",
            "source": "unit test",
        }]
    }
    failures = shelf.audit(
        document,
        include_untracked=False,
        opponents_dir=tmp_path / "tests" / "fixtures" / "opponents",
        root=tmp_path,
    )
    assert any("uncataloged opponent main.py: tests/fixtures/opponents/stray/main.py" in item
               for item in failures)


def test_hash_drift_fails(tmp_path):
    document = deepcopy(load_shelf())
    document["agents"][0]["source_sha256"] = "0" * 64
    failures = shelf.audit(document, include_untracked=False)
    assert any("hash drift: king-buy30" in item for item in failures)


def test_append_rejects_existing_id_and_does_not_rewrite():
    document = deepcopy(load_shelf())
    original = json.dumps(document["agents"][0], sort_keys=True)
    row = deepcopy(document["agents"][0])
    row["source_sha256"] = "a" * 64
    with pytest.raises(ValueError, match="already present"):
        shelf.append_row(document, row)
    assert json.dumps(document["agents"][0], sort_keys=True) == original
    fresh = {
        "agent_id": "tmp-new-agent",
        "kind": "file",
        "path": "tests/fixtures/opponents/buy16-hold0/main.py",
        "source_sha256": "b" * 64,
        "captured_at": "2026-09-10T00:00:00+08:00",
        "source": "unit test",
    }
    shelf.append_row(document, fresh)
    assert document["agents"][-1]["agent_id"] == "tmp-new-agent"
    assert json.dumps(document["agents"][0], sort_keys=True) == original


def test_research_untracked_missing_is_skipped_unless_flag(tmp_path):
    document = deepcopy(load_shelf())
    document["agents"].append({
        "agent_id": "oss-missing-example",
        "kind": "research_untracked",
        "path": ".research/open_source/extracted_agents/oss-missing-example/main.py",
        "source_sha256": "c" * 64,
        "captured_at": "2026-09-10T00:00:00+08:00",
        "source": "unit test placeholder",
        "optional_in_ci": True,
    })
    assert shelf.audit(document, include_untracked=False) == []
    failures = shelf.audit(document, include_untracked=True)
    assert any("missing file" in item for item in failures)


def test_gitignored_ipynb_is_not_uncataloged_main():
    failures = shelf.audit(load_shelf(), include_untracked=False)
    assert not any(".ipynb" in item for item in failures)
    assert not any("open_source" in item and "uncataloged" in item for item in failures)


def _write_notebook(path, source):
    path.write_text(
        json.dumps(
            {
                "nbformat": 4,
                "nbformat_minor": 5,
                "metadata": {},
                "cells": [
                    {
                        "cell_type": "code",
                        "metadata": {},
                        "execution_count": None,
                        "outputs": [],
                        "source": source,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


def test_extract_notebook_supports_literal_source_bytes(tmp_path):
    main = b"def agent(observation, configuration):\n    return {}\n"
    digest = shelf.sha256_bytes(main)
    source = (
        f"EXPECTED_MAIN_SHA256 = '{digest}'\n"
        "SOURCE_BYTES = b''.join((\n"
        f"    {main[:20]!r},\n"
        f"    {main[20:]!r},\n"
        "))\n"
        "Path('main.py').write_bytes(SOURCE_BYTES)\n"
    )
    notebook = tmp_path / "source-bytes.ipynb"
    dest = tmp_path / "out"
    _write_notebook(notebook, source)

    written = shelf.extract_notebook(notebook, dest)

    assert written["main.py"] == "source_bytes"
    assert (dest / "main.py").read_bytes() == main


def test_extract_notebook_rejects_source_bytes_hash_mismatch(tmp_path):
    source = (
        "EXPECTED_MAIN_SHA256 = '" + ("0" * 64) + "'\n"
        "SOURCE_BYTES = b\"def agent(observation, configuration):\\n    return {}\\n\"\n"
    )
    notebook = tmp_path / "bad-source-bytes.ipynb"
    _write_notebook(notebook, source)

    with pytest.raises(ValueError, match="SOURCE_BYTES main.py SHA256 mismatch"):
        shelf.extract_notebook(notebook, tmp_path / "out")


def test_extract_notebook_supports_b85_gzip_source(tmp_path):
    main = b"def agent(observation, configuration):\n    return {}\n"
    encoded = base64.b85encode(gzip.compress(main, mtime=0)).decode("ascii")
    source = (
        f"SOURCE_SHA256 = '{hashlib.sha256(main).hexdigest()}'\n"
        f"SOURCE_B85 = '{encoded}'\n"
        "source = gzip.decompress(base64.b85decode(SOURCE_B85))\n"
        "Path('main.py').write_bytes(source)\n"
    )
    notebook = tmp_path / "b85-source.ipynb"
    dest = tmp_path / "out"
    _write_notebook(notebook, source)

    written = shelf.extract_notebook(notebook, dest)

    assert written["main.py"] == "encoded_source"
    assert (dest / "main.py").read_bytes() == main


def test_extract_notebook_rejects_encoded_source_hash_mismatch(tmp_path):
    main = b"def agent(observation, configuration):\n    return {}\n"
    encoded = base64.b85encode(gzip.compress(main, mtime=0)).decode("ascii")
    source = (
        "SOURCE_SHA256 = '" + ("0" * 64) + "'\n"
        f"SOURCE_B85 = '{encoded}'\n"
    )
    notebook = tmp_path / "bad-b85-source.ipynb"
    _write_notebook(notebook, source)

    with pytest.raises(ValueError, match="encoded source main.py SHA256 mismatch"):
        shelf.extract_notebook(notebook, tmp_path / "out")


def test_extract_all_does_not_reuse_stale_output_when_source_is_missing(tmp_path, monkeypatch):
    stale = tmp_path / "extracted" / "stale-agent"
    stale.mkdir(parents=True)
    (stale / "main.py").write_text(
        "def agent(observation, configuration):\n    return {}\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(shelf, "EXTRACT_ROOT", tmp_path / "extracted")
    monkeypatch.setattr(
        shelf,
        "EXTRACT_SOURCES",
        [{
            "agent_id": "stale-agent",
            "notebook": tmp_path / "missing.ipynb",
            "source": "unit test missing source",
            "aliases": [],
        }],
    )
    document = {"agents": []}

    updated, results = shelf.extract_all(document=document, captured_at="2026-09-16T00:00:00+00:00")

    assert updated["agents"] == []
    assert results == [{
        "agent_id": "stale-agent",
        "written": {},
        "used": None,
        "ok": False,
        "action": "not_loadable",
        "reason": "no source file produced a standalone main.py with def agent",
    }]


def test_extract_notebook_recovers_an_agent_embedded_under_another_variable_name(tmp_path):
    """2026-09-27: three public notebooks were reported as having no agent at all.

    The shipped cell is ``source = zlib.decompress(base64.b85decode(PAYLOAD))`` with the
    author's own ``EXPECTED_MAIN_SHA256`` check, and the entry is deliberately not named
    ``agent`` because Kaggle runs the last callable in main.py. Both facts have to survive
    extraction.
    """
    main = b"def _host(obs):\n    return {}\n\n\ndef _cx_agent(obs, cfg=None):\n    return _host(obs)\n"
    encoded = base64.b85encode(zlib.compress(main, 9)).decode("ascii")
    source = (
        "import base64, hashlib, zlib\n"
        f"EXPECTED_MAIN_SHA256 = '{hashlib.sha256(main).hexdigest()}'\n"
        f"PAYLOAD = '{encoded}'\n"
        "source = zlib.decompress(base64.b85decode(PAYLOAD))\n"
        "assert hashlib.sha256(source).hexdigest() == EXPECTED_MAIN_SHA256\n"
        "Path('main.py').write_bytes(source)\n"
    )
    notebook = tmp_path / "order-book.ipynb"
    dest = tmp_path / "out"
    _write_notebook(notebook, source)

    written = shelf.extract_notebook(notebook, dest)

    assert written["main.py"] == "encoded_source"
    assert (dest / "main.py").read_bytes() == main


def test_extract_notebook_keeps_a_route_tape_out_of_the_agent_slot(tmp_path):
    """A decoded blob that defines nothing is data, whatever wrapper produced it."""
    tape = json.dumps({"plans": [[["PASS"]]]}).encode("utf-8")
    encoded = base64.b85encode(zlib.compress(tape, 9)).decode("ascii")
    source = (
        "import base64, zlib\n"
        f"PAYLOAD = '{encoded}'\n"
        "data = zlib.decompress(base64.b85decode(PAYLOAD))\n"
        "Path('actions.json').write_bytes(data)\n"
    )
    notebook = tmp_path / "tape-only.ipynb"
    dest = tmp_path / "out"
    _write_notebook(notebook, source)

    written = shelf.extract_notebook(notebook, dest)

    assert "main.py" not in written
