"""Pull and inventory public Kaggle notebooks for offline structural review.

Downloaded source stays under the ignored `.research/open_source` directory.
The manifest is durable locally but is not part of a submission package.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import io
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# One executable lookup and one NO_PROXY setting, owned by tools/kaggle_cli.py. Its own comment says
# it is the single allowed place that sets NO_PROXY; this file used to hard-code
# `ROOT/.venv/Scripts/kaggle.exe`, which does not exist in a linked worktree.
from tools.kaggle_cli import kaggle_env, kaggle_executable  # noqa: E402

DEFAULT_ROOT = ROOT / ".research" / "open_source"
SOURCES = (
    "destbreso/97-predictable-extracting-decision-trees",
    "paiky1995/inside-the-kaggriculture-market-machine",
    "thomastschinkel/kaggriculture-public-state-router-74-5-win-rate",
    "flexonafft/kaggriculture-adaptive-farm-intelligence",
    "prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture",
    "avioon/kaggriculture-apex-v7-god-emperor",
    "busyaprime/kaggriculture-800-paired-games-and-the-map-wins",
    "destbreso/x-ray-your-agent",
    "flexonafft/kaggriculture-farm-signal-engine",
    "aurax7/kaggriculture-reactive-router",
)


REQUIRED_EXTERNAL_FIELDS = ("captured_at", "source", "kind")


def assert_external_evidence(document, path=None):
    """Fail closed if a citable catalog JSON is missing provenance fields."""
    missing = [name for name in REQUIRED_EXTERNAL_FIELDS if not document.get(name)]
    if missing:
        label = path or "<memory>"
        raise ValueError("%s missing required fields: %s" % (label, ", ".join(missing)))
    return document


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pull(source: str, root: Path) -> dict:
    slug = source.replace("/", "__")
    destination = root / slug / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination.mkdir(parents=True, exist_ok=True)
    command = [kaggle_executable(), "kernels", "pull", source, "-p", str(destination), "-m"]
    captured_at = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=kaggle_env())
    files = []
    for path in sorted(destination.rglob("*")):
        if path.is_file():
            files.append({"path": path.relative_to(destination).as_posix(), "sha256": sha256(path)})
    return {
        "source": source,
        "captured_at": captured_at,
        "command": " ".join(command),
        "status": "ok" if result.returncode == 0 else "error",
        "returncode": result.returncode,
        "stdout": result.stdout[-2000:],
        "stderr": result.stderr[-4000:],
        "files": files,
    }


def inventory_local(source: str, root: Path) -> dict:
    """Inspect supplied bytes without executing notebook cells or inventing capture times."""
    destination = root / source.replace("/", "__")
    notebooks = sorted(destination.glob("*.ipynb"))
    if len(notebooks) != 1:
        raise ValueError(f"Expected one original notebook in {destination}")
    notebook = notebooks[0]
    raw = json.loads(notebook.read_text(encoding="utf-8-sig"))
    if raw.get("nbformat") != 4 or not isinstance(raw.get("cells"), list):
        raise ValueError(f"Invalid notebook: {notebook}")
    digest = sha256(notebook)
    derived = destination / "extracted" / digest
    derived.mkdir(parents=True, exist_ok=True)
    code = "\n\n".join(
        f"# Notebook cell {index}\n" + "".join(cell["source"])
        for index, cell in enumerate(raw["cells"])
        if cell["cell_type"] == "code"
    )
    code_path = derived / "cells.txt"
    if code_path.exists() and code_path.read_text(encoding="utf-8") != code:
        raise ValueError(f"Existing extraction differs: {code_path}")
    code_path.write_text(code, encoding="utf-8")
    return {
        "source": source,
        "source_url": f"https://www.kaggle.com/code/{source}",
        "kind": "local_notebook_inventory",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "capture_scope": "local inventory time; browser download time unknown",
        "command": f"python tools/audit_open_source.py --local --source {source}",
        "download_command": None,
        "page_updated_at": None,
        "status": "inventoried_not_executed",
        "metadata": raw.get("metadata", {}),
        "files": [{"path": notebook.relative_to(root).as_posix(), "sha256": digest}],
        "extracted": {"path": code_path.relative_to(root).as_posix(), "sha256": sha256(code_path)},
    }


def save_manifest(root: Path, records: list[dict]) -> Path:
    manifest_path = root / "manifest.json"
    if manifest_path.exists():
        previous = manifest_path.read_bytes()
        backups = root / "manifest_history"
        backups.mkdir(exist_ok=True)
        backup = backups / (hashlib.sha256(previous).hexdigest() + ".json")
        if not backup.exists():
            backup.write_bytes(previous)
        manifest = json.loads(previous.decode("utf-8-sig"))
    else:
        manifest = {"sources": []}
    manifest["schema_version"] = 2
    manifest["sources"].extend(records)
    manifest["captured_at"] = datetime.now(timezone.utc).isoformat()
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest_path


EFFECTIVE_PAGE_SIZE = 100
"""Measured 2026-09-28: `kernels list --page-size 200 / 1000 / 2000` all return 100 rows.
The CLI help claims a maximum of 200, and asking above the real cap does not raise -- it just
returns a short page, which any "did I reach the end" test would read as the end."""


def discover_sources(page_reader=None, page_size=EFFECTIVE_PAGE_SIZE, max_pages=40):
    """Page the competition kernel listing to its end and return every ref, de-duplicated.

    The version this replaces asked for `--page-size 1000` once, with no page loop, and described
    the result as "the full competition kernel listing". The API answers at most 100 rows per call,
    so that single call saw 100 of the 608 refs listed on 2026-09-28 while the docstring and the
    `--discover` help promised 1000. Callers use this to answer "is there new code", so a truncated
    listing is refused rather than returned: it would print "nothing new" about a pool it never read.
    """
    from tools.top_tier_kernel_census import clamp_page_size

    page_size = clamp_page_size(page_size)
    reader = page_reader or _listing_page
    refs, seen, pages, reached_end = [], set(), 0, False
    for page in range(1, max_pages + 1):
        pages = page
        batch = reader(page, page_size)
        for ref in batch:
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)
        if len(batch) < page_size:
            reached_end = True
            break
    if not reached_end:
        raise RuntimeError(
            "kernel listing did not exhaust within %d pages of %d rows (%d unique so far); "
            "this is not a census and cannot answer 'is there new code'"
            % (max_pages, page_size, len(refs)))
    if not refs:
        raise RuntimeError("kernel listing came back empty; that is not an answer to anything")
    print("kernel listing exhausted: %d pages, %d unique refs (page size %d)"
          % (pages, len(refs), page_size), file=sys.stderr)
    return refs


def _listing_page(page, page_size):
    """One page of the competition kernel listing, as refs."""
    command = [kaggle_executable(), "kernels", "list", "--competition", "kaggriculture",
               "--sort-by", "dateRun", "--page-size", str(page_size), "--page", str(page), "--csv"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", env=kaggle_env())
    if result.returncode:
        raise RuntimeError((result.stderr or "")[-4000:])
    return [row["ref"] for row in csv.DictReader(io.StringIO(result.stdout or "")) if row.get("ref")]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--source", action="append", dest="sources")
    parser.add_argument(
        "--discover",
        action="store_true",
        help="Page the competition kernel listing to its end and list every ref "
             "(the API answers at most 100 rows per call); do not pull",
    )
    parser.add_argument("--local", action="store_true", help="Inventory existing notebooks; no network or execution")
    parser.add_argument(
        "--validate",
        action="append",
        dest="validate_paths",
        type=Path,
        help="Fail closed if JSON lacks captured_at/source/kind",
    )
    args = parser.parse_args()
    if args.discover:
        for source in discover_sources():
            print(source)
        return
    if args.validate_paths:
        for path in args.validate_paths:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            assert_external_evidence(payload, path)
            print("ok", path)
        if not args.local and not args.sources:
            return
    root = args.root if args.root.is_absolute() else ROOT / args.root
    root.mkdir(parents=True, exist_ok=True)
    sources = tuple(args.sources or SOURCES)
    # Explicit sources may be newly published kernels.  SOURCES remains the
    # default seed list, not an allowlist that can silently hide new work.
    records = [(inventory_local if args.local else pull)(source, root) for source in sources]
    manifest_path = save_manifest(root, records)
    for item in records:
        print(item["status"], item["source"], "files", len(item["files"]))
    print(manifest_path)


if __name__ == "__main__":
    main()
