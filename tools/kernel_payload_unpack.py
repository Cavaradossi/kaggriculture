"""Unpack a Kaggle notebook submission into the `main.py` it would upload.

Top teams do not publish a readable agent cell. They embed the real file as a compressed blob
and write it out with a digest assert, so identity has to be recovered from the blob, not from a
regex over the cell. Three shapes were observed on 2026-09-30 across the nine kernels whose
authors sit above us on the live board:

    SOURCE = zlib.decompress(base64.b85decode('...'))       # arsgorynich/herd-safe-v3
    raw = base64.b64decode('...')                           # -> a tar.gz holding main.py
    <523,984 B of plain readable source in one cell>         # abhinav0370/cha22-agent

Nothing here executes the notebook, so an embedded `os.system` cannot run while we read it.

Usage::

    python tools/kernel_payload_unpack.py <notebook.ipynb> [--stage-out DIR]
"""
from __future__ import annotations

import argparse
import ast
import base64
import gzip
import hashlib
import io
import json
import sys
import tarfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DECODE_CALLS = {"b85decode": base64.b85decode, "b64decode": base64.b64decode,
                "b32decode": base64.b32decode, "b16decode": base64.b16decode}
MIN_AGENT_BYTES = 300


def _decoded_literals(cell_src: str) -> list:
    """Every string literal handed to a base64 decoder in this cell, decoded to bytes.

    The literal may reach the decoder by name: the highest-vote post-freeze notebooks write
    `PAYLOAD_B85 = ('...' '...')` and then `base64.b85decode(PAYLOAD_B85)`, so an argument that is
    a `Name` is resolved through this cell's own simple string assignments.
    """
    try:
        tree = ast.parse(cell_src)
    except SyntaxError:
        return []
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names[target.id] = node.value.value
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = getattr(func, "attr", None) or getattr(func, "id", None)
        decoder = DECODE_CALLS.get(name or "")
        if not decoder or not node.args:
            continue
        first = node.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            literal = first.value
        elif isinstance(first, ast.Name):
            literal = names.get(first.id)
        else:
            continue
        if not literal:
            continue
        try:
            found.append(decoder(literal))
        except Exception:
            continue
    return found


def _as_agent_bytes(data: bytes) -> bytes | None:
    """Peel compression and tar layers until readable Python is left."""
    candidates = [data]
    for layer in (zlib.decompress, gzip.decompress):
        for blob in list(candidates):
            try:
                candidates.append(layer(blob))
            except Exception:
                continue
    for blob in candidates:
        try:
            with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
                for member in tar.getmembers():
                    if Path(member.name).name == "main.py" and member.isfile():
                        handle = tar.extractfile(member)
                        if handle:
                            return handle.read()
        except Exception:
            continue
    for blob in candidates:
        if readable_agent_source(blob) is not None:
            return blob
    return None


def readable_agent_source(data: bytes) -> bytes | None:
    """Return ``data`` unchanged when it parses as Python that defines a top-level callable."""
    if len(data) < MIN_AGENT_BYTES:
        return None
    try:
        text = data.decode("utf-8")
        tree = ast.parse(text)
    except (UnicodeDecodeError, SyntaxError, ValueError):
        return None
    if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in tree.body):
        return data
    return None


def decode_embedded_blob(cell_src: str) -> bytes | None:
    """The agent bytes hidden in one cell, or None when the cell carries no decodable agent."""
    for decoded in _decoded_literals(cell_src):
        payload = _as_agent_bytes(decoded)
        if payload is not None:
            return payload
    return None


def code_cells(notebook: Path) -> list:
    doc = json.loads(notebook.read_text(encoding="utf-8", errors="replace"))
    return ["".join(cell.get("source", "")) for cell in doc.get("cells", [])
            if cell.get("cell_type") == "code"]


def entry_name(source_text: str, path: str) -> str | None:
    """The LAST top-level callable, found by parsing only.

    This deliberately does not use kaggle_environments' `get_last_callable`: that helper executes
    the module, and these notebooks ship a packaging cell that writes `main.py` and a tar.gz.
    Running one while reading it rewrote this worktree's production entry point.
    """
    try:
        tree = ast.parse(source_text)
    except (SyntaxError, ValueError):
        return None
    last = None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            last = node.name
        elif isinstance(node, ast.Assign) and node.targets and isinstance(node.value, ast.Lambda):
            target = node.targets[0]
            if isinstance(target, ast.Name):
                last = target.id
    return last


def nested_agent_source(data: bytes) -> bytes | None:
    """The largest string literal in ``data`` that is itself a Python module with a def.

    `abhinav0370/cha22-agent` assigns the whole agent to a module-level string, so scanning only
    `tree.body` for a FunctionDef reported NO AGENT for a notebook that plainly ships one.
    """
    try:
        tree = ast.parse(data.decode("utf-8"))
    except (UnicodeDecodeError, SyntaxError, ValueError):
        return None
    best = None
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        if len(node.value) < MIN_AGENT_BYTES:
            continue
        try:
            inner = ast.parse(node.value)
        except (SyntaxError, ValueError):
            continue
        if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in inner.body):
            blob = node.value.encode("utf-8")
            if best is None or len(blob) > len(best):
                best = blob
    return best


def unpack_notebook(notebook: Path) -> dict | None:
    """The largest recoverable agent in a notebook, with its content hash and real entry."""
    best = None
    for cell in code_cells(Path(notebook)):
        payload = (decode_embedded_blob(cell)
                   or readable_agent_source(cell.encode("utf-8"))
                   or nested_agent_source(cell.encode("utf-8")))
        if not payload:
            continue
        entry = entry_name(payload.decode("utf-8", "replace"), str(notebook))
        if not entry:
            continue
        if best is None or len(payload) > best["bytes"]:
            best = {"notebook": str(notebook), "bytes": len(payload),
                    "sha256_12": hashlib.sha256(payload).hexdigest()[:12],
                    "entry": entry, "payload": payload}
    if best is None:
        return None
    return {k: v for k, v in best.items() if k != "payload"} | {"payload": best["payload"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook", nargs="+", type=Path)
    ap.add_argument("--stage-out", type=Path, default=None,
                    help="directory to write <sha256[:12]>.py into; omit for a read-only census")
    args = ap.parse_args(argv)
    if args.stage_out:
        args.stage_out.mkdir(parents=True, exist_ok=True)
    for nb in args.notebook:
        found = unpack_notebook(nb)
        if not found:
            print(f"{nb.name:52} NO AGENT RECOVERED")
            continue
        payload = found.pop("payload")
        line = "%-52s %s %8dB entry=%s" % (nb.name, found["sha256_12"], found["bytes"], found["entry"])
        if args.stage_out:
            out = args.stage_out / f"{found['sha256_12']}.py"
            out.write_bytes(payload)
            line += " STAGED"
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
