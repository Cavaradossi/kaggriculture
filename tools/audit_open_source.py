"""Pull and inventory public Kaggle notebooks for offline structural review.

Downloaded source stays under the ignored `.research/open_source` directory.
The manifest is durable locally but is not part of a submission package.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = ROOT / ".research" / "open_source"
SOURCES = (
    "destbreso/97-predictable-extracting-decision-trees",
    "paiky1995/inside-the-kaggriculture-market-machine",
    "thomastschinkel/kaggriculture-public-state-router-74-5-win-rate",
    "flexonafft/kaggriculture-adaptive-farm-intelligence",
    "prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture",
    "avioon/kaggriculture-apex-v7-god-emperor",
    "busyaprime/kaggriculture-800-paired-games-and-the-map-wins",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pull(source: str, root: Path) -> dict:
    slug = source.replace("/", "__")
    destination = root / slug
    destination.mkdir(parents=True, exist_ok=True)
    kaggle_exe = ROOT / ".venv" / "Scripts" / "kaggle.exe"
    command = [str(kaggle_exe if kaggle_exe.exists() else "kaggle"), "kernels", "pull", source, "-p", str(destination), "-m"]
    captured_at = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--source", action="append", dest="sources")
    args = parser.parse_args()
    root = args.root if args.root.is_absolute() else ROOT / args.root
    root.mkdir(parents=True, exist_ok=True)
    sources = tuple(args.sources or SOURCES)
    manifest = {
        "schema_version": 1,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "sources": [pull(source, root) for source in sources],
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    for item in manifest["sources"]:
        print(item["status"], item["source"], "files", len(item["files"]))
    print(manifest_path)


if __name__ == "__main__":
    main()
