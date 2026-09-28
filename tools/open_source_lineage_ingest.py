"""Pull, extract, and fingerprint public Kaggriculture notebooks.

The tool never executes notebook cells. It only asks Kaggle for the notebook
bytes, extracts standalone agent files using the repository's static extractor,
hashes payloads, and optionally runs a seed-0 PASS identity probe on extracted
agents.

Novelty is answered before anything is packaged or promoted: every capture is
compared against what we have already shipped (`replay_catalog/submission_artifacts.json`
plus `docs/SUBMISSIONS.md`) and against what we already hold in the public-object
library. A fresh pull of a notebook we already uploaded is an update of shipping
code, not a candidate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESEARCH_ROOT = ROOT / ".research" / "open_source"
DEFAULT_EXTRACT_ROOT = DEFAULT_RESEARCH_ROOT / "extracted_agents"
DEFAULT_ARTIFACT_REGISTRY = ROOT / "replay_catalog" / "submission_artifacts.json"
DEFAULT_SUBMISSION_LEDGER = ROOT / "docs" / "SUBMISSIONS.md"
DEFAULT_LINEAGE_DAG = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
# The ladder stages every payload it has measured under its content hash, and that store - not the
# lineage graph - is what "we already hold this" has to be checked against.
DEFAULT_PAYLOAD_DIR = Path(os.environ.get("KAG_OSS_LADDER_ROOT", str(ROOT))) / ".research/oss_reproduce_20260921/payloads"

HASH_PATTERN = re.compile(r"\b[0-9a-f]{64}\b")
SUBMISSION_ID_PATTERN = re.compile(r"\b56\d{6}\b")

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
                "path": display_path(path),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            })
    extracted_files = []
    for name in sorted(extracted):
        path = extract_dest / name
        if path.is_file():
            extracted_files.append({
                "path": display_path(path),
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
        "extract_path": display_path(main_path) if main_available else None,
        "files": files,
        "extracted_files": extracted_files,
        "identity_probe": probe_result,
        "lineage_status": "UNCLASSIFIED_PENDING_DEDUP",
    }


def display_path(path: Path) -> str:
    """Repo-relative when the path is inside the checkout, absolute when it is not.

    ``--pull-root`` and ``--out`` are routinely pointed at a sibling scratch directory, and a bare
    ``relative_to(ROOT)`` raised ValueError there, so an intake run outside the checkout died
    halfway through instead of reporting what it pulled.
    """
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _add(index: dict, key, reference: str) -> None:
    if key:
        index.setdefault(str(key).strip(), []).append(reference)


def shipped_identity_index(artifact_registry: Path = DEFAULT_ARTIFACT_REGISTRY,
                           submission_ledger: Path = DEFAULT_SUBMISSION_LEDGER) -> dict:
    """Hashes and upstream notebook slugs for code we already put online.

    Two sources are read on purpose. The artifact registry is the intended single source, but
    uploads recorded only in the ledger would otherwise be invisible, which is exactly how a
    re-pull of an already-shipped notebook got as far as being packaged. A match found only in
    the ledger is reported as a registry gap instead of being silently trusted.
    """
    index = {"hashes": {}, "upstream_slugs": {}, "sources": {}}
    if artifact_registry.is_file():
        registry = json.loads(artifact_registry.read_text(encoding="utf-8"))
        for row in registry.get("artifacts", []):
            reference = "registry:%s" % row.get("artifact_id")
            for field in ("source_sha256", "member_main_sha256", "package_sha256",
                          "canonical_sha256", "canonical_sha256_v1", "canonical_sha256_v2",
                          "canonical_sha256_v3", "legacy_canonical_sha256"):
                _add(index["hashes"], row.get(field), reference)
            _add(index["upstream_slugs"], (row.get("lineage") or {}).get("source"), reference)
    if submission_ledger.is_file():
        ledger_lines = submission_ledger.read_text(encoding="utf-8", errors="replace").splitlines()
        for number, line in enumerate(ledger_lines, start=1):
            submission_ids = SUBMISSION_ID_PATTERN.findall(line)
            reference = "ledger:docs/SUBMISSIONS.md:%d" % number
            if submission_ids:
                reference += " (%s)" % ",".join(sorted(set(submission_ids)))
            for digest in HASH_PATTERN.findall(line):
                _add(index["hashes"], digest, reference)
    index["sources"] = {str(artifact_registry): artifact_registry.is_file(),
                        str(submission_ledger): submission_ledger.is_file()}
    return index


def staged_payload_hashes(payload_dir: Path) -> dict:
    """Content hashes of every payload this repository has already measured.

    The lineage graph only knows objects that were merged into it, so a notebook re-published
    under a new slug but byte-identical to something already on the ladder used to be reported
    as new code, while a genuinely new file whose seed-0 PASS digest matched an old agent was
    reported as already held. Both verdicts were wrong in the same run on 2026-09-28, so the
    byte comparison now reads the payload store itself.
    """
    found = {}
    if not payload_dir.is_dir():
        return found
    for path in sorted(payload_dir.glob("*.py")):
        _add(found, hashlib.sha256(path.read_bytes()).hexdigest(), "payloads/%s" % path.name)
    return found


def library_identity_index(lineage_dag: Path = DEFAULT_LINEAGE_DAG) -> dict:
    """Hashes and seed-0 PASS digests of public objects already held locally, as of the captured graph.

    Deliberately frozen to the committed lineage graph: the payload store grows every time this
    repository measures something, so answering "was this new" against the live directory turns a
    historical verdict into a moving one. The current store is reported alongside, never instead.
    """
    index = {"hashes": {}, "digests": {}}
    if not lineage_dag.is_file():
        return index
    graph = json.loads(lineage_dag.read_text(encoding="utf-8"))
    for node in graph.get("nodes", []):
        reference = "dag:%s" % (node.get("id") or node.get("kernel_id") or node.get("main_sha256"))
        _add(index["hashes"], node.get("main_sha256"), reference)
        _add(index["digests"], (node.get("identity_probe") or {}).get("digest"), reference)
    return index


def novelty(record: dict, shipped: dict, library: dict, payload_dir: Path = DEFAULT_PAYLOAD_DIR) -> dict:
    """Answer "is this new code" before anything is packaged, promoted, or uploaded."""
    kernel = record.get("kernel_id")
    main_sha = record.get("decoded_main_sha256")
    digest = (record.get("identity_probe") or {}).get("digest")
    # Nothing to compare against is not the same as "nothing matched". When the shipped index
    # could not be read, every verdict below would silently claim novelty from an empty table,
    # which is how a re-pull of our own upload once reached packaging.
    if not shipped.get("hashes") and not shipped.get("upstream_slugs"):
        return {"verdict": "INDEX_UNREADABLE", "matched_against": [], "registry_gap": False,
                "index_sources": shipped.get("sources", {})}
    # A capture that was already merged into the lineage graph must not be reported as something
    # the library already held; that match is the capture itself.
    own_node = "dag:source:%s" % kernel
    if not main_sha:
        return {"verdict": "NO_LOADABLE_AGENT", "matched_against": [], "registry_gap": False}

    matches = shipped["hashes"].get(main_sha, [])
    if matches:
        return {"verdict": "ALREADY_SHIPPED_BYTES", "matched_against": matches,
                "registry_gap": not any(item.startswith("registry:") for item in matches)}
    upstream_matches = shipped["upstream_slugs"].get(kernel, [])
    if upstream_matches:
        return {"verdict": "UPDATED_VERSION_OF_SHIPPED", "matched_against": upstream_matches,
                "registry_gap": not any(item.startswith("registry:") for item in upstream_matches)}
    by_hash = [item for item in library["hashes"].get(main_sha, []) if item != own_node]
    if by_hash:
        return {"verdict": "ALREADY_IN_LOCAL_LIBRARY", "matched_against": by_hash,
                "matched_channel": "content_hash", "bytes_are_new": False, "registry_gap": False}
    by_digest = [item for item in library["digests"].get(digest, []) if item != own_node] if digest else []
    if by_digest:
        # Same seed-0 PASS behaviour, different bytes. Not the same claim as a byte match, and a
        # reader has to be able to tell them apart: only the byte match means we already hold it.
        return {"verdict": "ALREADY_IN_LOCAL_LIBRARY", "matched_against": by_digest,
                "matched_channel": "identity_probe_digest", "bytes_are_new": True,
                "registry_gap": False}
    # The capture was new against the frozen graph. Whether we have since measured it is a separate,
    # additive fact, so the historical verdict stays reproducible.
    now_held = [reference for reference in staged_payload_hashes(payload_dir).get(main_sha, [])
                if main_sha] if payload_dir else []
    return {"verdict": "NEW_BYTES_NOT_PREVIOUSLY_HELD", "matched_against": [],
            "registry_gap": False, "measured_since_capture_in_payload_store": now_held}


UPLOAD_RULE = ("Only a capture verdicted NEW_BYTES_NOT_PREVIOUSLY_HELD may be packaged for "
               "upload, and only after the paired screen shows it beats every pool member.")


def annotate_novelty(records: list, shipped: dict, library: dict) -> dict:
    """Attach the novelty verdict to every record and summarise what the index proved."""
    counts: dict[str, int] = {}
    gaps = []
    for record in records:
        verdict = novelty(record, shipped, library)
        record["novelty"] = verdict
        counts[verdict["verdict"]] = counts.get(verdict["verdict"], 0) + 1
        if verdict["registry_gap"]:
            gaps.append({"kernel_id": record.get("kernel_id"),
                         "matched_against": verdict["matched_against"]})
    return {"verdict_counts": counts, "registry_gaps": gaps, "upload_rule": UPLOAD_RULE,
            "dedup_computed": bool(shipped.get("hashes") or shipped.get("upstream_slugs")),
            "index_sources": shipped.get("sources", {}),
            "shipped_hashes_indexed": len(shipped.get("hashes", {})),
            "shipped_upstream_slugs_indexed": len(shipped.get("upstream_slugs", {})),
            "library_hashes_indexed": len(library.get("hashes", {})),
            "library_digests_indexed": len(library.get("digests", {}))}


def print_verdicts(records: list) -> None:
    for record in records:
        verdict = record.get("novelty") or {}
        main_sha = (record.get("decoded_main_sha256") or "-")[:12]
        matches = ",".join(verdict.get("matched_against", [])) or "-"
        print("%-58s %-10s %-12s %-32s %s" % (
            record.get("kernel_id", "?")[:58], (main_sha if main_sha != "-" else "-"),
            verdict.get("verdict", "?")[:32], matches[:40], ""))


def _novelty_exit(novelty_summary: dict) -> int:
    """Fail closed: an unreadable shipped index cannot support a "this is new code" answer."""
    if not novelty_summary.get("dedup_computed"):
        print("novelty NOT computed: no shipped identities were read. Sources tried:",
              novelty_summary.get("index_sources"), file=sys.stderr)
        print("Run this file from the repository's own tools/ path, or pass "
              "--artifact-registry and --submission-ledger explicitly.", file=sys.stderr)
        return 3
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", action="append", default=[],
                        help="notebook slug to pull; repeat. Omit when using --score-index.")
    parser.add_argument("--pull-root", type=Path)
    parser.add_argument("--extract-root", type=Path, default=DEFAULT_EXTRACT_ROOT)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--score-index", type=Path,
                        help="score an existing capture index instead of pulling anything")
    parser.add_argument("--artifact-registry", type=Path, default=DEFAULT_ARTIFACT_REGISTRY)
    parser.add_argument("--submission-ledger", type=Path, default=DEFAULT_SUBMISSION_LEDGER)
    parser.add_argument("--lineage-dag", type=Path, default=DEFAULT_LINEAGE_DAG)
    args = parser.parse_args(argv)

    out = args.out if args.out.is_absolute() else ROOT / args.out
    shipped = shipped_identity_index(args.artifact_registry, args.submission_ledger)
    library = library_identity_index(args.lineage_dag)

    if args.score_index:
        index = json.loads((args.score_index if args.score_index.is_absolute()
                            else ROOT / args.score_index).read_text(encoding="utf-8"))
        records = index["captures"]
        index["novelty"] = annotate_novelty(records, shipped, library)
        index["novelty_scored_at"] = utc_now()
        out.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
        print_verdicts(records)
        print(json.dumps(index["novelty"], indent=2))
        return _novelty_exit(index["novelty"])

    if not args.source or args.pull_root is None:
        parser.error("--source and --pull-root are required unless --score-index is given")
    pull_root = args.pull_root if args.pull_root.is_absolute() else ROOT / args.pull_root
    extract_root = args.extract_root if args.extract_root.is_absolute() else ROOT / args.extract_root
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
        "novelty": annotate_novelty(records, shipped, library),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
    print_verdicts(records)
    print(json.dumps({
        "out": display_path(out),
        "captures": len(records),
        "loadable": sum(1 for record in records if record.get("extract_path")),
        "dedup_main_groups": len(document["dedup"]["main_sha256"]),
        "dedup_digest_groups": len(document["dedup"]["g0_pass_digest"]),
        "novelty": document["novelty"],
    }, indent=2))
    return _novelty_exit(document["novelty"])


if __name__ == "__main__":
    raise SystemExit(main())
