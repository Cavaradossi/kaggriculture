"""Resolve a byte pin against the bytes that are actually recoverable.

Why this exists: several research cards pin an input source by `sha256`, and some of those pins were
taken from a Windows working copy that Git had converted to CRLF at checkout, while the commit
stores LF. Such a pin is not wrong about the content, but it is not reproducible either: it only
matches on the machine whose working copy still carries the conversion, so `pytest -q` passes in the
main checkout and fails in a fresh one. Measured on 2026-09-25 on two of them
(`h5_sale_race_release_confirmation.json` and `pipe7_r95_r97_event_attribution.json`): the registered
value equals `sha256(commit bytes with LF turned into CRLF)` exactly, and the line-ending-independent
canonical hash matches everywhere.

Rules used here:
  * the canonical hash (CRLF folded to LF) is the identity that has to hold; it is also what the
    transform checks compare against, so a run never executes bytes that were not registered;
  * a `raw` pin may be satisfied by the working copy, by the committed bytes, or by the committed
    bytes in their CRLF image. Anything else is a genuine edit and raises.
  * nothing is inferred silently: the caller is told which of the three matched.

This module is offline tooling only.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

KIND_WORKTREE = "working copy"
KIND_COMMIT = "committed bytes"
KIND_COMMIT_CRLF = "committed bytes as their CRLF image"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_bytes(value: bytes) -> bytes:
    return value.replace(b"\r\n", b"\n")


def repository_root(path: Path | None = None) -> Path:
    """The checkout that owns the git metadata, which is where the objects live for a worktree too.

    `path` may be a file inside that tree; git answers from any directory, so a file is walked up to
    its parent rather than handed to the child process as a working directory, which would fail.
    """
    probe = Path(path) if path else ROOT
    if probe.is_file():
        probe = probe.parent
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(probe),
                         capture_output=True, text=True)
    return Path(out.stdout.strip()) if out.returncode == 0 else ROOT


def committed_bytes(relative_path: str, ref: str = "HEAD", start: Path | None = None) -> bytes:
    """The bytes stored in the repository for `relative_path`, without any checkout conversion.

    `start` picks which working tree asks the question, so a linked worktree or a throwaway test
    repository resolves against its own history rather than the caller's default checkout.
    """
    out = subprocess.run(["git", "cat-file", "blob", f"{ref}:{relative_path}"], cwd=repository_root(start),
                         capture_output=True)
    if out.returncode != 0:
        raise FileNotFoundError(f"{relative_path} is not committed at {ref}: "
                                f"{out.stderr.decode('utf-8', 'replace').strip()}")
    return out.stdout


def match_raw_pin(relative_path: str, pin: str, worktree_path: Path | None = None,
                  start: Path | None = None) -> str:
    """Return which recoverable byte form carries the registered raw hash, or raise.

    `relative_path` is the repository-relative path recorded in the preregistration. The working copy
    is only consulted when it is given, so a run from a different worktree cannot be invalidated by
    that worktree's own line-ending setting. `start` names the working tree whose history answers,
    defaulting to wherever `worktree_path` lives.
    """
    candidates = []
    if worktree_path is not None and not str(worktree_path).replace("\\", "/").endswith(relative_path):
        raise ValueError(f"{worktree_path} is not the registered path {relative_path}; a pin read off a "
                         f"different file would verify nothing")
    try:
        commit = committed_bytes(relative_path, start=start or (Path(worktree_path) if worktree_path else ROOT))
        candidates.append((KIND_COMMIT, commit))
        if b"\r\n" not in commit:
            candidates.append((KIND_COMMIT_CRLF, commit.replace(b"\n", b"\r\n")))
    except FileNotFoundError:
        pass
    if worktree_path is not None and Path(worktree_path).is_file():
        candidates.insert(0, (KIND_WORKTREE, Path(worktree_path).read_bytes()))
    for kind, value in candidates:
        if sha256_bytes(value) == pin:
            return kind
    seen = ", ".join(f"{kind}={sha256_bytes(value)[:12]}" for kind, value in candidates) or "no form found"
    raise ValueError(f"raw pin {pin[:12]} does not match any recoverable form of {relative_path} ({seen})")
