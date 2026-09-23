"""Gate G0 for a package ranking: pin the bytes of every program before any game.

A ranking of programs whose identity cannot be reproduced is not evidence, so this
refuses to pass on mismatch. Nothing here runs the engine.

Programs are given as ``name::submission_id::path`` and examiners as ``name::path``,
because a Windows path carries its own colon.
A path may be a submission tarball or a directory holding ``main.py``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_archive(path: Path) -> dict:
    with tarfile.open(path, "r:gz") as archive:
        names = sorted(member.name for member in archive.getmembers() if member.isfile())
        if "main.py" not in names:
            raise ValueError(f"{path} has no main.py member, only {names}")
        entry = {
            "form": "tar.gz",
            "archive_sha256": sha256_bytes(path.read_bytes()),
            "archive_bytes": path.stat().st_size,
            "member_names": names,
            "member_main_py_sha256": sha256_bytes(archive.extractfile("main.py").read()),
        }
    return entry


def read_directory(path: Path) -> dict:
    entry_file = path / "main.py"
    if not entry_file.is_file():
        raise ValueError(f"{path} has no main.py")
    return {
        "form": "directory",
        "member_main_py_sha256": sha256_bytes(entry_file.read_bytes()),
        "member_main_py_bytes": entry_file.stat().st_size,
    }


def describe_source(path: Path) -> dict:
    """Where the bytes are actually reachable from, which is itself a finding."""
    try:
        relative = path.relative_to(ROOT).as_posix()
    except ValueError:
        return {"reachable": "outside this worktree, so not verifiable from Git here",
                "git_path": str(path),
                "file_sha256": sha256_bytes(path.read_bytes())}
    tracked_here = subprocess.run(
        ["git", "ls-files", "--error-unmatch", relative],
        cwd=ROOT, capture_output=True, text=True)
    if tracked_here.returncode == 0:
        return {"reachable": "tracked on the current branch", "git_path": relative}
    found = subprocess.run(
        ["git", "log", "--all", "--format=%H", "--", relative],
        cwd=ROOT, capture_output=True, text=True)
    commits = [line for line in found.stdout.splitlines() if line.strip()]
    if commits:
        branches = subprocess.run(
            ["git", "branch", "--all", "--contains", commits[0], "--format=%(refname:short)"],
            cwd=ROOT, capture_output=True, text=True)
        return {"reachable": "committed, but not on the current branch",
                "git_path": relative,
                "commits_touching": commits[:5],
                "branches_containing": [b for b in branches.stdout.split() if b]}
    if path.is_file():
        return {"reachable": "on disk only, never committed", "git_path": relative,
                "file_sha256": sha256_bytes(path.read_bytes())}
    return {"reachable": "absent", "git_path": relative}


def registry_rows(submission_ids: list) -> dict:
    catalog = json.loads((ROOT / "replay_catalog" / "submission_artifacts.json")
                         .read_text(encoding="utf-8"))
    rows = catalog if isinstance(catalog, list) else catalog.get("artifacts", [])
    index = {}
    for row in rows:
        key = str(row.get("submission_id") or row.get("submission") or "")
        if key in set(str(s) for s in submission_ids):
            index[key] = {field: value for field, value in row.items()
                          if "sha" in field or field in ("artifact_id", "role", "status")}
    return index


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", action="append", default=[],
                        help="name:submission_id:path, repeat once per ranked package")
    parser.add_argument("--examiner", action="append", default=[],
                        help="name:path, repeat once per frozen examiner")
    parser.add_argument("--prereg", required=True)
    parser.add_argument("--note", action="append", default=[],
                        help="name=text, provenance the byte walk cannot see, e.g. which "
                             "branch an extracted copy came from")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    notes = {}
    for spec in args.note:
        name, text = spec.split("=", 1)
        notes[name] = text

    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    declared = {str(row["submission_id"]): row for row in prereg.get("programs", [])}

    programs = {}
    for spec in args.program:
        name, submission_id, relative = spec.split("::", 2)
        path = (ROOT / relative).resolve()
        entry = read_archive(path) if path.suffix == ".gz" else read_directory(path)
        source = describe_source(path) if path.is_file() else {"reachable": "not a file"}
        match = declared.get(submission_id, {})
        prefix = str(match.get("package_sha256_prefix", ""))
        entry.update({
            "submission_id": submission_id,
            "path": relative,
            "source": source,
            "declared_artifact_id": match.get("artifact_id"),
            "declared_package_sha256_prefix": prefix or None,
            "hash_matches_prereg": bool(prefix) and entry.get("archive_sha256", "").startswith(prefix),
            "in_tracked_pair": match.get("in_tracked_pair"),
        })
        if name in notes:
            entry["provenance_note"] = notes[name]
        programs[name] = entry

    examiners = {}
    for spec in args.examiner:
        name, relative = spec.split("::", 1)
        path = (ROOT / relative).resolve()
        read = read_directory(path) if path.is_dir() else read_archive(path)
        examiners[name] = {"path": relative, **read}

    program_hashes = {name: row["member_main_py_sha256"] for name, row in programs.items()}
    examiner_hashes = {name: row["member_main_py_sha256"] for name, row in examiners.items()}
    collisions = {f"program:{a}={b}" for a, row_a in program_hashes.items()
                  for b, row_b in program_hashes.items() if a < b and row_a == row_b}
    collisions |= {f"examiner:{a}={b}" for a, row_a in examiner_hashes.items()
                   for b, row_b in examiner_hashes.items() if a < b and row_a == row_b}
    collisions |= {f"program-in-examiner:{name}" for name, digest in program_hashes.items()
                   if digest in set(examiner_hashes.values())}
    unpinned = [name for name, row in programs.items() if not row["hash_matches_prereg"]]

    report = {
        "kind": "ranking_program_bytes_gate",
        "card_id": prereg["card_id"],
        "prereg": args.prereg,
        "engine": "kaggle-environments==1.32.7",
        "engine_games_run": 0,
        "programs": programs,
        "examiners": examiners,
        "registry_rows_for_these_submissions": registry_rows(
            [row["submission_id"] for row in programs.values()]),
        "distinct_main_py_hashes": len(set(list(program_hashes.values())
                                          + list(examiner_hashes.values()))),
        "cells_expected": len(programs) * len(examiners),
        "g0_pass": not collisions and not unpinned and len(programs) == 5 and len(examiners) == 3,
        "failures": sorted(collisions),
        "programs_failing_declared_hash": unpinned,
    }
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"g0_pass": report["g0_pass"],
                      "programs_failing_declared_hash": unpinned,
                      "failures": report["failures"],
                      "reachable": {name: row["source"]["reachable"]
                                    for name, row in programs.items()}},
                     indent=2, ensure_ascii=False))
    return 0 if report["g0_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
