#!/usr/bin/env python3
"""OSS lineage DAG helpers. Offline only. Does not start arena games."""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import lzma
import re
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.audit_open_source import assert_external_evidence  # noqa: E402
from tools.opponent_shelf import (  # noqa: E402
    B64_RE,
    _maybe_decompress,
    _try_b64,
    extract_notebook,
    sha256_file,
)

DAG_PATH = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
FAMILIES_PATH = ROOT / "replay_catalog" / "references" / "oss-families.json"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "oss_lineage_arena"
IDENTITY_PATH = RESULTS / "identity.json"
SALE_WINDOW_SCREEN = RESULTS / "sale_window_skins.json"
FAMILY13 = "tape-shoprouter-first2shops144-plan648-13"
FAMILY14 = "tape-shoprouter-first2shops144-plan648-14"
TWO_COINS_NODE = "dmitriigluzdov/kaggriculture-two-coins-one-sheep-lb-2650"
HERD_SAFE_2700_NODE = "dmitriigluzdov/kaggriculture-herd-safe-sale-window-lb-2700"
PRODUCTION_0909 = "production-0909"
DIGEST_0909 = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
REWARD_0909 = 195736.0
SALE_WINDOW_INGEST = (
    {
        "slug": "dmitriigluzdov/kaggriculture-herd-safe-sale-window-lb-2700",
        "overlay": "repair",
        "overlay_detail": (
            "Same main/router/policy/actions as Two Coins; settings sale_horizon 3 "
            "instead of 2. Overlay still starts at step 288. Seed 0 vs PASS digest "
            "294837d1… reward 195776; Two Coins is 1c5e277a… / 195817. vs-PASS cash "
            "is identity, not W/D/L."
        ),
        "same_as": None,
        "derived_from": TWO_COINS_NODE,
    },
    {
        "slug": "leoprovorov/two-coins-at-high-noon-small-improvement",
        "overlay": "repair",
        "overlay_detail": (
            "First 960 router lines identical to Two Coins. Appended mirror overlay "
            "sets SALE_HORIZON=3 only if public farm tile similarity >= 0.90 for 6 "
            "steps and rival money-delta matches a horizon-2 probe. vs PASS seed 0 "
            "digest equals Two Coins; the extra path is dormant against PASS. Not a "
            "byte-identical notebook skin."
        ),
        "same_as": TWO_COINS_NODE,
        "derived_from": TWO_COINS_NODE,
    },
    {
        "slug": "hgh1024/kaggriculture-herd-safe-v2-sale-horizon-2",
        "overlay": "clone",
        "overlay_detail": (
            "Byte-identical hot-path files to Two Coins including sale_horizon 2. "
            "Notebook wrapper only. Discard from analysis."
        ),
        "same_as": TWO_COINS_NODE,
        "derived_from": TWO_COINS_NODE,
    },
    {
        "slug": "sunil123kumar/kaggriculture-sale-window",
        "overlay": "clone",
        "overlay_detail": (
            "Byte-identical hot-path files to Herd-Safe 2700 including sale_horizon 3. "
            "Clone of the horizon-3 variant, not of Two Coins 2600. Discard from analysis."
        ),
        "same_as": HERD_SAFE_2700_NODE,
        "derived_from": HERD_SAFE_2700_NODE,
    },
)
ALLOWED_EDGES = {
    "derived_from",
    "shares_payload_with",
    "wraps",
    "behaviorally_same_as",
    "behaviorally_distinct_from",
}
ALLOWED_OVERLAYS = {
    "repair", "economic", "terminal_search", "livestock", "packaging", "clone", "none",
}
ENGINE_PIN = "kaggle-environments==1.32.7"

# 13-tape wrap candidates already pulled locally. C++ / no agent() stay nodes only.
WRAP_CANDIDATES = (
    {
        "node_id": "production-0909",
        "arena_id": "production_0909",
        "overlay": "repair",
        "source": "yhay81/shop-router-0909",
        "main": ROOT / "tests" / "fixtures" / "opponents" / "oss-shop-router-0909" / "main.py",
        "is_chassis": True,
    },
    {
        "node_id": "guruprasaathas111/kaggriculture-structured-economic-policy-v2",
        "arena_id": "guru_economic",
        "overlay": "economic",
        "source": "guruprasaathas111/kaggriculture-structured-economic-policy-v2",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-guru-economic-policy" / "main.py",
    },
    {
        "node_id": "reyhanksatria/kaggriculture-dynamic-route-agent",
        "arena_id": "reyhan_repair",
        "overlay": "repair",
        "source": "reyhanksatria/kaggriculture-dynamic-route-agent",
        "main": ROOT / ".research" / "open_source" / "extracted_hot_20260910"
        / "reyhanksatria__kaggriculture-dynamic-route-agent" / "decoded" / "main.py",
    },
    {
        "node_id": "tetsutani/market-smart-farming-kaggriculture",
        "arena_id": "market_smart",
        "overlay": "terminal_search",
        "source": "tetsutani/market-smart-farming-kaggriculture",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-tetsutani-market-smart" / "main.py",
    },
    {
        "node_id": "dmitriigluzdov/kaggriculture-7-turn-rescue-historical-lb-2800",
        "arena_id": "seven_turn",
        "overlay": "terminal_search",
        "source": "dmitriigluzdov/kaggriculture-7-turn-rescue-historical-lb-2800",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-seven-turn-historical" / "main.py",
        "fallback_main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-seven-turn-rescue" / "main.py",
    },
    {
        "node_id": "prvsiyan/kaggriculture-frontier-the-moon-counts-melons",
        "arena_id": "moon_packaging",
        "overlay": "packaging",
        "source": "prvsiyan/kaggriculture-frontier-the-moon-counts-melons",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-prvsiyan-moon-counts" / "main.py",
    },
    {
        "node_id": "prvsiyan/kaggriculture-frontier-the-soil-remembers-rain",
        "arena_id": "soil_livestock",
        "overlay": "livestock",
        "source": "prvsiyan/kaggriculture-frontier-the-soil-remembers-rain",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-prvsiyan-soil-remembers-hot" / "main.py",
    },
    {
        "node_id": "dmitriigluzdov/kaggriculture-two-coins-one-sheep-lb-2650",
        "arena_id": "two_coins_repair",
        "overlay": "repair",
        "source": "dmitriigluzdov/kaggriculture-two-coins-one-sheep-lb-2650",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-two-coins-lb-2650" / "main.py",
    },
    {
        "node_id": "crystalbaby/market-smart-farming-kaggriculture",
        "arena_id": "crystalbaby_clone",
        "overlay": "clone",
        "source": "crystalbaby/market-smart-farming-kaggriculture",
        "main": ROOT / ".research" / "open_source" / "extracted_agents"
        / "oss-crystalbaby-market-smart" / "main.py",
    },
)

SIMPLE_0911 = ROOT / ".research" / "open_source" / "extracted_agents" / "oss-shop-router-0911-simple" / "main.py"
TSCHINKEL = ROOT / "tests" / "fixtures" / "submissions" / "tschinkel" / "main.py"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def family13_tape_set(families=None):
    doc = families or load_json(FAMILIES_PATH)
    row = next(item for item in doc["families"] if item["family_id"] == FAMILY13)
    return set(row["tape_sha256"])


def canonical_tape_hashes(obj):
    if isinstance(obj, dict) and "tapes" in obj:
        obj = obj["tapes"]
    if not isinstance(obj, list):
        return []
    hashes = []
    for tape in obj:
        blob = json.dumps(tape, sort_keys=True, separators=(",", ":")).encode()
        hashes.append(hashlib.sha256(blob).hexdigest())
    return hashes


INLINE_TAPE_RE = re.compile(
    r"_(?:INLINE_)?TAPES\s*=\s*json\.loads\(\s*(?:lzma|zlib)\.decompress\(\s*base64\.b85decode\(\s*'([^']+)'",
)


def load_inline_tapes(main_path):
    text = Path(main_path).read_text(encoding="utf-8", errors="replace")
    match = INLINE_TAPE_RE.search(text)
    if not match:
        return None
    raw = base64.b85decode(match.group(1))
    try:
        data = lzma.decompress(raw)
    except lzma.LZMAError:
        data = zlib.decompress(raw)
    return json.loads(data)


def load_actions_object(main_path):
    main_path = Path(main_path)
    sidecar = main_path.with_name("actions.json")
    if sidecar.is_file():
        return json.loads(sidecar.read_text(encoding="utf-8-sig"))
    if main_path.is_file():
        return load_inline_tapes(main_path)
    return None


def tape_overlap_with_family13(main_path, family_tapes=None):
    actions = load_actions_object(main_path)
    if actions is None:
        return []
    hashes = canonical_tape_hashes(actions)
    family = family_tapes or family13_tape_set()
    return sorted(set(hashes) & family)


def has_python_agent(main_path):
    path = Path(main_path)
    if not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    if path.suffix.lower() in {".cpp", ".cc", ".hpp"}:
        return False
    return "def agent" in text


def resolve_main(candidate):
    main = Path(candidate["main"])
    if main.is_file():
        return main
    fallback = candidate.get("fallback_main")
    if fallback and Path(fallback).is_file():
        return Path(fallback)
    return main


def load_dag():
    return assert_external_evidence(load_json(DAG_PATH), DAG_PATH)


def save_dag(document):
    write_json(DAG_PATH, document)


def upsert_node(document, node):
    nodes = document.setdefault("nodes", [])
    for index, existing in enumerate(nodes):
        if existing.get("id") == node["id"]:
            merged = dict(existing)
            merged.update(node)
            nodes[index] = merged
            return merged
    nodes.append(node)
    return node


def upsert_edge(document, edge):
    if edge["type"] not in ALLOWED_EDGES:
        raise ValueError("unsupported edge type %s" % edge["type"])
    edges = document.setdefault("edges", [])
    for index, existing in enumerate(edges):
        if (existing.get("type"), existing.get("from"), existing.get("to")) == (
            edge["type"], edge["from"], edge["to"]
        ):
            merged = dict(existing)
            merged.update(edge)
            edges[index] = merged
            return merged
    edges.append(edge)
    return edge


def add_0911_family(document=None):
    """Register the 14-tape family. Does not claim payload overlap with the 13-tape family."""
    dag = document or load_dag()
    families = load_json(FAMILIES_PATH)
    simple = next(node for node in dag["nodes"] if node["id"] == "yhay81/shop-router-0911-simple")
    tapes = list(simple["tape_sha256"])
    family13 = family13_tape_set(families)
    overlap = sorted(set(tapes) & family13)
    if overlap:
        raise ValueError("0911 tapes unexpectedly overlap the 13-tape family")
    existing_ids = [item["family_id"] for item in families["families"]]
    if FAMILY14 not in existing_ids:
        families["families"].insert(
            existing_ids.index(FAMILY13) + 1,
            {
                "family_id": FAMILY14,
                "switches": [
                    {"step": 144, "feature": "first_two_shops"},
                    {"step": 648, "feature": "terminal_plan_2"},
                ],
                "n_tapes": 14,
                "tape_len": 719,
                "named_shop_pairs": 64,
                "tape_sha256": tapes,
                "members": [
                    {
                        "source": "yhay81/shop-router-0911-simple",
                        "notebook_sha256": simple["notebook_sha256"],
                        "overlay": "none",
                        "overlay_detail": (
                            "Public simplified 14-tape chassis; omits repair, weed, "
                            "inventory, buy/sell, and terminal collection. Not the "
                            "author's private 0911."
                        ),
                        "captured_at": simple["smoke720_vs_pass"]["captured_at"],
                        "license_status": "UNVERIFIED",
                    }
                ],
                "note": (
                    "New chassis, not a patch of the 13-tape family. Canonical tape "
                    "sha256 intersection with tape-shoprouter-first2shops144-plan648-13 "
                    "is empty. derived_from 0909 is author lineage only; do not add "
                    "shares_payload_with to the 13-tape family."
                ),
            },
        )
        families["captured_at"] = utc_now()
        families["source"] = (
            families.get("source", "")
            + " 2026-09-11 append tape-shoprouter-first2shops144-plan648-14 from "
            "yhay81/shop-router-0911-simple extract; canonical tapes do not overlap "
            "the 13-tape family."
        ).strip()
        write_json(FAMILIES_PATH, families)
    upsert_node(dag, {
        "id": "family:%s" % FAMILY14,
        "kind": "tape_family",
        "family_id": FAMILY14,
        "n_tapes": 14,
        "catalog": "replay_catalog/references/oss-families.json",
        "independently_loadable": False,
        "closed_loop_games": False,
    })
    upsert_edge(dag, {
        "type": "shares_payload_with",
        "from": "yhay81/shop-router-0911-simple",
        "to": "family:%s" % FAMILY14,
        "evidence": "Member of tape-shoprouter-first2shops144-plan648-14. Empty overlap with the 13-tape family.",
    })
    simple["family_id"] = FAMILY14
    dag["note"] = (
        "Provenance graph, not a ranking and not a promotion gate. Does not replace "
        "oss-families.json or opponent_shelf.json. shares_payload_with requires canonical "
        "tape sha256 overlap. wraps requires a loadable Python agent() and tape overlap "
        "with the 0909 chassis. Scanner output must not draw edges or start games."
    )
    dag["captured_at"] = utc_now()
    save_dag(dag)
    return dag


def add_wrap(node_id, overlay, main_path, digest=None, reward=None, skip_if_no_overlap=True):
    if overlay not in ALLOWED_OVERLAYS:
        raise ValueError("overlay must be one of %s" % sorted(ALLOWED_OVERLAYS))
    dag = load_dag()
    main_path = Path(main_path)
    loadable = has_python_agent(main_path)
    overlap = tape_overlap_with_family13(main_path) if loadable else []
    node = {
        "id": node_id,
        "kind": "notebook" if "/" in node_id else "extract",
        "overlay": overlay,
        "family_id": FAMILY13,
        "independently_loadable": loadable,
        "closed_loop_games": False,
    }
    try:
        node["extract_path"] = str(main_path.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        node["extract_path"] = str(main_path)
    if main_path.is_file():
        node["main_sha256"] = sha256_file(main_path)
        sidecar = main_path.with_name("actions.json")
        if sidecar.is_file():
            node["actions_file_sha256"] = sha256_file(sidecar)
    if digest:
        node["smoke720_vs_pass"] = {
            "status": "DONE",
            "seed": 0,
            "opponent": "pass",
            "g0_pass_digest": digest,
            "reward": reward,
            "harness": "tools.isolated_file_agent.fingerprint_vs_pass",
            "engine_pin": ENGINE_PIN,
        }
    upsert_node(dag, node)
    if loadable and overlap and node_id not in {"production-0909", "yhay81/shop-router-0909"}:
        upsert_edge(dag, {
            "type": "wraps",
            "from": node_id,
            "to": "yhay81/shop-router-0909",
            "overlay": overlay,
            "tape_sha256_overlap": overlap,
            "evidence": (
                "Loadable Python agent() wrapping the 13-tape 0909 chassis. "
                "Canonical tape sha256 intersection is non-empty."
            ),
        })
        upsert_edge(dag, {
            "type": "shares_payload_with",
            "from": node_id,
            "to": "family:%s" % FAMILY13,
            "evidence": "Canonical tape sha256 overlap with tape-shoprouter-first2shops144-plan648-13.",
        })
    elif skip_if_no_overlap and loadable and not overlap:
        node["independently_loadable"] = True
        node["wraps_skipped"] = "no_tape_overlap_with_13"
        upsert_node(dag, node)
    dag["captured_at"] = utc_now()
    save_dag(dag)
    return node


def upsert_family_member(families, family_id, member):
    family = next(item for item in families["families"] if item["family_id"] == family_id)
    members = family.setdefault("members", [])
    for index, existing in enumerate(members):
        if existing.get("source") == member["source"]:
            merged = dict(existing)
            merged.update(member)
            members[index] = merged
            return merged
    members.append(member)
    return member


def g0_probe():
    return {
        "kind": "g0_pass_digest",
        "engine_pin": ENGINE_PIN,
        "seed": 0,
        "opponent": "pass",
        "harness": "tools.isolated_file_agent.fingerprint_vs_pass",
    }


def ingest_sale_window(screen_path=None):
    """Register the 2026-09-12 sale-window pulls. Does not start games."""
    screen_path = Path(screen_path) if screen_path else SALE_WINDOW_SCREEN
    screen = assert_external_evidence(load_json(screen_path), screen_path)
    by_slug = {row["slug"]: row for row in screen["rows"]}
    dag = load_dag()
    families = assert_external_evidence(load_json(FAMILIES_PATH), FAMILIES_PATH)
    captured = screen["captured_at"]
    two_coins = next(node for node in dag["nodes"] if node["id"] == TWO_COINS_NODE)
    two_digest = two_coins["smoke720_vs_pass"]["g0_pass_digest"]
    two_reward = two_coins["smoke720_vs_pass"]["reward"]
    for spec in SALE_WINDOW_INGEST:
        row = by_slug[spec["slug"]]
        if row.get("probe_status") != "DONE" or not row.get("digest"):
            raise ValueError("sale-window screen missing digest for %s" % spec["slug"])
        add_wrap(
            spec["slug"],
            spec["overlay"],
            ROOT / ".research" / "open_source" / "extracted_agents"
            / row["agent_id"] / "main.py",
            digest=row["digest"],
            reward=row.get("reward"),
        )
        dag = load_dag()
        extra = {
            "id": spec["slug"],
            "notebook_sha256": row["notebook_sha256"],
            "overlay_detail": spec["overlay_detail"],
            "closed_loop_games": False,
            "sale_horizon": (row.get("settings") or {}).get("sale_horizon"),
        }
        upsert_node(dag, extra)
        upsert_edge(dag, {
            "type": "derived_from",
            "from": spec["slug"],
            "to": spec["derived_from"],
            "evidence": spec["overlay_detail"],
        })
        if spec["same_as"]:
            parent = next(node for node in dag["nodes"] if node["id"] == spec["same_as"])
            parent_digest = parent["smoke720_vs_pass"]["g0_pass_digest"]
            if row["digest"] != parent_digest:
                raise ValueError("%s digest does not match %s" % (spec["slug"], spec["same_as"]))
            upsert_edge(dag, {
                "type": "behaviorally_same_as",
                "from": spec["slug"],
                "to": spec["same_as"],
                "probe": g0_probe(),
                "digest": row["digest"],
                "evidence": (
                    "Seed 0 vs PASS action digest matches %s. vs-PASS cash is identity, "
                    "not W/D/L." % spec["same_as"]
                ),
            })
        if row["digest"] != two_digest:
            upsert_edge(dag, {
                "type": "behaviorally_distinct_from",
                "from": spec["slug"],
                "to": TWO_COINS_NODE,
                "probe": g0_probe(),
                "from_digest": row["digest"],
                "to_digest": two_digest,
                "from_reward": row.get("reward"),
                "to_reward": two_reward,
                "evidence": (
                    "Seed 0 vs PASS digest differs from Two Coins. vs-PASS cash is "
                    "identity, not W/D/L."
                ),
            })
        if row["digest"] != DIGEST_0909:
            upsert_edge(dag, {
                "type": "behaviorally_distinct_from",
                "from": spec["slug"],
                "to": PRODUCTION_0909,
                "probe": g0_probe(),
                "from_digest": row["digest"],
                "to_digest": DIGEST_0909,
                "from_reward": row.get("reward"),
                "to_reward": REWARD_0909,
                "evidence": (
                    "Seed 0 vs PASS digest differs from production 0909. vs-PASS cash "
                    "is identity, not W/D/L."
                ),
            })
        save_dag(dag)
        upsert_family_member(families, FAMILY13, {
            "source": spec["slug"],
            "notebook_sha256": row["notebook_sha256"],
            "overlay": spec["overlay"],
            "overlay_detail": spec["overlay_detail"],
            "captured_at": captured,
            "license_status": "UNVERIFIED",
        })
    dag = load_dag()
    dag["captured_at"] = captured
    if "sale-window screen" not in (dag.get("source") or ""):
        dag["source"] = (
            "%s; 2026-09-12 sale-window screen: %s"
            % (dag.get("source") or "", screen["source"])
        ).strip("; ")
    save_dag(dag)
    families["captured_at"] = captured
    if "sale-window screen" not in (families.get("source") or ""):
        families["source"] = (
            "%s 2026-09-12T03:29:07Z append sale-window screen members from "
            "kaggle kernels pull -p .research/open_source/pulls_20260912T0323Z -m plus "
            "fingerprint_vs_pass seed 0 vs PASS (engine 1.32.7)."
            % families["source"]
        )
    write_json(FAMILIES_PATH, families)
    return dag


def ensure_soil_extract():
    dest = ROOT / ".research" / "open_source" / "extracted_agents" / "oss-prvsiyan-soil-remembers-hot"
    main = dest / "main.py"
    if main.is_file() and has_python_agent(main):
        return main
    nb_path = (
        ROOT / ".research" / "open_source" / "pulls_20260910T160000Z"
        / "prvsiyan__kaggriculture-frontier-the-soil-remembers-rain"
        / "kaggriculture-frontier-the-soil-remembers-rain.ipynb"
    )
    if not nb_path.is_file():
        return main
    notebook = json.loads(nb_path.read_text(encoding="utf-8-sig"))
    cell = notebook["cells"][3]
    text = cell.get("source") or ""
    if isinstance(text, list):
        text = "".join(text)
    tree = ast.parse(text)
    agent_source = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id == "AGENT_SOURCE":
                agent_source = ast.literal_eval(node.value)
    if not agent_source:
        return main
    dest.mkdir(parents=True, exist_ok=True)
    main.write_text(agent_source, encoding="utf-8", newline="\n")
    return main


def ensure_two_coins_actions():
    dest = ROOT / ".research" / "open_source" / "extracted_agents" / "oss-two-coins-lb-2650"
    actions = dest / "actions.json"
    if actions.is_file():
        return actions
    nb_path = (
        ROOT / ".research" / "open_source" / "pulls_20260910T160000Z"
        / "dmitriigluzdov__kaggriculture-two-coins-one-sheep-lb-2650"
        / "kaggriculture-two-coins-one-sheep-lb-2650.ipynb"
    )
    if not nb_path.is_file():
        return actions
    notebook = json.loads(nb_path.read_text(encoding="utf-8-sig"))
    cell = notebook["cells"][11]
    text = cell.get("source") or ""
    if isinstance(text, list):
        text = "".join(text)
    blobs = B64_RE.findall(text)
    if not blobs:
        return actions
    unpacked = _maybe_decompress(_try_b64(max(blobs, key=len)))
    dest.mkdir(parents=True, exist_ok=True)
    actions.write_bytes(unpacked)
    return actions


def ensure_notebook_extract(nb_path, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    if not Path(nb_path).is_file():
        return {}
    return extract_notebook(nb_path, dest)


def prepare_extracts():
    pulls = ROOT / ".research" / "open_source" / "pulls_20260910T160000Z"
    ensure_notebook_extract(
        pulls / "dmitriigluzdov__kaggriculture-two-coins-one-sheep-lb-2650"
        / "kaggriculture-two-coins-one-sheep-lb-2650.ipynb",
        ROOT / ".research" / "open_source" / "extracted_agents" / "oss-two-coins-lb-2650",
    )
    ensure_two_coins_actions()
    ensure_notebook_extract(
        pulls / "crystalbaby__market-smart-farming-kaggriculture"
        / "market-smart-farming-kaggriculture.ipynb",
        ROOT / ".research" / "open_source" / "extracted_agents" / "oss-crystalbaby-market-smart",
    )
    ensure_notebook_extract(
        pulls / "dmitriigluzdov__kaggriculture-7-turn-rescue-historical-lb-2800"
        / "kaggriculture-7-turn-rescue-historical-lb-2800.ipynb",
        ROOT / ".research" / "open_source" / "extracted_agents" / "oss-seven-turn-historical",
    )
    ensure_soil_extract()


def fingerprint_one(candidate):
    from tools.isolated_file_agent import fingerprint_vs_pass

    main = resolve_main(candidate)
    row = {
        "node_id": candidate["node_id"],
        "arena_id": candidate["arena_id"],
        "overlay": candidate["overlay"],
        "source": candidate["source"],
        "path": str(main),
        "is_chassis": bool(candidate.get("is_chassis")),
    }
    if not main.is_file():
        row["status"] = "not_loadable"
        row["reason"] = "missing_file"
        return row
    if not has_python_agent(main):
        row["status"] = "not_loadable"
        row["reason"] = "no_python_agent"
        return row
    row["main_sha256"] = sha256_file(main)
    sidecar = main.with_name("actions.json")
    if sidecar.is_file():
        row["actions_file_sha256"] = sha256_file(sidecar)
    row["tape_overlap_family13"] = tape_overlap_with_family13(main)
    probe = fingerprint_vs_pass(str(main), seed=0, startup_timeout=90.0, action_timeout=180.0)
    row["status"] = probe.get("status")
    row["digest"] = probe.get("digest")
    row["reward"] = probe.get("reward")
    row["steps"] = probe.get("steps")
    row["error"] = probe.get("error")
    return row


def dedupe_identity(rows):
    """Keep one arena representative per seed-0-vs-PASS digest."""
    by_digest = {}
    unique = []
    aliases = []
    for row in rows:
        digest = row.get("digest")
        if row.get("status") != "DONE" or not digest:
            continue
        if digest not in by_digest:
            by_digest[digest] = row
            unique.append(row)
        else:
            aliases.append({
                "arena_id": row["arena_id"],
                "node_id": row["node_id"],
                "same_digest_as": by_digest[digest]["arena_id"],
                "digest": digest,
            })
    wrap_pool = [
        row for row in unique
        if row.get("tape_overlap_family13") or row.get("is_chassis")
    ]
    return unique, aliases, wrap_pool


def apply_identity_to_dag(rows):
    chassis_digest = None
    chassis_reward = None
    for row in rows:
        if row.get("is_chassis") and row.get("digest"):
            chassis_digest = row["digest"]
            chassis_reward = row.get("reward")
        if row.get("status") != "DONE" or not row.get("digest"):
            if row.get("status") == "not_loadable":
                add_wrap(row["node_id"], row["overlay"], row["path"], skip_if_no_overlap=True)
            continue
        add_wrap(
            row["node_id"],
            row["overlay"],
            row["path"],
            digest=row["digest"],
            reward=row.get("reward"),
        )
    dag = load_dag()
    if chassis_digest:
        for row in rows:
            if row.get("is_chassis") or row.get("status") != "DONE" or not row.get("digest"):
                continue
            edge_type = (
                "behaviorally_same_as"
                if row["digest"] == chassis_digest
                else "behaviorally_distinct_from"
            )
            payload = {
                "type": edge_type,
                "from": row["node_id"],
                "to": "production-0909",
                "probe": {
                    "kind": "g0_pass_digest",
                    "engine_pin": ENGINE_PIN,
                    "seed": 0,
                    "opponent": "pass",
                    "harness": "tools.isolated_file_agent.fingerprint_vs_pass",
                },
            }
            if edge_type == "behaviorally_same_as":
                payload["digest"] = row["digest"]
                payload["evidence"] = "Seed 0 vs PASS action digest matches production 0909."
            else:
                payload["from_digest"] = row["digest"]
                payload["to_digest"] = chassis_digest
                payload["from_reward"] = row.get("reward")
                payload["to_reward"] = chassis_reward
                payload["evidence"] = "Seed 0 vs PASS digest differs from production 0909. vs-PASS cash is identity, not W/D/L."
            upsert_edge(dag, payload)
    dag["captured_at"] = utc_now()
    save_dag(dag)


def cmd_audit(_args):
    dag = load_dag()
    families = assert_external_evidence(load_json(FAMILIES_PATH), FAMILIES_PATH)
    nodes = {node["id"]: node for node in dag["nodes"]}
    family_ids = [item["family_id"] for item in families["families"]]
    payload_0911 = [
        edge for edge in dag["edges"]
        if edge["type"] == "shares_payload_with"
        and "0911-simple" in (edge["from"] + edge["to"])
        and FAMILY13 in (edge["from"] + edge["to"])
    ]
    report = {
        "ok": True,
        "family13": FAMILY13 in family_ids,
        "family14": FAMILY14 in family_ids,
        "simple_node": "yhay81/shop-router-0911-simple" in nodes,
        "0911_shares_payload_with_13": payload_0911,
        "edge_types": sorted({edge["type"] for edge in dag["edges"]}),
        "wrap_edges": [
            {"from": edge["from"], "overlay": edge.get("overlay")}
            for edge in dag["edges"] if edge["type"] == "wraps"
        ],
    }
    if payload_0911:
        report["ok"] = False
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


def cmd_add_0911(_args):
    dag = add_0911_family()
    print(json.dumps({
        "family_id": FAMILY14,
        "nodes": [node["id"] for node in dag["nodes"]],
    }, indent=2))
    return 0


def cmd_add_wrap(args):
    node = add_wrap(args.node_id, args.overlay, args.main)
    print(json.dumps(node, indent=2, ensure_ascii=False))
    return 0


def cmd_ingest_sale_window(_args):
    dag = ingest_sale_window()
    nodes = {node["id"] for node in dag["nodes"]}
    print(json.dumps({
        "captured_at": dag["captured_at"],
        "ingested": [spec["slug"] for spec in SALE_WINDOW_INGEST],
        "present": [spec["slug"] for spec in SALE_WINDOW_INGEST if spec["slug"] in nodes],
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_identity(args):
    prepare_extracts()
    add_0911_family()
    rows = []
    for candidate in WRAP_CANDIDATES:
        print("fingerprint", candidate["arena_id"], flush=True)
        row = fingerprint_one(candidate)
        rows.append(row)
        print(json.dumps({
            "arena_id": row["arena_id"],
            "status": row.get("status"),
            "digest": (row.get("digest") or "")[:16],
            "reward": row.get("reward"),
            "overlap": len(row.get("tape_overlap_family13") or []),
        }), flush=True)
    unique, aliases, wrap_pool = dedupe_identity(rows)
    apply_identity_to_dag(rows)
    document = {
        "kind": "oss_wrap_identity",
        "captured_at": utc_now(),
        "source": "tools/oss_lineage.py identity; IsolatedFileAgent fingerprint_vs_pass seed 0 vs PASS",
        "engine_pin": ENGINE_PIN,
        "rows": rows,
        "unique_digests": unique,
        "aliases": aliases,
        "wrap_pool": [
            {
                "arena_id": row["arena_id"],
                "node_id": row["node_id"],
                "path": row["path"],
                "overlay": row["overlay"],
                "digest": row["digest"],
                "reward": row.get("reward"),
            }
            for row in wrap_pool
        ],
        "excluded_from_wrap_round_robin": [
            "shop_router_0911_simple",
            "tschinkel",
        ],
        "note": "Same digest keeps one representative. 0911 Simple and Tschinkel are not wrap-round-robin members.",
    }
    out = Path(args.out) if args.out else IDENTITY_PATH
    write_json(out, document)
    print(json.dumps({
        "out": str(out),
        "rows": len(rows),
        "wrap_pool": [row["arena_id"] for row in wrap_pool],
        "aliases": aliases,
    }, indent=2, ensure_ascii=False))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="OSS lineage DAG (no games)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("audit").set_defaults(func=cmd_audit)
    sub.add_parser("add-0911").set_defaults(func=cmd_add_0911)
    wrap = sub.add_parser("add-wrap")
    wrap.add_argument("--node-id", required=True)
    wrap.add_argument("--overlay", required=True, choices=sorted(ALLOWED_OVERLAYS))
    wrap.add_argument("--main", required=True)
    wrap.set_defaults(func=cmd_add_wrap)
    sub.add_parser("ingest-sale-window").set_defaults(func=cmd_ingest_sale_window)
    ident = sub.add_parser("identity")
    ident.add_argument("--out", default=str(IDENTITY_PATH))
    ident.set_defaults(func=cmd_identity)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
