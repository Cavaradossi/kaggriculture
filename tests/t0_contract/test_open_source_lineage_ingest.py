from tools.open_source_lineage_ingest import slug_dir
from tools import open_source_lineage_ingest as ingest

import pytest


def test_slug_dir_is_path_safe():
    assert slug_dir("owner/kaggriculture-v41") == "owner__kaggriculture-v41"
    assert "/" not in slug_dir("owner/kaggriculture-v41")


@pytest.mark.parametrize("returncode, extracted", [(1, {}), (0, {})])
def test_failed_refresh_never_probes_previous_extraction(tmp_path, monkeypatch, returncode, extracted):
    monkeypatch.setattr(ingest, "ROOT", tmp_path)
    source = "owner/agent"
    old_extract = tmp_path / "extracted" / slug_dir(source)
    old_extract.mkdir(parents=True)
    (old_extract / "main.py").write_text("old version", encoding="utf-8")
    pull = tmp_path / "pull"
    pull.mkdir()
    (pull / "agent.ipynb").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(ingest, "pull_source", lambda *_: {
        "destination": pull, "captured_at": "2026-09-14T00:00:00Z",
        "command": "test", "returncode": returncode, "stdout": "", "stderr": "",
    })
    monkeypatch.setattr(ingest, "extract_notebook", lambda *_: extracted)
    def unexpected_probe(*_args, **_kwargs):
        pytest.fail("stale source was executed")
    monkeypatch.setattr(ingest, "fingerprint_vs_pass", unexpected_probe)
    record = ingest.ingest_source(source, pull, tmp_path / "extracted", True)
    assert record["extract_path"] is None
    assert record["decoded_main_sha256"] is None
    assert record["extracted_files"] == []
    assert record["identity_probe"] is None
    assert (old_extract / "main.py").read_text() == "old version"


def test_each_pull_uses_an_empty_capture_directory(tmp_path, monkeypatch):
    destinations = []
    def fake_run(command, **kwargs):
        from pathlib import Path
        from types import SimpleNamespace
        destination = Path(command[command.index("-p") + 1])
        assert not list(destination.iterdir())
        (destination / "agent.ipynb").write_text("{}")
        destinations.append(destination)
        return SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(ingest.subprocess, "run", fake_run)
    ingest.pull_source("owner/agent", tmp_path)
    ingest.pull_source("owner/agent", tmp_path)
    assert len(set(destinations)) == 2
