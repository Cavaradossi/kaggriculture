"""Build source-preserving V39/V41 module-ablation candidates.

This is an offline research tool. It extracts only the three named wrapper
blocks from the reviewed V41 source and never modifies the root production
entrypoint or copies an action tape.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_V39 = ROOT / ".research" / "open_source" / "extracted_agents" / "v39" / "main.py"
DEFAULT_V41 = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "ahmedberatozer__kaggriculture-v41-review-candidate" / "main.py"
)
DEFAULT_OUT = ROOT / ".research" / "oss_v39_module_composition"

# This is deliberately bounded to the assignment and its application loop.
# The V41 file contains several wrapper layers immediately after this block;
# a marker-only slice would silently duplicate all of them in candidate B.
OPENING_RE = re.compile(
    r"(?ms)^_R42_OPENING\s*=\s*\[\[.*?\]\]\n"
    r"for _r42_tape in _ROUTES\.values\(\):\n"
    r"[ \t]+_r42_tape\[0\]\s*=\s*dict\(_r42_tape\[0\],market="
    r"\[list\(o\) for o in _R42_OPENING\]\)\n"
    r"del _r42_tape\n?"
)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def extract_block(source: str, start_marker: str, end_marker: str | None) -> str:
    start = source.find(start_marker)
    if start < 0:
        raise ValueError(f"missing source marker: {start_marker}")
    end = source.find(end_marker, start) if end_marker else len(source)
    if end < 0:
        raise ValueError(f"missing source marker: {end_marker}")
    return source[start:end]


def replace_opening(v39: str, v41: str) -> str:
    source_match = OPENING_RE.search(v41)
    if not source_match:
        raise ValueError("V41 opening block did not match the expected contract")
    replacement = source_match.group(0).rstrip()
    # Guard the source boundary explicitly.  This catches accidental expansion
    # into the following wrapper layer if the upstream formatting changes.
    if '"""Original funded planting' in replacement:
        raise ValueError("V41 opening extraction crossed the r124 boundary")
    match = OPENING_RE.search(v39)
    if not match:
        raise ValueError("V39 opening block did not match the expected contract")
    suffix = v39[match.end() :]
    separator = "\n" if suffix and not replacement.endswith("\n") else ""
    return v39[: match.start()] + replacement + separator + suffix


def build_candidates(v39: str, v41: str) -> dict[str, tuple[str, list[str]]]:
    r124 = extract_block(v41, '"""Original funded planting', '"""Fund urgent grain')
    r127 = extract_block(v41, '"""Fund urgent grain', '"""Observed-input service')
    r128 = extract_block(v41, '"""Observed-input service', None)
    opened = replace_opening(v39, v41)
    return {
        "A_v39_parent": (v39, []),
        "B_funded_atomic_opening": (
            opened + "\n" + r124,
            ["opening_v41", "r124"],
        ),
        "C_grain_priority": (v39 + "\n" + r127, ["r127"]),
        "D_service_credit": (v39 + "\n" + r127 + r128, ["r127", "r128"]),
        "E_opening_grain_service_credit": (
            opened + "\n" + r124 + r127 + r128,
            ["opening_v41", "r124", "r127", "r128"],
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v39", type=Path, default=DEFAULT_V39)
    parser.add_argument("--v41", type=Path, default=DEFAULT_V41)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    v39_path = args.v39 if args.v39.is_absolute() else ROOT / args.v39
    v41_path = args.v41 if args.v41.is_absolute() else ROOT / args.v41
    out = (args.out if args.out.is_absolute() else ROOT / args.out).resolve()
    if not out.is_relative_to((ROOT / ".research").resolve()):
        raise ValueError("assembled sources must stay under gitignored .research")
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("output contains prior evidence; choose a fresh --out directory")
    v39 = v39_path.read_text(encoding="utf-8")
    v41 = v41_path.read_text(encoding="utf-8")
    candidates = build_candidates(v39, v41)
    for name, (source, _modules) in candidates.items():
        compile(source, name, "exec")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, (source, modules) in candidates.items():
        path = out / name / "main.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8", newline="\n")
        rows.append(
            {
                "name": name,
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "modules": modules,
                "parent": "v39",
                "source_boundary": "V39 plus bounded opening assignment and declared V41 wrappers",
            }
        )
    manifest = {
        "schema_version": 1,
        "kind": "oss_v39_module_composition_candidates",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/oss_v39_module_composition.py",
        "engine_pin": "kaggle-environments==1.32.7",
        "parent": {
            "name": "v39",
            "path": v39_path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(v39_path),
        },
        "module_source": {
            "name": "v41",
            "path": v41_path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(v41_path),
            "blocks": ["opening_v41", "r124", "r127", "r128"],
        },
        "candidates": rows,
        "forbidden": [
            "action tape concatenation",
            "copying the complete V41 file",
            "root production mutation",
        ],
    }
    manifest_path = out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps({"out": manifest_path.relative_to(ROOT).as_posix(), "candidates": len(rows)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
