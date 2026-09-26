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


def _node(node_id, main=None, digest=None):
    return {"id": node_id, "main_sha256": main,
            "identity_probe": None if digest is None else {"digest": digest}}


def _graph(*nodes):
    return {"nodes": list(nodes), "edges": []}


def test_capture_classification_names_the_object_it_duplicates():
    """A capture must say whether the graph already held it, or the dedup stage has no output."""
    from tools.build_oss_lineage_dag import classify_captures

    existing = _node("yhay81/shop-router-0909", main="aaa", digest="d-aaa")
    same_bytes = _node("source:2001", main="aaa", digest="d-other")
    same_digest = _node("source:2002", main="bbb", digest="d-aaa")
    brand_new = _node("source:2003", main="ccc", digest="d-ccc")
    doc = classify_captures(_graph(existing, same_bytes, same_digest, brand_new),
                            {"source:2001", "source:2002", "source:2003"})
    by_id = {node["id"]: node for node in doc["nodes"]}

    assert by_id["source:2001"]["lineage_status"] == "IDENTICAL_DECODED_MAIN"
    assert by_id["source:2002"]["lineage_status"] == "SAME_G0_PASS_DIGEST"
    assert by_id["source:2003"]["lineage_status"] == "DISTINCT_FROM_ALL_CAPTURED_NODES"
    assert by_id["source:2001"]["matched_against"] == ["yhay81/shop-router-0909"]
    assert by_id["source:2003"]["matched_against"] == []
    assert doc["classification"]["matched"] == ["source:2001", "source:2002"]
    assert doc["classification"]["unmatched"] == ["source:2003"]
    # An unmatched verdict only means "not found among the nodes that carry an identity at all",
    # so the count of such nodes has to be reported next to the verdict.
    assert doc["classification"]["reference_nodes_available"] == {
        "with_main_sha256": 4, "with_identity_digest": 4, "total_nodes_in_graph": 4}
    # The pre-existing node is the reference, so classifying must not relabel it.
    assert "lineage_status" not in by_id["yhay81/shop-router-0909"]
    assert [(e["from"], e["to"]) for e in doc["edges"]] == [
        ("source:2001", "yhay81/shop-router-0909"),
        ("source:2002", "yhay81/shop-router-0909"),
    ]


def test_capture_classification_is_idempotent_and_never_links_a_capture_to_itself():
    from tools.build_oss_lineage_dag import classify_captures

    twin_one = _node("source:3001", main="aaa", digest="d-aaa")
    twin_two = _node("source:3002", main="aaa", digest="d-aaa")
    doc = classify_captures(_graph(twin_one, twin_two), {"source:3001", "source:3002"})
    again = classify_captures(doc, {"source:3001", "source:3002"})

    # Two captures that arrived together match each other, and never themselves.
    assert [e["to"] for e in again["edges"]] == ["source:3002", "source:3001"]
    assert all(e["from"] != e["to"] for e in again["edges"])
    # Re-running on the same graph must not accumulate duplicate edges.
    assert len(again["edges"]) == len(doc["edges"]) == 2
    assert again["classification"] == doc["classification"]


def test_capture_classification_ignores_a_capture_without_a_probe():
    """A pull that produced no agent has neither hash; that is 'no evidence', not a duplicate."""
    from tools.build_oss_lineage_dag import classify_captures

    empty = _node("source:4001")
    doc = classify_captures(_graph(_node("ref", main=None, digest=None), empty),
                            {"source:4001"})
    assert doc["nodes"][1]["lineage_status"] == "DISTINCT_FROM_ALL_CAPTURED_NODES"
    assert doc["edges"] == []
    # Zero coverage: with nothing hashed in the graph, "distinct from all" proves nothing.
    assert doc["classification"]["reference_nodes_available"] == {
        "with_main_sha256": 0, "with_identity_digest": 0, "total_nodes_in_graph": 2}
