"""Contract tests for tools/held_kernel_hash_join.py.

The defect these pin is real and was measured on 2026-09-28: a census that asks "do we hold this
kernel" by comparing a kernel slug against staged file names reported six `false` hints for
aurax7, while five of its payloads had been sitting in the store under their own sha256 since
2026-09-24. Identity is the bytes, and a join that could not fetch something must not be readable
as "nothing is missing".
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tools import held_kernel_hash_join as HJJ

HELD_BYTES = b"print('held agent body')\n"
NEW_BYTES = b"print('a byte nobody staged yet')\n"


def write_census(path: Path, refs: list, provenance: bool = True) -> Path:
    document = {
        "kind": "leaderboard_kernel_join_census",
        "captured_at": "2026-09-28T18:26:34.898913+00:00",
        "source": "python tools/top_tier_kernel_census.py --out ...",
        "released_pool_ceiling": {
            "publishing_authors_inside_band": [
                {"best_rank": 34, "score": 2735.3, "team_name": "Attention Is All You Seed",
                 "kernels": refs},
            ],
        },
    }
    if not provenance:
        document.pop("captured_at")
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def fake_network(monkeypatch, contents: dict, failing=()):
    """Serve pulled notebooks without the network: ref -> bytes, or None for no agent cell."""
    by_folder = {ref.replace("/", "_"): ref for ref in contents}

    def pull_source(ref, pull_root):
        destination = Path(pull_root) / ref.replace("/", "_")
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "kernel.ipynb").write_text("{}", encoding="utf-8")
        if ref in failing:
            return {"returncode": 1, "destination": destination, "stderr": "403", "stdout": ""}
        return {"returncode": 0, "destination": destination, "stderr": "", "stdout": ""}

    def find_notebook(destination):
        notebook = Path(destination) / "kernel.ipynb"
        return notebook if notebook.is_file() else None

    def extract_notebook(notebook, workdir):
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        ref = by_folder[Path(notebook).parent.name]
        if contents[ref] is None:
            return {}
        (workdir / "main.py").write_bytes(contents[ref])
        return {"main.py": "cell"}

    monkeypatch.setattr(HJJ, "pull_source", pull_source)
    monkeypatch.setattr(HJJ, "find_notebook", find_notebook)
    monkeypatch.setattr(HJJ, "extract_notebook", extract_notebook)


def run_join(monkeypatch, tmp_path: Path, refs, contents, failing=()):
    census = write_census(tmp_path / "census.json", refs)
    store = tmp_path / "store"
    store.mkdir()
    (store / "irrelevant-name.py").write_bytes(HELD_BYTES)
    fake_network(monkeypatch, contents, failing)
    out = tmp_path / "join.json"
    code = HJJ.main([
        "--census", str(census), "--max-rank", "100",
        "--pull-root", str(tmp_path / "pulls"), "--store", str(store), "--out", str(out),
    ])
    return code, json.loads(out.read_text(encoding="utf-8"))


def test_a_payload_staged_under_its_own_hash_is_not_reported_missing(monkeypatch, tmp_path):
    refs = ["aurax7/reactive-router", "someone/new-agent", "someone/analysis-only"]
    contents = {refs[0]: HELD_BYTES, refs[1]: NEW_BYTES, refs[2]: None}
    code, document = run_join(monkeypatch, tmp_path, refs, contents)
    summary = document["summary"]
    assert code == 0
    assert summary["HELD_BY_HASH"] == 1, "byte identity, not the staged name, decides"
    assert summary["MISSING_LOADABLE_AGENT"] == 1
    assert summary["NO_LOADABLE_AGENT"] == 1
    held = [r for r in document["rows"] if r["verdict"] == "HELD_BY_HASH"][0]
    assert held["staged_as"] == "irrelevant-name.py"
    assert held["main_sha256"] == hashlib.sha256(HELD_BYTES).hexdigest()


def test_a_ref_that_could_not_be_fetched_is_not_counted_as_held(monkeypatch, tmp_path):
    refs = ["aurax7/reactive-router", "broken/ref"]
    contents = {refs[0]: HELD_BYTES, refs[1]: HELD_BYTES}
    code, document = run_join(monkeypatch, tmp_path, refs, contents, failing=["broken/ref"])
    assert document["summary"]["PULL_ERROR"] == 1
    assert code == 1, "an unfetched notebook cannot support a claim that the pool is complete"


def test_a_script_type_kernel_is_judged_not_called_a_pull_error(monkeypatch, tmp_path):
    """`kernelType: script` kernels download as a single .py, with no notebook to find."""
    ref = "evelyn3976/kaggriculture-v21-public-market-v5"
    census = write_census(tmp_path / "census.json", [ref])
    store = tmp_path / "store"
    store.mkdir()

    def pull_source(_ref, pull_root):
        destination = Path(pull_root)
        destination.mkdir(parents=True, exist_ok=True)
        (destination / (_ref.split("/")[1] + ".py")).write_bytes(NEW_BYTES)
        return {"returncode": 0, "destination": destination, "stderr": "", "stdout": ""}

    monkeypatch.setattr(HJJ, "pull_source", pull_source)
    monkeypatch.setattr(HJJ, "find_notebook", lambda destination: None)
    monkeypatch.setattr(HJJ, "extract_notebook",
                        lambda notebook, workdir: pytest.fail("a script must not be parsed as a notebook"))
    out = tmp_path / "join.json"
    code = HJJ.main(["--census", str(census), "--max-rank", "100",
                     "--pull-root", str(tmp_path / "pulls"), "--store", str(store), "--out", str(out)])
    document = json.loads(out.read_text(encoding="utf-8"))
    assert document["summary"]["MISSING_LOADABLE_AGENT"] == 1
    assert document["summary"]["PULL_ERROR"] == 0
    assert code == 0


def test_staging_writes_the_hash_name_and_refuses_a_half_package(monkeypatch, tmp_path):
    """A sidecar package staged as one file is not the agent, so it must stay unstaged."""
    refs = ["someone/full-agent", "someone/router-plus-tape"]
    census = write_census(tmp_path / "census.json", refs)
    store = tmp_path / "store"
    store.mkdir()
    fake_network(monkeypatch, {refs[0]: NEW_BYTES, refs[1]: NEW_BYTES})

    def extract_with_sidecars(notebook, workdir):
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        (workdir / "main.py").write_bytes(NEW_BYTES)
        if Path(notebook).parent.name == "someone_router-plus-tape":
            (workdir / "actions.json").write_text("{}", encoding="utf-8")
            return {"main.py": "cell", "actions.json": "cell"}
        return {"main.py": "cell"}

    monkeypatch.setattr(HJJ, "extract_notebook", extract_with_sidecars)
    out = tmp_path / "join.json"
    code = HJJ.main(["--census", str(census), "--max-rank", "100", "--stage-unheld",
                     "--pull-root", str(tmp_path / "pulls"), "--store", str(store), "--out", str(out)])
    document = json.loads(out.read_text(encoding="utf-8"))
    staged = sorted(p.name for p in store.glob("*.py"))
    expected = hashlib.sha256(NEW_BYTES).hexdigest()[:12] + ".py"
    assert code == 0
    assert staged == [expected], "a self-contained unheld agent must land under its own hash"
    rows = {r["ref"]: r for r in document["rows"]}
    assert rows[refs[0]].get("staged_now") == expected
    assert "staged_now" not in rows[refs[1]], "the sidecar package was staged as half an agent"


def test_packages_with_the_same_main_file_get_their_own_directory(monkeypatch, tmp_path):
    """Nine blacklions versions ship one 124-byte `main.py` and different sidecars."""
    refs = ["blacklions/v11", "blacklions/v12"]
    census = write_census(tmp_path / "census.json", refs)
    store = tmp_path / "store"
    store.mkdir()
    fake_network(monkeypatch, {refs[0]: HELD_BYTES, refs[1]: HELD_BYTES})

    def extract_packs(notebook, workdir):
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        (workdir / "main.py").write_bytes(HELD_BYTES)
        (workdir / "data.json").write_text("v11" if "v11" in str(notebook) else "v12", encoding="utf-8")
        return {"main.py": "cell", "data.json": "cell"}

    monkeypatch.setattr(HJJ, "extract_notebook", extract_packs)
    out = tmp_path / "join.json"
    code = HJJ.main(["--census", str(census), "--max-rank", "100", "--stage-unheld", "--stage-packs",
                     "--pull-root", str(tmp_path / "pulls"), "--store", str(store), "--out", str(out)])
    document = json.loads(out.read_text(encoding="utf-8"))
    rows = {r["ref"]: r for r in document["rows"]}
    packs = [rows[ref]["staged_pack"] for ref in refs]
    assert code == 0
    assert len(set(packs)) == 2, "identical main.py with different sidecars must not collapse into one pack"
    for ref, pack in zip(refs, packs):
        assert (store / pack / "main.py").read_bytes() == HELD_BYTES
        assert rows[ref]["package_sha256"].startswith(pack)
    # a second pass over the same bytes reuses the directory instead of failing
    code_again = HJJ.main(["--census", str(census), "--max-rank", "100", "--stage-unheld", "--stage-packs",
                           "--pull-root", str(tmp_path / "pulls2"), "--store", str(store),
                           "--out", str(tmp_path / "join2.json")])
    document_again = json.loads((tmp_path / "join2.json").read_text(encoding="utf-8"))
    rows_again = {r["ref"]: r for r in document_again["rows"]}
    assert code_again == 0
    assert all(rows_again[ref].get("staged_pack") in packs for ref in refs)


def test_a_census_without_provenance_is_refused(monkeypatch, tmp_path):
    census = tmp_path / "census.json"
    census.write_text(json.dumps({"kind": "x", "released_pool_ceiling": {}}), encoding="utf-8")
    with pytest.raises(SystemExit) as caught:
        HJJ.main(["--census", str(census), "--max-rank", "10",
                  "--pull-root", str(tmp_path / "pulls"),
                  "--store", str(tmp_path / "store"), "--out", str(tmp_path / "out.json")])
    assert "captured_at" in str(caught.value)
