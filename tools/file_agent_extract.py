"""Extract notebook main.py cells and rewrite identifiers to local English names.

Verbatim copies stay under .research/file_agents/<name>/verbatim_main.py.
Renamed submission copies are .research/file_agents/<name>/main.py.
Tape zlib/hex payloads are copied byte-for-byte.
"""
from __future__ import annotations

import argparse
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
}


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_writefile_main(notebook_path):
    with open(notebook_path, encoding="utf-8") as handle:
        notebook = json.load(handle)
    found = []
    for cell in notebook.get("cells", []):
        source = cell.get("source", [])
        if isinstance(source, list):
            text = "".join(source)
        else:
            text = str(source)
        stripped = text.lstrip()
        if stripped.startswith("%%writefile main.py"):
            lines = text.splitlines(True)
            body = "".join(lines[1:])
            if body.startswith("\n"):
                body = body[1:]
            found.append(body)
    if not found:
        raise ValueError("no %%writefile main.py cell in %s" % notebook_path)
    return found[0]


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
}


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
        verbatim = extract_writefile_main(notebook)
        renamed = REWRITERS[name](verbatim)
        meta = write_pair(name, verbatim, renamed)
        meta["notebook"] = os.path.relpath(notebook, ROOT)
        rows.append(meta)
        print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
