from pathlib import Path

import json

from tools.audit_open_source import assert_external_evidence
from tools.opponent_shelf import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DAG = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
REFRESH = ROOT / "replay_catalog" / "references" / "oss-refresh-2026-09-22.json"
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
    # Added 2026-09-21 with the reproduced payload layer, and only after the
    # ad-hoc names (behaviour_identical, effect_identical, self_declared_derivation,
    # shares_component) had been folded back into the vocabulary above:
    # "extracted_to" links a downloaded kernel to the agent payload taken out of it,
    # "outcome_same_as" links payloads that realise the same terminal cash pair while
    # issuing different action streams - which is weaker than behaviorally_same_as and
    # must not be merged into it.
    "extracted_to",
    "outcome_same_as",
}


def _load():
    return assert_external_evidence(json.loads(DAG.read_text(encoding="utf-8")), DAG)


def _load_refresh():
    return json.loads(REFRESH.read_text(encoding="utf-8"))


def test_latest_oss_refresh_is_materialized_in_dag():
    refresh = _load_refresh()
    dag = _load()
    nodes = {node["id"]: node for node in dag["nodes"]}
    tracking = refresh["lineage_tracking"]
    assert tracking["status"] == "RECORDED_IN_DAG"
    for node_id in tracking["source_nodes"] + tracking["upload_nodes"]:
        assert node_id in nodes
    for upload_id, source_id in zip(
        tracking["upload_nodes"], tracking["source_nodes"]
    ):
        assert any(
            edge["type"] == "derived_from"
            and edge["from"] == upload_id
            and edge["to"] == source_id
            for edge in dag["edges"]
        )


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
