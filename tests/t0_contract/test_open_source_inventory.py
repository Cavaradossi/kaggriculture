import json
import importlib.util
from pathlib import Path


spec = importlib.util.spec_from_file_location(
    "audit_open_source", Path(__file__).resolve().parents[2] / "tools/audit_open_source.py"
)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_inventory_preserves_original_and_never_executes(tmp_path):
    folder = tmp_path / "destbreso__x-ray-your-agent"
    folder.mkdir()
    notebook = folder / "original.ipynb"
    original = json.dumps({"nbformat": 4, "metadata": {}, "cells": [
        {"cell_type": "code", "source": ["raise RuntimeError('must not run')"]}
    ]}).encode()
    notebook.write_bytes(original)
    record = audit.inventory_local("destbreso/x-ray-your-agent", tmp_path)
    assert notebook.read_bytes() == original
    assert record["download_command"] is None
    assert record["page_updated_at"] is None
    assert "must not run" in (tmp_path / record["extracted"]["path"]).read_text()


def test_manifest_append_preserves_previous_bytes_and_sources(tmp_path):
    original = b'{"sources": [{"source": "old", "status": "error"}]}'
    path = tmp_path / "manifest.json"
    path.write_bytes(original)
    audit.save_manifest(tmp_path, [{"source": "new"}])
    audit.save_manifest(tmp_path, [{"source": "new", "status": "retry"}])
    assert [r["source"] for r in json.loads(path.read_text())["sources"]] == ["old", "new", "new"]
    assert original in [p.read_bytes() for p in (tmp_path / "manifest_history").glob("*.json")]
