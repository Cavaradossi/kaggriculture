"""Extract notebook main.py cells and rewrite identifiers to local English names.

Verbatim copies stay under .research/file_agents/<name>/verbatim_main.py.
Renamed submission copies are .research/file_agents/<name>/main.py.
Tape zlib/hex payloads are copied byte-for-byte.
"""
from __future__ import annotations

import argparse
import ast
import base64
import gzip
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NOTEBOOKS = {
    "tschinkel_router": os.path.join(
        ROOT, ".research", "open_source",
        "thomastschinkel__kaggriculture-public-state-router-74-5-win-rate",
        "kaggriculture-public-state-router-74-5-win-rate.ipynb",
    ),
    "yamakawanin_multi_route": os.path.join(
        ROOT, ".research", "open_source",
        "yamakawanin__kaggriculture-adaptive-public-state-multi-route",
        "kaggriculture-adaptive-public-state-multi-route.ipynb",
    ),
    "farming_score": os.path.join(
        ROOT, ".research", "open_source",
        "lynnsakurai__farming-score-a-mathematical-approach",
        "farming-score-a-mathematical-approach.ipynb",
    ),
}

FARMING_SCORE_EXPECTED_SHA256 = (
    "1dc166ae2bf0c56a44fac4482f469b8812968c4cb32459cb9860f5077897a7d4"
)
KING_EXPECTED_SOURCE_SHA256 = (
    "26ffba5273e4432dbc4ec822d5a65b09d3e9f1473c3ce813c528812eeb45779d"
)
GZIP_ASSIGN_NAMES = (
    "RC4_SOURCE_GZIP_B64",
    "RC4_SOURCE_GZIP_B85",
    "SOURCE_GZIP_B64",
    "SOURCE_GZIP_B85",
)


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_main_b64(notebook_path, expected_sha256=None):
    with open(notebook_path, encoding="utf-8") as handle:
        notebook = json.load(handle)
    found = []
    for cell in notebook.get("cells", []):
        source = cell.get("source", [])
        if isinstance(source, list):
            text = "".join(source)
        else:
            text = str(source)
        match = re.search(r"MAIN_B64 = '([^']+)'", text)
        if match:
            found.append((text, match.group(1)))
    if not found:
        raise ValueError("no MAIN_B64 assignment in %s" % notebook_path)
    notebook_text, payload = found[0]
    raw = base64.b64decode(payload)
    digest = _sha256_bytes(raw)
    expected = expected_sha256
    if expected is None:
        match = re.search(
            r'EXPECTED_SOURCE_SHA256 = "([0-9a-f]+)"', notebook_text)
        if match:
            expected = match.group(1)
    if expected and digest != expected:
        raise ValueError("MAIN_B64 sha256 %s != %s" % (digest, expected))
    return raw.decode("utf-8")


def cell_source_text(cell):
    source = cell.get("source", [])
    if isinstance(source, list):
        return "".join(source)
    return str(source)


def iter_cell_texts(notebook_path):
    with open(notebook_path, encoding="utf-8") as handle:
        notebook = json.load(handle)
    for cell in notebook.get("cells", []):
        yield cell_source_text(cell)


def _is_writefile_main(text):
    stripped = text.lstrip()
    if not stripped.startswith("%%writefile"):
        return False
    first = stripped.splitlines()[0].strip()
    parts = first.split(None, 1)
    if len(parts) < 2:
        return False
    target = parts[1].strip()
    return target == "main.py" or target.endswith("/main.py")


def extract_writefile_main(notebook_path):
    found = []
    for text in iter_cell_texts(notebook_path):
        if not _is_writefile_main(text):
            continue
        lines = text.splitlines(True)
        body = "".join(lines[1:])
        if body.startswith("\n"):
            body = body[1:]
        found.append(body)
    if not found:
        raise ValueError("no %%writefile main.py cell in %s" % notebook_path)
    return found[0]


def _strip_cell_magics(text):
    lines = []
    for line in text.splitlines(True):
        if line.startswith("%"):
            continue
        lines.append(line)
    return "".join(lines)


def _assigned_string(tree, names):
    wanted = set(names)
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        targets = [
            target.id for target in node.targets if isinstance(target, ast.Name)
        ]
        if not wanted.intersection(targets):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            continue
        if isinstance(value, str):
            found.append((targets[0], value))
    return found


def extract_agent_source_assign(notebook_path):
    found = []
    for text in iter_cell_texts(notebook_path):
        if "AGENT_SOURCE" not in text:
            continue
        try:
            tree = ast.parse(_strip_cell_magics(text))
        except SyntaxError:
            continue
        for _name, value in _assigned_string(tree, ("AGENT_SOURCE",)):
            found.append(value)
    if not found:
        raise ValueError("no AGENT_SOURCE assignment in %s" % notebook_path)
    return found[0]


def extract_gzip_source(notebook_path, expected_sha256=None):
    found = []
    for text in iter_cell_texts(notebook_path):
        if "GZIP" not in text and "gzip" not in text:
            continue
        try:
            tree = ast.parse(_strip_cell_magics(text))
        except SyntaxError:
            continue
        for name, value in _assigned_string(tree, GZIP_ASSIGN_NAMES):
            found.append((name, value))
    if not found:
        raise ValueError("no gzip source assignment in %s" % notebook_path)
    name, payload = found[0]
    if name.endswith("B85"):
        raw = gzip.decompress(base64.b85decode(payload))
    else:
        raw = gzip.decompress(base64.b64decode(payload))
    digest = _sha256_bytes(raw)
    if expected_sha256 and digest != expected_sha256:
        raise ValueError("gzip source sha256 %s != %s" % (digest, expected_sha256))
    return raw.decode("utf-8")


def payload_has_agent(source):
    return bool(
        re.search(r"^def agent\(", source, flags=re.M)
        or re.search(r"^agent\s*=", source, flags=re.M)
    )


def payload_skip_reason(source):
    if "from src.agent" in source or "import src.agent" in source:
        return "skip_import_src_agent"
    for marker in ("import ctypes", "from ctypes", "cdll", ".so'", '.so"', ".so)"):
        if marker in source:
            return "skip_ctypes_or_so"
    if not payload_has_agent(source):
        return "skip_no_agent"
    return None


def extract_verbatim(notebook_path, expected_sha256=None):
    attempts = (
        ("gzip_source", lambda: extract_gzip_source(
            notebook_path, expected_sha256=expected_sha256)),
        ("main_b64", lambda: extract_main_b64(
            notebook_path, expected_sha256=expected_sha256)),
        ("agent_source", lambda: extract_agent_source_assign(notebook_path)),
        ("writefile_main", lambda: extract_writefile_main(notebook_path)),
    )
    errors = []
    for kind, loader in attempts:
        try:
            return kind, loader()
        except ValueError as exc:
            errors.append("%s: %s" % (kind, exc))
    raise ValueError(
        "no extractable agent in %s (%s)" % (notebook_path, "; ".join(errors)))


def classify_notebook(notebook_path):
    try:
        kind, source = extract_verbatim(notebook_path)
    except ValueError as exc:
        return {
            "extract_kind": None,
            "skip_reason": "skip_no_agent",
            "source_sha256": None,
            "error": str(exc),
        }
    skip = payload_skip_reason(source)
    return {
        "extract_kind": kind,
        "skip_reason": skip,
        "source_sha256": _sha256_bytes(source.encode("utf-8")),
        "error": None,
        "source": source,
    }


def _split_blob_blocks(source):
    """Keep tape payloads untouched while rewriting the rest.

    Protects triple-quoted blocks and any single/double quoted string of at
    least 80 characters (zlib/base85 blobs).
    """
    pattern = re.compile(
        r'("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|\'[^\']{80,}\'|\"[^\"]{80,}\")'
    )
    parts = []
    last = 0
    for match in pattern.finditer(source):
        parts.append(("code", source[last:match.start()]))
        parts.append(("blob", match.group(0)))
        last = match.end()
    parts.append(("code", source[last:]))
    return parts


def _replace_words(text, mapping):
    for old, new in mapping:
        text = re.sub(r"\b" + re.escape(old) + r"\b", new, text)
    return text


TSCHINKEL_MAP = (
    ("YARN_CARROT", "TAPE_YARN_CARROT"),
    ("MILK_GLUT", "TAPE_MILK_GLUT"),
    ("MAX_ORDERS", "MAX_MARKET_ORDERS"),
    ("SHED_CAP", "SHED_CAPACITY"),
    ("_shed_adjacent", "shed_adjacent"),
    ("_switch_ok", "prefix_matches"),
    ("_feature", "public_feature"),
    ("_noop", "action_ignored"),
    ("_ROUTES", "_ROUTE_TAPES"),
    ("_BLOB", "TAPE_BLOB"),
    ("BOARD", "BOARD_SIZE"),
    ("TURNS", "EPISODE_TURNS"),
    ("DECISIONS", "ROUTE_SWITCHES"),
    ("YARN", "TAPE_YARN"),
    ("MAIN", "TAPE_MAIN"),
    ("routes", "load_routes"),
)


def _split_paren_assignment(source, names):
    """Split out a ``NAME = ( ... )`` payload so identifier rewrites cannot touch it."""
    for name in names:
        marker = name + " = ("
        start = source.find(marker)
        if start < 0:
            continue
        end = source.find("\n)\n", start)
        if end < 0:
            continue
        end = end + 2
        return source[:start], source[start:end], source[end:]
    return source, "", ""


def rewrite_tschinkel(source):
    prefix, blob, suffix = _split_paren_assignment(source, ("_BLOB", "TAPE_BLOB"))
    if blob:
        blob = blob.replace("_BLOB", "TAPE_BLOB", 1)

    def rewrite_code(chunk):
        chunk = _replace_words(chunk, TSCHINKEL_MAP)
        chunk = chunk.replace(
            "PASS = {\"farmer\": [\"PASS\"], \"hands\": [], \"market\": []}",
            "EMPTY_ACTION = {\"farmer\": [\"PASS\"], \"hands\": [], \"market\": []}",
        )
        chunk = re.sub(r"\belse PASS\b", "else EMPTY_ACTION", chunk)
        chunk = chunk.replace("class Agent:", "class SeasonSession:")
        chunk = re.sub(r"\bAgent\(\)", "SeasonSession()", chunk)
        chunk = re.sub(r"\b_A\b", "_SESSION", chunk)
        chunk = re.sub(r"\bself\.R\b", "self.route_tapes", chunk)
        chunk = re.sub(r"\bself\.cur\b", "self.current_tape", chunk)
        chunk = re.sub(r"\bself\._fs_for\b", "self._future_sells_tape", chunk)
        chunk = re.sub(r"\bself\._fs\b", "self._future_sells_table", chunk)
        chunk = re.sub(
            r"^def agent\(obs\):",
            "def agent(observation, configuration):",
            chunk,
            flags=re.M,
        )
        chunk = re.sub(r"\bobs\b", "observation", chunk)
        chunk = re.sub(r"\bact\b", "action", chunk)
        chunk = re.sub(r"\binvs\b", "inventories", chunk)
        chunk = re.sub(r"\binv\b", "inventory", chunk)
        chunk = re.sub(r"\bpriv\b", "private_state", chunk)
        chunk = re.sub(r"\bme\b", "player", chunk)
        chunk = re.sub(r"\bfeat\b", "feature_name", chunk)
        chunk = re.sub(r"\bthr\b", "threshold", chunk)
        chunk = re.sub(r"\bproj\b", "projected_shed", chunk)
        return chunk

    text = rewrite_code(prefix) + blob + rewrite_code(suffix)
    text = re.sub(
        r'^"""[\s\S]*?"""\n',
        '"""Replay a recorded season and switch tapes from public shop, price, and milk inventory."""\n',
        text,
        count=1,
    )
    text = text.replace(
        "def agent(observation, configuration):",
        "def agent(observation, configuration):  # configuration unused",
        1,
    )
    return text.rstrip() + "\n"


def rewrite_farming_score(source):
    text = rewrite_tschinkel(source)
    text = re.sub(
        r"^def _terminal_settlement\(",
        "def terminal_settlement(",
        text,
        flags=re.M,
    )
    text = re.sub(r"\b_terminal_settlement\b", "terminal_settlement", text)
    return text


YAMAKAWA_MAP = (
    ("_v22r2_kawa_route_label", "kawa_shop_route_label"),
    ("_EMR_T504_MIN_OWN_GOOSE", "late_feed_min_own_goose"),
    ("_EMR_INTERVENTION_TURNS", "regime_overlay_turns"),
    ("_EMR_ACTIVE", "regime_active"),
    ("_EMR_TRACE", "regime_trace"),
    ("_emr_public_counts", "public_tile_counts"),
    ("_emr_base_agent", "regime_base_action"),
    ("_kaggle_submission_entrypoint", "wrap_route_failure"),
    ("_expert_hybrid_tape_actions", "expert_hybrid_tape_actions"),
)


def rewrite_yamakawanin(source):
    agent_defs = {"n": 0}

    def rewrite_code(chunk):
        chunk = re.sub(r"^# === V22.*\n(?:#.*\n)*", "", chunk, flags=re.M)
        chunk = re.sub(
            r"^# Causal expert-tape decomposition\..*\n(?:#.*\n)*",
            "",
            chunk,
            flags=re.M,
        )
        chunk = re.sub(
            r"^# This must be the final newly-bound callable.*\n(?:#.*\n)*",
            "",
            chunk,
            flags=re.M,
        )
        chunk = re.sub(
            r"^# === PUBLIC-STATE EXPERT MARKET REGIME CONTROLLER:.*\n",
            "",
            chunk,
            flags=re.M,
        )
        chunk = _replace_words(chunk, YAMAKAWA_MAP)
        chunk = chunk.replace(
            "_expert_hybrid_base_agent = agent",
            "route_policy = choose_route_action",
        )
        chunk = chunk.replace("_expert_hybrid_base_agent", "route_policy")

        def _rename_agent(_match):
            agent_defs["n"] += 1
            if agent_defs["n"] == 1:
                return "def choose_route_action(observation, configuration=None):"
            if agent_defs["n"] == 2:
                return "def choose_farmer_overlay(observation, configuration=None):"
            return "def agent(observation, configuration):"

        chunk = re.sub(
            r"^def agent\(obs, configuration=None\):",
            _rename_agent,
            chunk,
            flags=re.M,
        )
        chunk = re.sub(
            r"\ndef kaggle_agent\(observation, configuration\):\n    return agent\(observation, configuration\)\n?",
            "\n",
            chunk,
        )
        chunk = chunk.replace("BreakingStrictV1 failure", "route policy failed")
        chunk = chunk.replace("PublicRegimeV1 failure", "market overlay failed")
        chunk = re.sub(r"\bobs\b", "observation", chunk)
        chunk = re.sub(
            r"^def _call\(module, observation, configuration=None\):",
            "def call_tape(module, observation, configuration=None):",
            chunk,
            flags=re.M,
        )
        chunk = re.sub(r"\b_call\b", "call_tape", chunk)
        chunk = re.sub(r"^def _seat\(", "def seat_index(", chunk, flags=re.M)
        chunk = re.sub(r"\b_seat\b", "seat_index", chunk)
        chunk = re.sub(r"^def _select\(", "def select_route(", chunk, flags=re.M)
        chunk = re.sub(r"\b_select\b", "select_route", chunk)
        chunk = re.sub(r"^def _sell_totals\(", "def sell_totals(", chunk, flags=re.M)
        chunk = re.sub(r"\b_sell_totals\b", "sell_totals", chunk)
        chunk = re.sub(
            r"^def _apply_market_delta\(",
            "def apply_market_delta(",
            chunk,
            flags=re.M,
        )
        chunk = re.sub(r"\b_apply_market_delta\b", "apply_market_delta", chunk)
        chunk = re.sub(r"^def _load_payload\(", "def load_payload(", chunk, flags=re.M)
        chunk = re.sub(r"\b_load_payload\b", "load_payload", chunk)
        return chunk

    parts = []
    last = 0
    for match in re.finditer(
        r"^((?:_MOON_PAYLOAD|_MUTOY_PAYLOAD|_MUNIB_PAYLOAD|_EXPERT_TAPE_B85) = ')",
        source,
        flags=re.M,
    ):
        parts.append(("code", source[last:match.start()]))
        close = source.find("'\n", match.end())
        if close < 0:
            raise ValueError("unterminated payload assignment at %s" % match.group(1))
        parts.append(("blob", source[match.start():close + 1]))
        last = close + 1
    parts.append(("code", source[last:]))
    out = []
    for kind, chunk in parts:
        out.append(chunk if kind == "blob" else rewrite_code(chunk))
    text = "".join(out)
    text = re.sub(
        r'^"""[\s\S]*?"""\n',
        '"""Replay recorded seasons and overlay public-state market repairs."""\n',
        text,
        count=1,
    )
    return text.rstrip() + "\n"


REWRITERS = {
    "tschinkel_router": rewrite_tschinkel,
    "yamakawanin_multi_route": rewrite_yamakawanin,
    "farming_score": rewrite_farming_score,
}


FORBIDDEN_PAYLOAD_MARKERS = (
    "import ctypes",
    "from src.agent",
    "import src.agent",
    "cdll",
    ".so'",
    '.so"',
)


def _reject_forbidden_payload(source, name):
    lowered = source
    for marker in FORBIDDEN_PAYLOAD_MARKERS:
        if marker in lowered:
            raise SystemExit(
                "forbidden payload %r in %s extract" % (marker, name))
    if not re.search(r"^def agent\(", source, flags=re.M):
        raise SystemExit("file agent %s has no def agent" % name)


def write_pair(name, verbatim, renamed):
    dest_dir = os.path.join(ROOT, ".research", "file_agents", name)
    os.makedirs(dest_dir, exist_ok=True)
    verbatim_path = os.path.join(dest_dir, "verbatim_main.py")
    renamed_path = os.path.join(dest_dir, "main.py")
    with open(verbatim_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(verbatim if verbatim.endswith("\n") else verbatim + "\n")
    with open(renamed_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(renamed if renamed.endswith("\n") else renamed + "\n")
    meta = {
        "name": name,
        "verbatim_sha256": _sha256_file(verbatim_path),
        "renamed_sha256": _sha256_file(renamed_path),
        "verbatim_bytes": os.path.getsize(verbatim_path),
        "renamed_bytes": os.path.getsize(renamed_path),
    }
    with open(os.path.join(dest_dir, "extract_meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, indent=2)
        handle.write("\n")
    return meta


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", choices=sorted(NOTEBOOKS), default=None)
    args = parser.parse_args(argv)
    names = [args.name] if args.name else list(NOTEBOOKS)
    rows = []
    for name in names:
        notebook = NOTEBOOKS[name]
        if name == "farming_score":
            verbatim = extract_main_b64(
                notebook, FARMING_SCORE_EXPECTED_SHA256)
        else:
            verbatim = extract_writefile_main(notebook)
        _reject_forbidden_payload(verbatim, name)
        renamed = REWRITERS[name](verbatim)
        _reject_forbidden_payload(renamed, name)
        meta = write_pair(name, verbatim, renamed)
        meta["notebook"] = os.path.relpath(notebook, ROOT)
        rows.append(meta)
        print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
