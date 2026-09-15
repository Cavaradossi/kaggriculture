import json
from pathlib import Path

from tools.oss_mechanism_inventory import (
    mechanism_diff,
    stitch_queue,
    validate_inventory,
)


ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "replay_catalog" / "references" / "oss-mechanism-inventory.json"


def load_inventory():
    return json.loads(INVENTORY.read_text(encoding="utf-8"))


def test_inventory_carries_provenance_and_validates():
    document = load_inventory()
    validate_inventory(document)
    assert document["kind"] == "oss_mechanism_inventory"
    assert document["captured_at"]
    assert document["source"]


def test_inventory_keeps_clone_edges_distinct_from_version_edges():
    document = load_inventory()
    edges = {node["node_id"]: node.get("edge_type") for node in document["nodes"]}
    assert edges["guru_v53_clone_of_ahmed_v39"] == "CLONE_OF"
    assert edges["ahmed_v41"] == "DERIVED_FROM"


def test_inferred_sound_claims_need_falsifiable_tests():
    document = load_inventory()
    row = dict(document["mechanisms"][0])
    row["mechanism_id"] = "bad_inferred_story"
    row["claim_source"] = "inferred"
    row["intuition_verdict"] = "SOUND"
    row["falsifiable_test"] = ""
    document["mechanisms"].append(row)
    try:
        validate_inventory(document)
    except ValueError as exc:
        assert "without a falsifiable_test" in str(exc)
    else:
        raise AssertionError("untestable inferred story should be rejected")


def test_mechanism_diff_reports_added_and_modified_rows():
    document = load_inventory()
    diff = mechanism_diff(document, "ahmed_v39", "ahmed_v41")
    added_ids = {row["mechanism_id"] for row in diff["added"]}
    assert "_R124_FUNDED_ATOMIC_OPENING" in added_ids
    assert "_R127_PRIORITY_GRAIN" in added_ids


def test_stitch_queue_only_contains_proven_state_functions():
    document = load_inventory()
    queue = stitch_queue(document)
    assert all(row["composable"] == "state_function" for row in queue)
    assert all(row["ablatable"] is True for row in queue)
    assert all(row["falsifiable_test"] for row in queue)
