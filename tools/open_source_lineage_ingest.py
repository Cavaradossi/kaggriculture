"""Pull, extract, and fingerprint public Kaggriculture notebooks.

The tool never executes notebook cells. It only asks Kaggle for the notebook
bytes, extracts standalone agent files using the repository's static extractor,
hashes payloads, and optionally runs a seed-0 PASS identity probe on extracted
agents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESEARCH_ROOT = ROOT / ".research" / "open_source"
DEFAULT_EXTRACT_ROOT = DEFAULT_RESEARCH_ROOT / "extracted_agents"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import fingerprint_vs_pass  # noqa: E402
from tools.kaggle_cli import kaggle_env, kaggle_executable  # noqa: E402
from tools.opponent_shelf import extract_notebook  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slug_dir(source: str) -> str:
    return source.replace("/", "__").replace(" ", "_")


def find_notebook(path: Path) -> Path | None:
    notebooks = sorted(path.glob("*.ipynb"))
    if len(notebooks) == 1:
        return notebooks[0]
    return None


def maybe_metadata(path: Path) -> dict:
    metadata = path / "kernel-metadata.json"
    if not metadata.is_file():
        return {}
    try:
        return json.loads(metadata.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        return {"metadata_error": "invalid_json"}


def pull_source(source: str, pull_root: Path) -> dict:
    # A failed refresh must never inherit a previous notebook/version.
    source_root = pull_root / slug_dir(source)
    source_root.mkdir(parents=True, exist_ok=True)
    destination = Path(tempfile.mkdtemp(prefix="capture-", dir=source_root))
    # One executable lookup and one proxy setting, both owned by tools/kaggle_cli.py. Inlining
    # `ROOT/.venv/Scripts/kaggle.exe` here made intake unusable from a linked worktree (no .venv of
    # its own), and the bare "kaggle" fallback then died with a WinError 2 traceback instead of a
    # record; this call also had no NO_PROXY, which the CLI module documents as mandatory.
    command = [kaggle_executable(), "kernels", "pull", source, "-p", str(destination), "-m"]
    captured_at = utc_now()
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=kaggle_env(),
        timeout=120,
    )
    return {
        "destination": destination,
        "captured_at": captured_at,
        "command": " ".join(command),
        "returncode": result.returncode,
        "stdout": result.stdout[-2000:],
        "stderr": result.stderr[-4000:],
    }


def ingest_source(source: str, pull_root: Path, extract_root: Path, probe: bool) -> dict:
    pull = pull_source(source, pull_root)
    destination = pull["destination"]
    source_extract_root = extract_root / slug_dir(source)
    source_extract_root.mkdir(parents=True, exist_ok=True)
    extract_dest = Path(tempfile.mkdtemp(prefix="capture-", dir=source_extract_root))
    notebook = find_notebook(destination)
    extracted: dict[str, str] = {}
    status = "pulled"
    if pull["returncode"] != 0:
        status = "pull_error"
    elif notebook is None:
        status = "no_single_notebook"
    else:
        extracted = extract_notebook(notebook, extract_dest)
        if not extracted:
            status = "no_agent_extracted"
    files = []
    for path in sorted(destination.rglob("*")):
        if path.is_file():
            files.append({
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            })
    extracted_files = []
    for name in sorted(extracted):
        path = extract_dest / name
        if path.is_file():
            extracted_files.append({
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "extract_kind": extracted.get(path.name),
            })
    main_path = extract_dest / "main.py"
    probe_result = None
    main_available = "main.py" in extracted and main_path.is_file()
    if probe and main_available:
        try:
            probe_result = fingerprint_vs_pass(str(main_path), seed=0)
        except Exception as exc:  # pragma: no cover - exercised by CLI use
            probe_result = {"status": "PROBE_ERROR", "error": repr(exc)}
    main_sha = sha256_file(main_path) if main_available else None
    return {
        "kernel_id": source,
        "kind": "oss_notebook_capture",
        "captured_at": pull["captured_at"],
        "source": pull["command"],
        "source_url": f"https://www.kaggle.com/code/{source}",
        "status": status,
        "returncode": pull["returncode"],
        "stdout_tail": pull["stdout"],
        "stderr_tail": pull["stderr"],
        "metadata": maybe_metadata(destination),
        "notebook_sha256": sha256_file(notebook) if notebook and notebook.is_file() else None,
        "decoded_main_sha256": main_sha,
        "extract_path": main_path.relative_to(ROOT).as_posix() if main_available else None,
        "files": files,
        "extracted_files": extracted_files,
        "identity_probe": probe_result,
        "lineage_status": "UNCLASSIFIED_PENDING_DEDUP",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", required=True)
    parser.add_argument("--pull-root", type=Path, required=True)
    parser.add_argument("--extract-root", type=Path, default=DEFAULT_EXTRACT_ROOT)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()

    pull_root = args.pull_root if args.pull_root.is_absolute() else ROOT / args.pull_root
    extract_root = args.extract_root if args.extract_root.is_absolute() else ROOT / args.extract_root
    out = args.out if args.out.is_absolute() else ROOT / args.out
    pull_root.mkdir(parents=True, exist_ok=True)
    extract_root.mkdir(parents=True, exist_ok=True)
    records = [ingest_source(source, pull_root, extract_root, args.probe) for source in args.source]
    by_main: dict[str, list[str]] = {}
    by_digest: dict[str, list[str]] = {}
    for record in records:
        main_sha = record.get("decoded_main_sha256")
        if main_sha:
            by_main.setdefault(main_sha, []).append(record["kernel_id"])
        digest = (record.get("identity_probe") or {}).get("digest")
        if digest:
            by_digest.setdefault(digest, []).append(record["kernel_id"])
    document = {
        "schema_version": 1,
        "kind": "oss_notebook_capture_index",
        "captured_at": utc_now(),
        "source": "python tools/open_source_lineage_ingest.py "
        + " ".join(f"--source {source}" for source in args.source),
        "engine_pin": "kaggle-environments==1.32.7",
        "note": "Notebook cells were not executed. Hash/digest equivalence only removes wrappers from the experimental candidate set; it is not a ranking or promotion gate.",
        "captures": records,
        "dedup": {
            "main_sha256": {key: value for key, value in by_main.items() if len(value) > 1},
            "g0_pass_digest": {key: value for key, value in by_digest.items() if len(value) > 1},
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "out": out.relative_to(ROOT).as_posix(),
        "captures": len(records),
        "loadable": sum(1 for record in records if record.get("extract_path")),
        "dedup_main_groups": len(document["dedup"]["main_sha256"]),
        "dedup_digest_groups": len(document["dedup"]["g0_pass_digest"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
