#!/usr/bin/env python3
"""Append-only IsolatedFileAgent opponent shelf. Offline tooling only."""
from __future__ import annotations

import argparse
import ast
import base64
import gzip
import hashlib
import io
import json
import os
import re
import sys
import tarfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_CATALOG = ROOT / "replay_catalog" / "opponent_shelf.json"
DEFAULT_OPPONENTS = ROOT / "tests" / "fixtures" / "opponents"
EXTRACT_ROOT = ROOT / ".research" / "open_source" / "extracted_agents"
PULLS_20260909 = Path(
    os.environ.get(
        "KAGGRICULTURE_OSS_PULLS_20260909",
        str(ROOT / ".research" / "open_source" / "pulls_20260909"),
    )
)
MAIN_OSS = ROOT / ".research" / "open_source"

REQUIRED = ("agent_id", "kind", "path", "source_sha256", "captured_at", "source")
GIT_KINDS = {"file", "scripted"}
UNTRACKED_KIND = "research_untracked"

CANONICAL_UNTRACKED = [
    "oss-shop-router-0909",
    "oss-shop-router-0908",
    "oss-king-v4e-rc4-public",
    "oss-seven-turn-rescue",
    "oss-tschinkel-93-8",
    "oss-tschinkel-95-5",
    "oss-farming-score",
    "oss-ahmed-v27",
    "oss-aurax7-reactive-router",
    "oss-y3uanm-v4-impact",
]

WRITEFILE_RE = re.compile(r"^%%writefile\s+(\S+)[ \t]*\n", re.M)
B64_RE = re.compile(r"""['\"]([A-Za-z0-9+/]{80,}={0,2})['\"]""")
PAYLOAD_ASSIGN_RE = re.compile(
    r"(?:data_payload|payload|ROUTE_DATA)\s*=\s*['\"]([A-Za-z0-9+/]{80,}={0,2})['\"]",
)
SETTINGS_RE = re.compile(r"SETTINGS\s*=\s*(\{.*?\})\s*(?:\n|$)", re.S)
KING_PUBLIC_SHA = "26ffba5273e4432dbc4ec822d5a65b09d3e9f1473c3ce813c528812eeb45779d"
TAR_WRITE_RE = re.compile(
    r"""Path\(\s*['\"]([^'\"]+\.tar\.gz)['\"]\s*\)\.write_bytes\(\s*base64\.b64decode""",
)
EXPECTED_MAIN_SHA_RE = re.compile(
    r"EXPECTED_MAIN_SHA256\s*=\s*['\"]([0-9a-fA-F]{64})['\"]"
)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def load_catalog(path=None):
    catalog_path = Path(path or DEFAULT_CATALOG)
    return json.loads(catalog_path.read_text(encoding="utf-8"))


def save_catalog(document, path=None):
    catalog_path = Path(path or DEFAULT_CATALOG)
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _row_by_id(document):
    return {row["agent_id"]: row for row in document.get("agents", [])}


def validate_row(row, *, require_g0=False):
    failures = []
    for key in REQUIRED:
        if not row.get(key):
            failures.append("missing %s on %s" % (key, row.get("agent_id")))
    if require_g0 and not row.get("g0_pass_digest"):
        failures.append("missing g0_pass_digest on %s" % row.get("agent_id"))
    return failures


def resolve_path(row, root=ROOT):
    return Path(row["path"]) if os.path.isabs(row["path"]) else root / row["path"]


def is_optional_ci(row):
    return bool(row.get("optional_in_ci", row.get("kind") == UNTRACKED_KIND))


def iter_opponent_mains(opponents_dir):
    root = Path(opponents_dir)
    if not root.is_dir():
        return []
    return sorted(path for path in root.rglob("main.py") if path.is_file())


def scan(document, opponents_dir=None, root=ROOT):
    """Return uncataloged git-tracked opponent main.py paths (posix relative)."""
    opponents = Path(opponents_dir or DEFAULT_OPPONENTS)
    cataloged = set()
    for row in document.get("agents", []):
        if row.get("kind") == UNTRACKED_KIND:
            continue
        path = resolve_path(row, root)
        try:
            cataloged.add(path.resolve())
        except OSError:
            continue
    extra = []
    root_res = Path(root).resolve()
    for path in iter_opponent_mains(opponents):
        resolved = path.resolve()
        if resolved not in cataloged:
            try:
                extra.append(resolved.relative_to(root_res).as_posix())
            except ValueError:
                extra.append(path.as_posix())
    return extra


def audit(document, *, include_untracked=False, opponents_dir=None, root=ROOT):
    failures = []
    seen = set()
    for row in document.get("agents", []):
        agent_id = row.get("agent_id")
        if agent_id in seen:
            failures.append("duplicate agent_id %s" % agent_id)
            continue
        seen.add(agent_id)
        failures.extend(validate_row(row))
        path = resolve_path(row, root)
        optional = is_optional_ci(row)
        if row.get("kind") == UNTRACKED_KIND and not include_untracked:
            if not path.is_file():
                continue
        if not path.is_file():
            if optional and not include_untracked:
                continue
            failures.append("missing file: %s (%s)" % (path, agent_id))
            continue
        actual = sha256_file(path)
        expected = row.get("source_sha256")
        if actual != expected:
            failures.append("hash drift: %s" % agent_id)
        extras = row.get("extra_sha256") or {}
        parent = path.parent
        for rel, digest in extras.items():
            extra_path = parent / rel
            if not extra_path.is_file():
                if optional and not include_untracked:
                    continue
                failures.append("missing extra %s for %s" % (rel, agent_id))
                continue
            if sha256_file(extra_path) != digest:
                failures.append("extra hash drift: %s %s" % (agent_id, rel))
        if include_untracked and row.get("kind") == UNTRACKED_KIND:
            if agent_id in CANONICAL_UNTRACKED and not row.get("g0_pass_digest"):
                failures.append("missing g0_pass_digest on %s" % agent_id)
    for relative in scan(document, opponents_dir=opponents_dir, root=root):
        failures.append("uncataloged opponent main.py: %s" % relative)
    return failures


def append_row(document, row):
    failures = validate_row(row)
    if failures:
        raise ValueError("; ".join(failures))
    existing = _row_by_id(document).get(row["agent_id"])
    if existing is not None:
        raise ValueError("agent_id already present: %s" % row["agent_id"])
    for old in document.get("agents", []):
        if old.get("source_sha256") == row["source_sha256"] and old.get("kind") == row.get("kind"):
            if old.get("path") == row.get("path"):
                raise ValueError("duplicate source_sha256 for %s" % row["agent_id"])
    document.setdefault("agents", []).append(row)
    return document


def record_g0(document, agent_id, digest, extra=None):
    row = _row_by_id(document).get(agent_id)
    if row is None:
        raise KeyError(agent_id)
    row["g0_pass_digest"] = digest
    if extra:
        row.update(extra)
    return row


def _cell_source(cell):
    source = cell.get("source") or ""
    if isinstance(source, list):
        return "".join(source)
    return source


def notebook_cells(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    out = []
    for cell in raw.get("cells") or []:
        out.append((cell.get("cell_type"), _cell_source(cell)))
    return out


def _try_b64(text):
    compact = re.sub(r"\s+", "", text)
    pad = "=" * ((4 - len(compact) % 4) % 4)
    return base64.b64decode(compact + pad)


def _maybe_decompress(raw):
    if raw[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(raw)
        except OSError:
            pass
    try:
        return zlib.decompress(raw)
    except zlib.error:
        return raw


def _extract_tar_bytes(raw, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    data = raw
    if raw[:2] == b"\x1f\x8b":
        data = gzip.decompress(raw)
    bio = io.BytesIO(data)
    try:
        with tarfile.open(fileobj=bio, mode="r:*") as archive:
            for member in archive.getmembers():
                if not member.isfile():
                    continue
                name = Path(member.name).name
                if name in {".", ".."} or "\\" in member.name or member.name.startswith("/"):
                    continue
                handle = archive.extractfile(member)
                if handle is None:
                    continue
                payload = handle.read()
                target = dest / name
                target.write_bytes(payload)
                written.append(name)
    except tarfile.TarError:
        return []
    return written


def _looks_like_python(text):
    return "def agent" in text or "def king_" in text


def _literal_source_bytes(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, bytes):
        return node.value
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "join"
        and isinstance(node.func.value, ast.Constant)
        and node.func.value.value == b""
        and len(node.args) == 1
        and isinstance(node.args[0], (ast.Tuple, ast.List))
    ):
        chunks = []
        for item in node.args[0].elts:
            chunk = _literal_source_bytes(item)
            if chunk is None:
                return None
            chunks.append(chunk)
        return b"".join(chunks)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _literal_source_bytes(node.left)
        right = _literal_source_bytes(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def _literal_source_text(node):
    """Return a statically evaluable text literal used as an encoded payload."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "join"
        and isinstance(node.func.value, ast.Constant)
        and node.func.value.value == ""
        and len(node.args) == 1
        and isinstance(node.args[0], (ast.Tuple, ast.List))
    ):
        chunks = []
        for item in node.args[0].elts:
            chunk = _literal_source_text(item)
            if chunk is None:
                return None
            chunks.append(chunk)
        return "".join(chunks)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _literal_source_text(node.left)
        right = _literal_source_text(node.right)
        if left is not None and right is not None:
            return left + right
    return None


DECODER_CALLS = {
    "b85decode": base64.b85decode,
    "a85decode": base64.a85decode,
    "b64decode": _try_b64,
    "b32decode": base64.b32decode,
}


def _decoded_payload_from_calls(tree):
    """Find a decoder call over a string literal assigned in the same cell.

    The named-source path below only recognises two variable spellings, and a notebook
    that ships its agent as ``source = zlib.decompress(base64.b85decode(PAYLOAD))`` was
    therefore reported as having no loadable agent at all. Deriving the variable and the
    decoder from the call itself covers the wrappers as they are actually written.
    """
    assignments = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if names:
            assignments[names[0]] = node.value
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call) or not call.args:
            continue
        inner = call.args[0]
        if not (isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute)
                and inner.func.attr in DECODER_CALLS and inner.args
                and isinstance(inner.args[0], ast.Name)):
            continue
        assigned = assignments.get(inner.args[0].id)
        encoded = _literal_source_text(assigned) if assigned is not None else None
        if not encoded or len(encoded) < 24:
            continue
        try:
            raw = DECODER_CALLS[inner.func.attr](encoded)
        except (ValueError, TypeError, base64.binascii.Error):
            continue
        decoded = _maybe_decompress(raw)
        if _declares_a_function(decoded):
            return decoded
    return None


def _declares_a_function(payload):
    """Is this decoded blob a Python module that defines something callable?

    ``_looks_like_python`` asks for a function named ``agent``, and these packages define
    their entry under another name on purpose - Kaggle runs the last callable in
    ``main.py`` - so the name cannot be the test for "this is the agent file".
    """
    try:
        text = payload.decode("utf-8")
        tree = ast.parse(text)
    except (UnicodeDecodeError, SyntaxError, ValueError):
        return False
    return any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
               for node in tree.body)


def _encoded_source_bytes(source, tree):
    """Decode a declared SOURCE_B85/SOURCE_B64 payload, or any decoder call over a literal."""
    assignments = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if names:
            assignments[names[0]] = node.value

    encoded = None
    decoder = None
    if "SOURCE_B85" in assignments:
        encoded = _literal_source_text(assignments["SOURCE_B85"])
        decoder = base64.b85decode
    elif "SOURCE_B64" in assignments:
        encoded = _literal_source_text(assignments["SOURCE_B64"])
        decoder = _try_b64
    if encoded is None and decoder is None:
        decoded = _decoded_payload_from_calls(tree)
        if decoded is not None:
            return decoded
        return None
    if encoded is None or decoder is None:
        return None

    try:
        raw = decoder(encoded)
    except (ValueError, TypeError, base64.binascii.Error):
        return None
    decoded = _maybe_decompress(raw)
    expected_node = assignments.get("SOURCE_SHA256") or assignments.get(
        "EXPECTED_MAIN_SHA256"
    )
    expected = _literal_source_text(expected_node) if expected_node is not None else None
    if expected and sha256_bytes(decoded) != expected.lower():
        raise ValueError("encoded source main.py SHA256 mismatch")
    return decoded


def _extract_source_bytes_main(source, dest):
    """Extract notebooks that write main.py from a literal encoded source."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    payload = None
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if "SOURCE_BYTES" in names:
            payload = _literal_source_bytes(node.value)
            break
    if not payload:
        return False
    expected_match = EXPECTED_MAIN_SHA_RE.search(source)
    if expected_match and sha256_bytes(payload) != expected_match.group(1).lower():
        raise ValueError("SOURCE_BYTES main.py SHA256 mismatch")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        return False
    if not _looks_like_python(text):
        return False
    (Path(dest) / "main.py").write_bytes(payload)
    return True


def _extract_encoded_source_main(source, dest):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    payload = _encoded_source_bytes(source, tree)
    if not payload:
        return False
    # An embedded agent is not required to name its entry "agent": Kaggle runs the last
    # callable in main.py, so several published packages hide it behind another name on
    # purpose. The structural test is "this is a Python module that declares something
    # callable", and the author's own hash assertion plus the paired screen verify the rest.
    if not _declares_a_function(payload):
        return False
    (Path(dest) / "main.py").write_bytes(payload)
    return True


def extract_notebook(nb_path, dest):
    """Write standalone agent files from a notebook. Never uses concatenated cells."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    written = {}
    cells = notebook_cells(nb_path)
    for kind, source in cells:
        if kind != "code":
            continue
        if _extract_source_bytes_main(source, dest):
            written["main.py"] = "source_bytes"
            continue
        if _extract_encoded_source_main(source, dest):
            written["main.py"] = "encoded_source"
            continue
        match = WRITEFILE_RE.match(source)
        if match:
            name = Path(match.group(1)).name
            body = source[match.end():]
            (dest / name).write_text(body, encoding="utf-8")
            written[name] = "writefile"
            continue
        settings_match = SETTINGS_RE.search(source)
        if settings_match:
            try:
                settings = ast.literal_eval(settings_match.group(1))
            except (SyntaxError, ValueError):
                settings = None
            if isinstance(settings, dict):
                (dest / "settings.json").write_text(
                    json.dumps(settings, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                written["settings.json"] = "settings_assign"
        payload_match = PAYLOAD_ASSIGN_RE.search(source)
        if payload_match and (
            "json.loads(gzip.decompress" in source
            or "ROUTE_DATA" in source
            or "GzipFile" in source
        ):
            raw = _try_b64(payload_match.group(1))
            unpacked = _maybe_decompress(raw)
            if source.find("actions.json") >= 0 and not unpacked[:1] == b"{":
                (dest / "actions.json").write_bytes(unpacked)
                written["actions.json"] = "route_data"
                continue
            try:
                mapping = json.loads(unpacked.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                mapping = None
            if isinstance(mapping, dict):
                for name, content in mapping.items():
                    filename = Path(str(name)).name
                    if isinstance(content, str):
                        (dest / filename).write_text(content, encoding="utf-8")
                        written[filename] = "data_payload"
                continue
        tar_match = TAR_WRITE_RE.search(source)
        if tar_match:
            blob = B64_RE.search(source)
            if blob:
                names = _extract_tar_bytes(_try_b64(blob.group(1)), dest)
                for name in names:
                    written[name] = "b64_tar"
                continue
        if "b64decode" in source or "base64" in source:
            for blob in B64_RE.findall(source):
                if len(blob) < 200:
                    continue
                raw = _try_b64(blob)
                names = _extract_tar_bytes(raw, dest)
                if names:
                    for name in names:
                        written[name] = "b64_tar"
                    break
                decoded = _maybe_decompress(raw)
                try:
                    text = decoded.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                if _looks_like_python(text) and len(text) > 500:
                    (dest / "main.py").write_text(text, encoding="utf-8")
                    written["main.py"] = "b64_python"
                    break
    return written


def extra_hashes(dest, main_name="main.py"):
    dest = Path(dest)
    extras = {}
    for path in sorted(dest.iterdir()):
        if not path.is_file() or path.name == main_name:
            continue
        extras[path.name] = sha256_file(path)
    return extras


def _copy_file(src, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(Path(src).read_bytes())


EXTRACT_SOURCES = [
    {
        "agent_id": "oss-shop-router-0909",
        "notebook": PULLS_20260909 / "yhay81__shop-router-0909" / "shop-router-0909.ipynb",
        "source": "kaggle kernels pull yhay81/shop-router-0909 into pulls_20260909 (2026-09-09)",
        "aliases": [
            "aurax7/kaggriculture-shop-router-reactive-v2",
            "guruprasaathas111/kaggriculture-structured-economic-policy-v2",
        ],
    },
    {
        "agent_id": "oss-shop-router-0908",
        "notebook": PULLS_20260909 / "yhay81__shop-router-0908" / "shop-router-0908.ipynb",
        "source": "kaggle kernels pull yhay81/shop-router-0908 into pulls_20260909 (2026-09-09)",
        "aliases": [
            "navazshfathi/shop-router-0908",
            "nusrati/2715-6",
            "IgorZharov_FarmSignalEngine (local 0908 tar)",
        ],
    },
    {
        "agent_id": "oss-king-v4e-rc4-public",
        "notebook": PULLS_20260909 / "yamakawanin__king-v4e-rc4" / "king-v4e-rc4.ipynb",
        "fallback": PULLS_20260909 / "extracted" / "yamakawanin_main.py",
        "source": "decoded King-v4e RC4 notebook main.py SHA 26ffba52; not the packaged fixture",
        "aliases": [],
    },
    {
        "agent_id": "oss-seven-turn-rescue",
        "notebook": PULLS_20260909 / "dmitriigluzdov__kaggriculture-seven-turn-rescue-best-lb-2800" / "kaggriculture-seven-turn-rescue-best-lb-2800.ipynb",
        "source": "kaggle kernels pull dmitriigluzdov/kaggriculture-seven-turn-rescue-best-lb-2800 (2026-09-09)",
        "aliases": ["flexonafft/kaggriculture-most-powerfull-route"],
    },
    {
        "agent_id": "oss-tschinkel-93-8",
        "notebook": PULLS_20260909 / "thomastschinkel__kaggriculture-93-8-win-rate-public-state-router" / "kaggriculture-93-8-win-rate-public-state-router.ipynb",
        "source": "kaggle kernels pull thomastschinkel/kaggriculture-93-8-win-rate-public-state-router (2026-09-09)",
        "aliases": [],
    },
    {
        "agent_id": "oss-tschinkel-95-5",
        "notebook": PULLS_20260909 / "thomastschinkel__kaggriculture-95-5-win-rate-via-replay-routing" / "kaggriculture-95-5-win-rate-via-replay-routing.ipynb",
        "source": "kaggle kernels pull thomastschinkel/kaggriculture-95-5-win-rate-via-replay-routing (2026-09-09)",
        "aliases": [],
    },
    {
        "agent_id": "oss-farming-score",
        "notebook": PULLS_20260909 / "lynnsakurai__farming-score-a-mathematical-approach" / "farming-score-a-mathematical-approach.ipynb",
        "source": "kaggle kernels pull lynnsakurai/farming-score-a-mathematical-approach payload 1dc166ae (2026-09-09)",
        "aliases": [
            "tokenjunkielabs/titan-arlene-v14-source",
            "kunaldesale2408/kaggriculture-ttv1",
        ],
    },
    {
        "agent_id": "oss-ahmed-v27",
        "notebook": PULLS_20260909 / "ahmedberatozer__notebookfea7d71a35" / "notebookfea7d71a35.ipynb",
        "source": "kaggle kernels pull ahmedberatozer/notebookfea7d71a35 (2026-09-09)",
        "aliases": ["evgendvorkin/kaggriculture (near clone of v27)"],
    },
    {
        "agent_id": "oss-aurax7-reactive-router",
        "notebook": MAIN_OSS / "Yaxon_Kaggriculture_reactive_router" / "kaggriculture-reactive-router.ipynb",
        "fallback_nb": PULLS_20260909 / "aurax7__kaggriculture-reactive-router" / "kaggriculture-reactive-router.ipynb",
        "source": "MAIN Yaxon_Kaggriculture_reactive_router local copy; live aurax7 pull may differ in notebook envelope",
        "aliases": ["aurax7/kaggriculture-reactive-router"],
    },
    {
        "agent_id": "oss-y3uanm-v4-impact",
        "notebook": MAIN_OSS / "y3uanm__kaggriculture-market-impact-router-v4" / "kaggriculture-market-impact-router-v4.ipynb",
        "source": "MAIN y3uanm/kaggriculture-market-impact-router-v4 (Tschinkel 74.5 + _rank_sell_orders)",
        "aliases": [],
    },
    {
        "agent_id": "oss-prvsiyan-soil-remembers",
        "notebook": PULLS_20260909 / "prvsiyan__kaggriculture-frontier-the-soil-remembers-rain" / "kaggriculture-frontier-the-soil-remembers-rain.ipynb",
        "source": "kaggle kernels pull prvsiyan/kaggriculture-frontier-the-soil-remembers-rain (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-prvsiyan-moon-counts",
        "notebook": PULLS_20260909 / "prvsiyan__kaggriculture-frontier-the-moon-counts-melons" / "kaggriculture-frontier-the-moon-counts-melons.ipynb",
        "source": "kaggle kernels pull prvsiyan/kaggriculture-frontier-the-moon-counts-melons (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-gluzdov-cow-placement",
        "notebook": PULLS_20260909 / "dmitriigluzdov__kaggriculture-cow-placement-historical-lb-2531" / "kaggriculture-cow-placement-historical-lb-2531.ipynb",
        "source": "kaggle kernels pull dmitriigluzdov/kaggriculture-cow-placement-historical-lb-2531 (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-mzcao7-forkable",
        "notebook": PULLS_20260909 / "mzcao7__kaggriculture-forkable-baseline-paired-tests" / "kaggriculture-forkable-baseline-paired-tests.ipynb",
        "source": "kaggle kernels pull mzcao7/kaggriculture-forkable-baseline-paired-tests (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-tetsutani-market-smart",
        "notebook": PULLS_20260909 / "tetsutani__market-smart-farming-kaggriculture" / "market-smart-farming-kaggriculture.ipynb",
        "source": "kaggle kernels pull tetsutani/market-smart-farming-kaggriculture (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-tetsutani-shape-the-shop",
        "notebook": PULLS_20260909 / "tetsutani__shape-the-shop-work-the-pasture-kaggriculture" / "shape-the-shop-work-the-pasture-kaggriculture.ipynb",
        "source": "kaggle kernels pull tetsutani/shape-the-shop-work-the-pasture-kaggriculture (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-farming-score-v4",
        "notebook": PULLS_20260909 / "lynnsakurai__farming-score-v4-a-better-shop" / "farming-score-v4-a-better-shop.ipynb",
        "source": "kaggle kernels pull lynnsakurai/farming-score-v4-a-better-shop (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-yamakawanin-adaptive-multi-route",
        "notebook": MAIN_OSS / "yamakawanin__kaggriculture-adaptive-public-state-multi-route" / "kaggriculture-adaptive-public-state-multi-route.ipynb",
        "source": "MAIN yamakawanin/kaggriculture-adaptive-public-state-multi-route",
        "aliases": [],
        "extra": True,
    },
    {
        "agent_id": "oss-ahmed-v25",
        "notebook": PULLS_20260909 / "ahmedberatozer__notebook07b5f4563e" / "notebook07b5f4563e.ipynb",
        "source": "kaggle kernels pull ahmedberatozer/notebook07b5f4563e (2026-09-09)",
        "aliases": [],
        "extra": True,
    },
]


def extract_all(document=None, captured_at=None):
    captured_at = captured_at or utc_now()
    document = document if document is not None else load_catalog()
    results = []
    for spec in EXTRACT_SOURCES:
        agent_id = spec["agent_id"]
        dest = EXTRACT_ROOT / agent_id
        dest.mkdir(parents=True, exist_ok=True)
        notebook = spec.get("notebook")
        written = {}
        used = None
        if notebook and Path(notebook).is_file():
            written = extract_notebook(notebook, dest)
            used = str(notebook)
        if "main.py" not in written and spec.get("fallback_nb") and Path(spec["fallback_nb"]).is_file():
            written = extract_notebook(spec["fallback_nb"], dest)
            used = str(spec["fallback_nb"])
        if "main.py" not in written and spec.get("fallback") and Path(spec["fallback"]).is_file():
            _copy_file(spec["fallback"], dest / "main.py")
            written["main.py"] = "fallback_copy"
            used = str(spec["fallback"])
        if agent_id == "oss-king-v4e-rc4-public" and spec.get("fallback") and Path(spec["fallback"]).is_file():
            _copy_file(spec["fallback"], dest / "main.py")
            written["main.py"] = "fallback_copy"
            used = str(spec["fallback"])
        main_path = dest / "main.py"
        rec = {
            "agent_id": agent_id,
            "written": written,
            "used": used,
            "ok": False,
        }
        if used and main_path.is_file() and "main.py" in written:
            text = main_path.read_text(encoding="utf-8", errors="replace")
            rec["ok"] = (
                "def agent" in text or "def king_" in text or "class Agent" in text
            )
        if rec["ok"]:
            rel = main_path.relative_to(ROOT).as_posix()
            row = {
                "agent_id": agent_id,
                "kind": UNTRACKED_KIND,
                "path": rel,
                "source_sha256": sha256_file(main_path),
                "captured_at": captured_at,
                "source": spec["source"] + ("; file %s" % used if used else ""),
                "optional_in_ci": True,
                "aliases": spec.get("aliases") or [],
            }
            extras = extra_hashes(dest)
            if extras:
                row["extra_sha256"] = extras
            existing = _row_by_id(document).get(agent_id)
            if existing is None:
                append_row(document, row)
                rec["action"] = "appended"
            elif existing.get("source_sha256") != row["source_sha256"]:
                existing["source_sha256"] = row["source_sha256"]
                existing["path"] = row["path"]
                existing["source"] = row["source"]
                existing["extra_sha256"] = row.get("extra_sha256")
                rec["action"] = "updated_extract_sha"
            else:
                rec["action"] = "already_present"
        else:
            rec["action"] = "not_loadable"
            rec["reason"] = "no source file produced a standalone main.py with def agent"
        results.append(rec)
    return document, results


def fingerprint_agents(document, agent_ids=None, seed=0):
    from tools.isolated_file_agent import fingerprint_vs_pass

    rows = document.get("agents", [])
    if agent_ids:
        wanted = set(agent_ids)
        rows = [row for row in rows if row["agent_id"] in wanted]
    reports = []
    for row in rows:
        path = resolve_path(row)
        rec = {"agent_id": row["agent_id"], "path": str(path)}
        if not path.is_file():
            rec["status"] = "MISSING"
            reports.append(rec)
            continue
        try:
            result = fingerprint_vs_pass(str(path), seed=seed)
        except BaseException as exc:
            rec["status"] = "CRASH"
            rec["error"] = repr(exc)
            reports.append(rec)
            continue
        rec.update(result)
        if rec.get("status") == "DONE" and rec.get("digest"):
            record_g0(document, row["agent_id"], rec["digest"], extra={
                "g0_steps": rec.get("steps"),
                "g0_reward": rec.get("reward"),
            })
        reports.append(rec)
    return reports


def cmd_audit(args):
    document = load_catalog(args.catalog)
    failures = audit(
        document,
        include_untracked=args.include_untracked,
        opponents_dir=args.opponents,
    )
    if failures:
        for line in failures:
            print(line)
        return 1
    print("ok", len(document.get("agents", [])), "rows")
    return 0


def cmd_scan(args):
    document = load_catalog(args.catalog)
    extra = scan(document, opponents_dir=args.opponents)
    for line in extra:
        print(line)
    return 1 if extra else 0


def cmd_extract(args):
    document = load_catalog(args.catalog)
    document, results = extract_all(document)
    save_catalog(document, args.catalog)
    for rec in results:
        print(json.dumps(rec, ensure_ascii=False))
    missing = [rec["agent_id"] for rec in results
               if rec["agent_id"] in CANONICAL_UNTRACKED and not rec.get("ok")]
    return 1 if missing else 0


def cmd_fingerprint(args):
    document = load_catalog(args.catalog)
    ids = args.agent_id or None
    reports = fingerprint_agents(document, agent_ids=ids, seed=args.seed)
    save_catalog(document, args.catalog)
    out = ROOT / "src" / "agent" / "experiments" / "results" / "opponent_shelf"
    out.mkdir(parents=True, exist_ok=True)
    (out / "fingerprint.json").write_text(
        json.dumps({"seed": args.seed, "reports": reports}, indent=2) + "\n",
        encoding="utf-8",
    )
    for rec in reports:
        print(rec.get("agent_id"), rec.get("status"), rec.get("digest"))
    bad = [rec for rec in reports if rec.get("status") != "DONE" or not rec.get("digest")]
    return 1 if bad else 0


def cmd_append(args):
    document = load_catalog(args.catalog)
    row = json.loads(Path(args.row).read_text(encoding="utf-8"))
    append_row(document, row)
    save_catalog(document, args.catalog)
    print("appended", row["agent_id"])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG))
    parser.add_argument("--opponents", default=str(DEFAULT_OPPONENTS))
    sub = parser.add_subparsers(dest="command", required=True)
    audit_p = sub.add_parser("audit")
    audit_p.add_argument("--include-untracked", action="store_true")
    sub.add_parser("scan")
    sub.add_parser("extract")
    fp = sub.add_parser("fingerprint")
    fp.add_argument("--seed", type=int, default=0)
    fp.add_argument("--agent-id", action="append")
    ap = sub.add_parser("append")
    ap.add_argument("--row", required=True)
    args = parser.parse_args(argv)
    if args.command == "audit":
        return cmd_audit(args)
    if args.command == "scan":
        return cmd_scan(args)
    if args.command == "extract":
        return cmd_extract(args)
    if args.command == "fingerprint":
        return cmd_fingerprint(args)
    if args.command == "append":
        return cmd_append(args)
    return 2


if __name__ == "__main__":
    mp_mod = __import__("multiprocessing")
    mp_mod.freeze_support()
    raise SystemExit(main())
