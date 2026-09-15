"""Validate and query the public-code mechanism inventory."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "replay_catalog" / "references" / "oss-mechanism-inventory.json"
REQUIRED_TOP_LEVEL = ("captured_at", "source", "kind", "nodes", "mechanisms")
EDGE_TYPES = {"DERIVED_FROM", "FORK_OF", "CLONE_OF", "BORROWS_MECHANISM", None}
COMPOSABLE_VALUES = {"state_function", "action_sequence", "unknown"}
CLAIM_STATUS_ORDER = [
    "UNVERIFIED_CLAIM",
    "STATIC_CONFIRMED",
    "PROBE_CONFIRMED",
    "ABLATION_CONFIRMED",
    "CLOSED_LOOP_CONFIRMED",
]


def load_inventory(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_inventory(document: dict) -> None:
    missing = [field for field in REQUIRED_TOP_LEVEL if not document.get(field)]
    if missing:
        raise ValueError("inventory missing required fields: " + ", ".join(missing))
    if document["kind"] != "oss_mechanism_inventory":
        raise ValueError("kind must be oss_mechanism_inventory")

    node_ids = set()
    for node in document["nodes"]:
        node_id = node.get("node_id")
        if not node_id:
            raise ValueError("node_id is required")
        if node_id in node_ids:
            raise ValueError(f"duplicate node_id: {node_id}")
        node_ids.add(node_id)
        edge_type = node.get("edge_type")
        if edge_type not in EDGE_TYPES:
            raise ValueError(f"{node_id} has invalid edge_type: {edge_type}")
        parent = node.get("parent")
        if parent and parent not in node_ids and not any(
            item.get("node_id") == parent for item in document["nodes"]
        ):
            raise ValueError(f"{node_id} parent is unknown: {parent}")

    mechanism_keys = set()
    for row in document["mechanisms"]:
        key = (row.get("node_id"), row.get("mechanism_id"))
        if not key[0] or not key[1]:
            raise ValueError("mechanism rows require node_id and mechanism_id")
        if key in mechanism_keys:
            raise ValueError(f"duplicate mechanism row: {key[0]} {key[1]}")
        mechanism_keys.add(key)
        if row["node_id"] not in node_ids:
            raise ValueError(f"{row['mechanism_id']} references unknown node {row['node_id']}")
        if row.get("composable") not in COMPOSABLE_VALUES:
            raise ValueError(f"{row['mechanism_id']} has invalid composable value")
        if row.get("claim_status") not in CLAIM_STATUS_ORDER:
            raise ValueError(f"{row['mechanism_id']} has invalid claim_status")
        if row.get("intuition_verdict") in {"SOUND", "QUESTIONABLE"} and not row.get(
            "falsifiable_test"
        ):
            raise ValueError(
                f"{row['mechanism_id']} cannot be {row['intuition_verdict']} "
                "without a falsifiable_test"
            )
        if row.get("claim_source") == "inferred" and not row.get("falsifiable_test"):
            verdict = row.get("intuition_verdict")
            if verdict not in (None, "", "SPECULATIVE"):
                raise ValueError(
                    f"{row['mechanism_id']} inferred claims without tests must be speculative"
                )


def mechanism_diff(document: dict, from_node: str, to_node: str) -> dict:
    validate_inventory(document)
    rows = [
        row
        for row in document["mechanisms"]
        if row.get("node_id") == to_node
        and row.get("inherited_from") == from_node
        and row.get("change_vs_parent") in {"added", "removed", "modified"}
    ]
    return {
        "from_node": from_node,
        "to_node": to_node,
        "added": [row for row in rows if row.get("change_vs_parent") == "added"],
        "removed": [row for row in rows if row.get("change_vs_parent") == "removed"],
        "modified": [row for row in rows if row.get("change_vs_parent") == "modified"],
    }


def stitch_queue(document: dict) -> list[dict]:
    validate_inventory(document)
    queue = []
    minimum_status = CLAIM_STATUS_ORDER.index("PROBE_CONFIRMED")
    for row in document["mechanisms"]:
        status_index = CLAIM_STATUS_ORDER.index(row["claim_status"])
        if (
            row.get("composable") == "state_function"
            and row.get("ablatable") is True
            and status_index >= minimum_status
            and row.get("falsifiable_test")
            and "hard_block" not in row.get("risk", [])
        ):
            queue.append(row)
    return queue


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--diff", nargs=2, metavar=("FROM_NODE", "TO_NODE"))
    parser.add_argument("--stitch-queue", action="store_true")
    args = parser.parse_args()

    path = args.inventory if args.inventory.is_absolute() else ROOT / args.inventory
    document = load_inventory(path)
    if args.validate:
        validate_inventory(document)
        print("ok", path.relative_to(ROOT).as_posix())
    if args.diff:
        print(json.dumps(mechanism_diff(document, args.diff[0], args.diff[1]), indent=2, ensure_ascii=False))
    if args.stitch_queue:
        print(json.dumps(stitch_queue(document), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
