import hashlib
import json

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
    environments = []

    def fake_run(command, **kwargs):
        from pathlib import Path
        from types import SimpleNamespace
        destination = Path(command[command.index("-p") + 1])
        assert not list(destination.iterdir())
        (destination / "agent.ipynb").write_text("{}")
        destinations.append(destination)
        environments.append(kwargs.get("env"))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    # The executable is resolved by the shared helper rather than a hard-coded `.venv` path, which is
    # what lets intake run from a linked worktree at all. Substituting the helper keeps this test
    # about the capture directory instead of about whether kaggle.exe exists on this machine.
    monkeypatch.setattr(ingest, "kaggle_executable", lambda: "kaggle")
    monkeypatch.setattr(ingest.subprocess, "run", fake_run)
    ingest.pull_source("owner/agent", tmp_path)
    ingest.pull_source("owner/agent", tmp_path)
    assert len(set(destinations)) == 2
    # The proxy workaround belongs on every Kaggle child process, and tools/kaggle_cli.py documents
    # itself as the only place allowed to set it; a pull that bypassed it would reset TLS here.
    assert all(env and env.get("NO_PROXY") == "*" for env in environments)


def test_the_pull_path_shares_the_kaggle_lookup_and_proxy_setting():
    from tools import kaggle_cli

    assert ingest.kaggle_executable is kaggle_cli.kaggle_executable
    assert ingest.kaggle_env is kaggle_cli.kaggle_env


def _empty_shipped():
    # A shipped index with any content at all, so novelty does not bail out with INDEX_UNREADABLE.
    return {"hashes": {"a" * 64: ["registry:ART-OTHER"]}, "upstream_slugs": {}, "sources": {}}


AGENT = b"""def agent(o, c=None):
    return {'farmer': ['PASS'], 'hands': [], 'market': []}
"""
AGENT_SHA = hashlib.sha256(AGENT).hexdigest()


def test_the_novelty_verdict_is_frozen_to_the_graph_not_the_growing_payload_store(tmp_path):
    """Measured 2026-09-28: pointing the verdict itself at the live payload directory silently
    reclassified two 09-26 arrivals from new to already-held, because we had measured them since.
    "Was this new at capture" must not move when the store grows, so the store is reported
    alongside the verdict rather than feeding it."""
    payloads = tmp_path / "payloads"
    payloads.mkdir()
    (payloads / ("%s.py" % AGENT_SHA[:12])).write_bytes(AGENT)
    library = ingest.library_identity_index(tmp_path / "no-dag.json")

    verdict = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": AGENT_SHA},
                             _empty_shipped(), library, payload_dir=payloads)
    assert verdict["verdict"] == "NEW_BYTES_NOT_PREVIOUSLY_HELD", verdict
    assert verdict["measured_since_capture_in_payload_store"] == ["payloads/%s.py" % AGENT_SHA[:12]]

    unmeasured = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": "e" * 64},
                                _empty_shipped(), library, payload_dir=payloads)
    assert unmeasured["measured_since_capture_in_payload_store"] == []


def test_a_byte_match_in_the_graph_says_so_on_its_own_channel(tmp_path):
    dag = tmp_path / "dag.json"
    dag.write_text(json.dumps({"nodes": [{"id": "old", "main_sha256": AGENT_SHA}]}), encoding="utf-8")
    library = ingest.library_identity_index(dag)
    verdict = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": AGENT_SHA},
                             _empty_shipped(), library, payload_dir=None)
    assert verdict["verdict"] == "ALREADY_IN_LOCAL_LIBRARY"
    assert verdict["matched_channel"] == "content_hash"
    assert verdict["bytes_are_new"] is False


def test_a_behaviour_match_is_not_reported_as_a_byte_match(tmp_path):
    """The seed-0 PASS digest can match an older agent while the bytes are genuinely new. That is a
    different claim and a reader has to be able to tell them apart."""
    library = ingest.library_identity_index(tmp_path / "no-dag.json")
    library["digests"]["beef" * 16] = ["dag:source:owner-old"]
    verdict = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": "c" * 64,
                              "identity_probe": {"digest": "beef" * 16}},
                             _empty_shipped(), library, payload_dir=None)
    assert verdict["verdict"] == "ALREADY_IN_LOCAL_LIBRARY"
    assert verdict["matched_channel"] == "identity_probe_digest"
    assert verdict["bytes_are_new"] is True
