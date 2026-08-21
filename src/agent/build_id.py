"""BUILD_ID computation (BLUEPRINT §8).

Shipped inside the submission. Uses ONLY pure hashing (no subprocess, no .git
read, no network) so the ONLINE path stays within the boundary rules (§4).
The VCS7 segment therefore takes the source-tree-hash 't'-form; an offline
tools/print_build_id.py may substitute the real git SHA when recording.
"""
import hashlib
import os

VERSION = "0.1"  # bump on each submission; aligns with baseline/v0.1 tag

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _tree_hash(directory: str, n: int) -> str:
    """Deterministic content hash over .py files in `directory` (skips .venv/.git)."""
    parts = []
    for root, dirs, files in os.walk(directory):
        dirs[:] = sorted(d for d in dirs if d not in (".venv", ".git", "__pycache__"))
        if "/.venv" in root or "/.git" in root or "__pycache__" in root:
            continue
        for fn in sorted(files):
            if fn.endswith(".py"):
                path = os.path.join(root, fn)
                relative = os.path.relpath(path, directory).replace(os.sep, "/")
                with open(path, "rb") as f:
                    parts.append(relative.encode("utf-8") + b"\0" + f.read())
    return hashlib.sha256(b"".join(parts)).hexdigest()[:n]


def _sha8_of_file(path: str) -> str:
    if not os.path.exists(path):
        return "0" * 8
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def compute_build_id() -> str:
    caps = os.path.join(_ROOT, "src", "agent", "params", "caps.json")
    budget = os.path.join(_ROOT, "src", "agent", "params", "budget.json")
    strategy = os.path.join(_ROOT, "src", "agent", "params", "strategy.json")
    vcs7 = "t" + _tree_hash(os.path.join(_ROOT, "src"), 7)
    caps8 = _sha8_of_file(caps)
    ledger8 = _tree_hash(os.path.join(_ROOT, "src", "agent", "ledger"), 8)
    budget8 = _sha8_of_file(budget)
    strategy8 = _sha8_of_file(strategy)
    return f"{VERSION}+{vcs7}.{caps8}.{ledger8}.{budget8}.{strategy8}"


def print_build_id() -> None:
    try:
        print("BUILD_ID=" + compute_build_id(), flush=True)
    except Exception:
        pass  # ONLINE must never raise (INV-001/015)
