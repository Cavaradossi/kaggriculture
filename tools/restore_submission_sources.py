"""One-time, hash-checked import of already submitted local sources.

Copies source, never replay data. Existing fixtures must match before reuse.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.package import canonical_content_sha256_v3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", type=Path, required=True)
    args = parser.parse_args()
    fixture = ROOT / "tests/fixtures/submissions"
    manifest = json.loads((fixture / "manifest.json").read_text())
    for name, filename in (("king", "king_v4e_rc4.tar.gz"),
                           ("tschinkel", "tschinkel_router_restore.tar.gz")):
        row = manifest["sources"][name]
        archive = args.archive_dir / filename
        if canonical_content_sha256_v3(archive) != row["canonical_sha256_v3"]:
            raise ValueError(f"archive identity mismatch: {archive}")
        with tarfile.open(archive) as tar:
            payload = tar.extractfile("main.py").read()
        digest = hashlib.sha256(payload).hexdigest()
        if row.get("source_sha256", digest) != digest:
            raise ValueError(f"source identity mismatch: {name}")
        row["source_sha256"] = digest
        destination = fixture / row["path"]
        if destination.exists() and destination.read_bytes() != payload:
            raise ValueError(f"refusing to overwrite frozen source: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(payload)
    (fixture / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    tag = manifest["sources"]["king"]["tag"]
    historical = subprocess.check_output(
        ["git", "show", f"{tag}:docs/SUBMISSIONS.md"], cwd=ROOT).decode("utf-8")
    ledger = ROOT / "docs/SUBMISSIONS.md"
    current = ledger.read_text(encoding="utf-8")
    additions = [line for line in historical.splitlines()
                 if line.startswith("| 2026-09-07 |")
                 and any(f"`{sid}` |" in line for sid in ("56079695", "56079669"))
                 and line not in current]
    lines = current.splitlines(keepends=True)
    index = next(i for i, line in enumerate(lines) if line.startswith("|---")) + 1
    lines[index:index] = [line + "\n" for line in additions]
    ledger.write_text("".join(lines), encoding="utf-8")
    catalog_path = ROOT / "replay_catalog/submission_artifacts.json"
    catalog = json.loads(catalog_path.read_text())
    for name, artifact_id in (("king", "ART-PUBLIC-KING-V4E-RC4"),
                              ("tschinkel", "ART-PUBLIC-TSCHINKEL-ROUTER")):
        row = manifest["sources"][name]
        entry = next((item for item in catalog["artifacts"]
                      if item["artifact_id"] == artifact_id), None)
        if entry is None:
            entry = {"artifact_id": artifact_id, "submission_ids": []}
            catalog["artifacts"].append(entry)
        if row["submission_id"] not in entry["submission_ids"]:
            entry["submission_ids"].append(row["submission_id"])
        entry["canonical_sha256"] = row["canonical_sha256_v3"]
        entry["canonical_sha256_v3"] = row["canonical_sha256_v3"]
        entry["source_sha256"] = row["source_sha256"]
        entry["source_tag"] = row["tag"]
    catalog_path.write_text(json.dumps(catalog, indent=2) + "\n")


if __name__ == "__main__":
    main()
