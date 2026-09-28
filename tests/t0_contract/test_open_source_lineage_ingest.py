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


def test_byte_identity_is_caught_against_the_staged_payload_store(tmp_path):
    """Measured 2026-09-28: a notebook re-publishing a payload we already measured was verdicted
    NEW_BYTES_NOT_PREVIOUSLY_HELD, because the only library index was the 22-node lineage graph.
    The staged payload store, not the graph, is what "we already hold this" means."""
    payloads = tmp_path / "payloads"
    payloads.mkdir()
    held = payloads / "deadbeef1234.py"
    held.write_bytes(b"def agent(o, c=None):\n    return {'farmer': ['PASS'], 'hands': [], 'market': []}\n")
    sha = __import__("hashlib").sha256(held.read_bytes()).hexdigest()

    library = ingest.library_identity_index(tmp_path / "no-dag.json", payload_dir=payloads)
    verdict = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": sha},
                             _empty_shipped(), library)
    assert verdict["verdict"] == "ALREADY_IN_LOCAL_LIBRARY"
    assert verdict["matched_channel"] == "content_hash"
    assert verdict["bytes_are_new"] is False
    assert verdict["matched_against"] == ["payloads/deadbeef1234.py"]


def test_a_behaviour_match_is_not_reported_as_a_byte_match(tmp_path):
    """The seed-0 PASS digest can match an older agent while the bytes are genuinely new. That is a
    different claim and a reader has to be able to tell them apart."""
    library = ingest.library_identity_index(tmp_path / "no-dag.json", payload_dir=tmp_path / "none")
    library["digests"]["beef" * 16] = ["dag:source:owner-old"]
    verdict = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": "c" * 64,
                              "identity_probe": {"digest": "beef" * 16}}, _empty_shipped(), library)
    assert verdict["verdict"] == "ALREADY_IN_LOCAL_LIBRARY"
    assert verdict["matched_channel"] == "identity_probe_digest"
    assert verdict["bytes_are_new"] is True


def test_unseen_bytes_still_read_as_new(tmp_path):
    library = ingest.library_identity_index(tmp_path / "no-dag.json", payload_dir=tmp_path / "none")
    verdict = ingest.novelty({"kernel_id": "owner/fresh", "decoded_main_sha256": "d" * 64},
                             _empty_shipped(), library)
    assert verdict["verdict"] == "NEW_BYTES_NOT_PREVIOUSLY_HELD"
