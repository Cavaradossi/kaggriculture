from pathlib import Path

import json

from tools.audit_open_source import assert_external_evidence
from tools.opponent_shelf import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DAG = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
EXTRACT = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "oss-shop-router-0911-simple" / "main.py"
)
ALLOWED_EDGES = {
    "derived_from",
    "shares_payload_with",
    "wraps",
    "behaviorally_same_as",
    "behaviorally_distinct_from",
}


def _load():
    return assert_external_evidence(json.loads(DAG.read_text(encoding="utf-8")), DAG)


def test_dag_provenance_and_min_0911_nodes():
    doc = _load()
    assert doc["kind"] == "oss_lineage_dag"
    assert set(doc["edge_types"]) == ALLOWED_EDGES
    nodes = {node["id"]: node for node in doc["nodes"]}
    assert "yhay81/shop-router-0911-simple" in nodes
    assert "yhay81/shop-router-0909" in nodes
    assert "production-0909" in nodes
    simple = nodes["yhay81/shop-router-0911-simple"]
    assert simple["n_tapes"] == 14
    assert simple["tape_len"] == 719
    assert simple["named_shop_pairs"] == 64
    assert simple["license_status"] == "UNVERIFIED"
    assert simple["closed_loop_games"] is False
    assert "production-0909-equivalent" in simple["not"]
    assert "author-live-0911" in simple["not"]
    assert len(simple["tape_sha256"]) == 14


def test_dag_does_not_claim_0911_shares_0909_payload():
    doc = _load()
    payload_edges = [
        edge for edge in doc["edges"]
        if edge["type"] == "shares_payload_with"
        and "0911-simple" in (edge["from"] + edge["to"])
        and "plan648-13" in (edge["from"] + edge["to"])
    ]
    assert payload_edges == []
    simple = next(
        node for node in doc["nodes"] if node["id"] == "yhay81/shop-router-0911-simple"
    )
    distinct = next(
        edge for edge in doc["edges"]
        if edge["type"] == "behaviorally_distinct_from"
        and edge["from"] == "yhay81/shop-router-0911-simple"
        and edge["to"] == "production-0909"
    )
    assert distinct["from_digest"] != distinct["to_digest"]
    assert distinct["probe"]["kind"] == "g0_pass_digest"
    assert distinct["probe"]["engine_pin"] == "kaggle-environments==1.32.7"
    assert distinct["from_digest"] == simple["smoke720_vs_pass"]["g0_pass_digest"]
    assert distinct["to_digest"] == (
        next(node for node in doc["nodes"] if node["id"] == "production-0909")
        ["smoke720_vs_pass"]["g0_pass_digest"]
    )


def test_extracted_0911_hash_matches_dag_when_present():
    doc = _load()
    simple = next(
        node for node in doc["nodes"] if node["id"] == "yhay81/shop-router-0911-simple"
    )
    if not EXTRACT.is_file():
        return
    assert sha256_file(EXTRACT) == simple["main_sha256"]


def test_dag_registers_14_tape_family_without_13_tape_payload_edge():
    doc = _load()
    nodes = {node["id"]: node for node in doc["nodes"]}
    assert "family:tape-shoprouter-first2shops144-plan648-14" in nodes
    simple = nodes["yhay81/shop-router-0911-simple"]
    assert simple.get("family_id") == "tape-shoprouter-first2shops144-plan648-14"
    family14 = next(
        edge for edge in doc["edges"]
        if edge["type"] == "shares_payload_with"
        and edge["from"] == "yhay81/shop-router-0911-simple"
        and edge["to"] == "family:tape-shoprouter-first2shops144-plan648-14"
    )
    assert family14["type"] == "shares_payload_with"
    derived = next(
        edge for edge in doc["edges"]
        if edge["type"] == "derived_from"
        and edge["from"] == "yhay81/shop-router-0911-simple"
    )
    assert derived["to"] == "yhay81/shop-router-0909"
    wrap_from_0911 = [
        edge for edge in doc["edges"]
        if edge["type"] == "wraps" and "0911-simple" in (edge["from"] + edge["to"])
    ]
    assert wrap_from_0911 == []


def test_wrap_edges_only_use_allowed_overlays():
    doc = _load()
    allowed = {
        "repair", "economic", "terminal_search", "livestock", "packaging", "clone",
    }
    wraps = [edge for edge in doc["edges"] if edge["type"] == "wraps"]
    for edge in wraps:
        assert edge["to"] == "yhay81/shop-router-0909"
        assert edge.get("overlay") in allowed
        assert "0911-simple" not in edge["from"]
        overlap = edge.get("tape_sha256_overlap") or []
        assert overlap, "wraps requires tape hash intersection"


TWO_COINS = "dmitriigluzdov/kaggriculture-two-coins-one-sheep-lb-2650"
HERD_SAFE = "dmitriigluzdov/kaggriculture-herd-safe-sale-window-lb-2700"
HIGH_NOON = "leoprovorov/two-coins-at-high-noon-small-improvement"
HGH_V2 = "hgh1024/kaggriculture-herd-safe-v2-sale-horizon-2"
SUNIL = "sunil123kumar/kaggriculture-sale-window"
TWO_COINS_DIGEST = "1c5e277a2f169fdae02cb33d64b9b85dee8a72c2a7ad627635392bc04d8f3e7c"
HERD_SAFE_DIGEST = "294837d1b4b8cc68d1883c503360d53774c938616f58cffa2048ef384161ec76"


def test_sale_window_skins_ingested_without_games():
    doc = _load()
    nodes = {node["id"]: node for node in doc["nodes"]}
    for node_id in (HERD_SAFE, HIGH_NOON, HGH_V2, SUNIL):
        node = nodes[node_id]
        assert node["family_id"] == "tape-shoprouter-first2shops144-plan648-13"
        assert node["independently_loadable"] is True
        assert node["closed_loop_games"] is False
        assert node["smoke720_vs_pass"]["engine_pin"] == "kaggle-environments==1.32.7"
        assert node["smoke720_vs_pass"]["seed"] == 0
    assert nodes[HERD_SAFE]["sale_horizon"] == 3
    assert nodes[HIGH_NOON]["sale_horizon"] == 2
    assert nodes[HGH_V2]["sale_horizon"] == 2
    assert nodes[SUNIL]["sale_horizon"] == 3
    assert nodes[HERD_SAFE]["smoke720_vs_pass"]["g0_pass_digest"] == HERD_SAFE_DIGEST
    assert nodes[HIGH_NOON]["smoke720_vs_pass"]["g0_pass_digest"] == TWO_COINS_DIGEST
    assert nodes[HGH_V2]["smoke720_vs_pass"]["g0_pass_digest"] == TWO_COINS_DIGEST
    assert nodes[SUNIL]["smoke720_vs_pass"]["g0_pass_digest"] == HERD_SAFE_DIGEST
    assert nodes[TWO_COINS]["smoke720_vs_pass"]["g0_pass_digest"] == TWO_COINS_DIGEST
    same = {(edge["from"], edge["to"]) for edge in doc["edges"] if edge["type"] == "behaviorally_same_as"}
    distinct = {(edge["from"], edge["to"]) for edge in doc["edges"] if edge["type"] == "behaviorally_distinct_from"}
    derived = {(edge["from"], edge["to"]) for edge in doc["edges"] if edge["type"] == "derived_from"}
    wraps = {edge["from"] for edge in doc["edges"] if edge["type"] == "wraps"}
    assert (HIGH_NOON, TWO_COINS) in same
    assert (HGH_V2, TWO_COINS) in same
    assert (SUNIL, HERD_SAFE) in same
    assert (HERD_SAFE, TWO_COINS) in distinct
    assert (SUNIL, TWO_COINS) in distinct
    assert (HERD_SAFE, TWO_COINS) in derived
    assert (HIGH_NOON, TWO_COINS) in derived
    assert (HGH_V2, TWO_COINS) in derived
    assert (SUNIL, HERD_SAFE) in derived
    for node_id in (HERD_SAFE, HIGH_NOON, HGH_V2, SUNIL):
        assert node_id in wraps
        assert (node_id, "production-0909") in distinct


