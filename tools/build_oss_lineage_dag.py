"""Rebuild the open-source code lineage DAG from recorded static captures."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAG_PATH = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
INSIGHT = ROOT / "replay_catalog" / "references" / "insight-oss-2026-09-21.json"
REFRESH = ROOT / "replay_catalog" / "references" / "oss-refresh-2026-09-22.json"
UPLOADS = {
    "56401279": "dist/oss-v53-opening-signature-20260921.tar.gz",
    "56383801": "dist/oss-v50-early-yarn-20260920.tar.gz",
}
UPLOAD_SOURCE = {
    "56401279": "ahmedberatozer/kaggriculture-v53-opening-signature",
    "56383801": "ahmedberatozer/kaggriculture-v50-early-yarn-commit",
}
RELATION_EDGE = {
    "IDENTICAL_DECODED_MAIN": "behaviorally_same_as",
    "AUTHOR_DECLARED_DERIVED_FROM": "derived_from",
}
PAYLOAD_CLAIM = [
    "shared action payload is not shared complete behavior",
    "static capture only: notebook cells and agent code were never executed",
    "no closed-loop win rate, promotion or upload authorization",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def upload_node(submission_id: str, archive: Path) -> dict:
    members = tarfile.open(archive, "r:gz").getnames()
    handle = tarfile.open(archive, "r:gz").extractfile(members[0]).read()
    return {
        "id": f"upload:{submission_id}",
        "kind": "kaggle_upload_package",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "submission_id": submission_id,
        "declared_source": UPLOAD_SOURCE[submission_id],
        "archive_path": archive.relative_to(ROOT).as_posix(),
        "archive_sha256": sha256_file(archive),
        "members": members,
        "main_sha256": hashlib.sha256(handle).hexdigest(),
        "main_bytes": len(handle),
        "not": ["a git-clone rebuild of this package", "a self-developed artifact"],
    }


def kernel_nodes(insight: dict) -> tuple[list, list]:
    nodes, payload_holders = [], []
    for book in insight["notebooks"]:
        node_id = f"{book['owner']}/{book['slug']}"
        decoded = book.get("decoded_main") or {}
        payload = book.get("action_payload_sha256")
        node = {
            "id": node_id,
            "kind": "kaggle_notebook_static_capture",
            "captured_at": book["captured_at"],
            "kernel_ref": book.get("kernel_ref"),
            "kernel_id": book.get("kernel_id"),
            "kernel_version_id": book.get("kernel_version_id"),
            "kernel_version_id_status": book.get("version_id_status"),
            "notebook_sha256": book.get("notebook_sha256"),
            "source_sha256": book.get("source_sha256"),
            "main_sha256": decoded.get("sha256"),
            "payload_encoding": decoded.get("method"),
            "action_payload_sha256": payload,
            "payload_definition": "canonical decoded _R108_DATA JSON: "
                                  "actions/routes/shops, not complete behavior",
            "behavior_family": book.get("behavior_family"),
            "behavior_status": book.get("behavior_status"),
            "wrapper": book.get("wrapper"),
            "dataset_sources_declared": book.get("dataset_sources_declared"),
            "closed_loop_games": False,
            "not": list(PAYLOAD_CLAIM),
        }
        if book.get("kernel_sources_declared"):
            node["kernel_sources_declared"] = book["kernel_sources_declared"]
        nodes.append(node)
        if payload:
            payload_holders.append(node_id)
    return nodes, payload_holders


def build(insight_doc: dict, existing: dict) -> dict:
    nodes, holders = kernel_nodes(insight_doc)
    payload_sha = insight_doc["lineage_edges"][0]["sha256"]
    hub_id = f"payload:r108-data@{payload_sha[:16]}"
    edges = list(existing["edges"])
    known = {node["id"] for node in existing["nodes"]} | {node["id"] for node in nodes}
    for edge in insight_doc["lineage_edges"]:
        relation, edge_type = edge["relation"], RELATION_EDGE.get(edge["relation"])
        if edge_type is None:
            continue
        left, right = (edge.get("left"), edge.get("right")) if "left" in edge \
            else (edge.get("child"), edge.get("parent"))
        if left in known and right in known and not any(
            e["type"] == edge_type and e["from"] == left and e["to"] == right
            for e in edges
        ):
            edges.append({
                "type": edge_type, "from": left, "to": right,
                "evidence": {
                    "relation": relation, "sha256": edge.get("sha256"),
                    "declared_by": edge.get("evidence", "static source comparison"),
                    "closed_loop": False,
                },
            })
    for holder in holders:
        if not any(e["type"] == "shares_payload_with" and e["from"] == holder for e in edges):
            edges.append({
                "type": "shares_payload_with", "from": holder, "to": hub_id,
                "evidence": {"relation": "SHARED_ACTION_PAYLOAD", "sha256": payload_sha,
                             "scope": "decoded _R108_DATA actions/routes/shops",
                             "closed_loop": False},
            })
    nodes.append({
        "id": hub_id, "kind": "action_payload_group",
        "captured_at": insight_doc["captured_at"],
        "action_payload_sha256": payload_sha,
        "members": sorted(holders),
        "not": ["a family of identical complete behavior",
                "an author, notebook title or ranking"],
    })
    for submission_id, archive in UPLOADS.items():
        path = ROOT / archive
        if path.is_file():
            node = upload_node(submission_id, path)
            nodes.append(node)
            source_node = node["declared_source"]
            if source_node in {item["id"] for item in nodes} and not any(
                e["type"] == "behaviorally_same_as" and e["from"] == node["id"]
                for e in edges
            ):
                edges.append({
                    "type": "behaviorally_same_as", "from": node["id"], "to": source_node,
                    "evidence": {"relation": "IDENTICAL_UPLOADED_MAIN",
                                 "sha256": node["main_sha256"], "closed_loop": False},
                })
    merged = {node["id"]: node for node in existing["nodes"]}
    merged.update({node["id"]: node for node in nodes})
    return {
        **existing,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "nodes": [{k: v for k, v in node.items() if k != "license_status"}
                  for node in merged.values()],
        "edges": edges,
    }


def refresh_nodes(refresh_doc: dict, manifest_path: str) -> tuple[list[dict], list[dict]]:
    """Materialize source/upload lineage recorded by an OSS refresh manifest."""
    nodes: list[dict] = []
    edges: list[dict] = []
    captured_at = refresh_doc["captured_at"]
    for candidate in refresh_doc.get("candidates", []):
        source = candidate["source"]
        source_id = f"source:{source}"
        nodes.append({
            "id": source_id,
            "kind": "oss_refresh_source",
            "captured_at": captured_at,
            "source": source,
            "main_sha256": candidate.get("main_sha256"),
            "behavior_family": candidate.get("behavior_family"),
            "closed_loop_games": True,
            "license_status": candidate.get("license_status"),
            "refresh_manifest": manifest_path,
            "not": [
                "not a self-developed artifact",
                "refresh evidence is time-scoped",
            ],
        })
        upload = candidate.get("upload") or {}
        submission_id = upload.get("submission_id")
        if not submission_id:
            continue
        upload_id = f"upload:{submission_id}"
        nodes.append({
            "id": upload_id,
            "kind": "kaggle_upload_package",
            "captured_at": captured_at,
            "submission_id": str(submission_id),
            "artifact_id": upload.get("artifact_id"),
            "declared_source": source,
            "tag": upload.get("tag"),
            "refresh_manifest": manifest_path,
            "closed_loop_games": False,
            "not": [
                "not a self-developed artifact",
                "public convergence is not established by this manifest",
            ],
        })
        edges.append({
            "type": "derived_from",
            "from": upload_id,
            "to": source_id,
            "evidence": {
                "relation": "OSS_REFRESH_UPLOAD",
                "manifest": manifest_path,
                "closed_loop": False,
            },
        })
    return nodes, edges


def merge_refresh(existing: dict, refresh_doc: dict, manifest_path: str) -> dict:
    nodes, edges = refresh_nodes(refresh_doc, manifest_path)
    merged = {node["id"]: node for node in existing["nodes"]}
    merged.update({node["id"]: node for node in nodes})
    edge_rows = list(existing["edges"])
    for edge in edges:
        if not any(
            row["type"] == edge["type"]
            and row["from"] == edge["from"]
            and row["to"] == edge["to"]
            for row in edge_rows
        ):
            edge_rows.append(edge)
    out = {
        **existing,
        "nodes": [{k: v for k, v in node.items() if k != "license_status"}
                  for node in merged.values()],
        "edges": edge_rows,
        "refresh_manifests": sorted(set(
            existing.get("refresh_manifests", [])
            + [manifest_path]
        )),
    }
    return out


def capture_nodes(capture_doc: dict, manifest_path: str) -> list[dict]:
    """Materialize static capture rows as provenance-only source nodes."""
    nodes = []
    captured_at = capture_doc["captured_at"]
    for capture in capture_doc.get("captures", []):
        probe = capture.get("identity_probe") or {}
        nodes.append({
            "id": f"source:{capture['kernel_id']}",
            "kind": "oss_notebook_static_capture",
            "captured_at": capture.get("captured_at", captured_at),
            "source": capture.get("source"),
            "source_url": capture.get("source_url"),
            "status": capture.get("status"),
            "main_sha256": capture.get("decoded_main_sha256"),
            "notebook_sha256": capture.get("notebook_sha256"),
            "extract_path": capture.get("extract_path"),
            "identity_probe": {
                "status": probe.get("status"),
                "seed": probe.get("seed"),
                "digest": probe.get("digest"),
                "steps": probe.get("steps"),
                "reward": probe.get("reward"),
            } if probe else None,
            "refresh_manifest": manifest_path,
            "closed_loop_games": False,
            "not": [
                "not a self-developed artifact",
                "static capture is not a strength or promotion result",
            ],
        })
    return nodes


SAME_MAIN_BYTES = "IDENTICAL_DECODED_MAIN"
SAME_PROBE_DIGEST = "SAME_G0_PASS_DIGEST"
NOT_MATCHED = "DISTINCT_FROM_ALL_CAPTURED_NODES"


def classify_captures(document: dict, capture_ids: set) -> dict:
    """Give every newly added capture node its relationship, which is what the contract asks for.

    Two readings count as a match, and both are byte-level rather than narrative: the decoded
    `main.py` hash, and the seed-0-versus-PASS behaviour digest. Anything else is recorded as
    NOT_MATCHED, which means only "no node in this graph shares its bytes or its digest" -- not
    that the payload is unique forever, and not that it is stronger.

    Without this step a capture enters the graph as an isolated node, so "did today's arrivals
    bring a new object or a copy of something we already hold?" cannot be answered from the DAG at
    all, which is the question the dedup stage exists to answer. Every other node counts as a
    reference, including a node that arrived in the same batch; a node never matches itself.
    """
    nodes = document["nodes"]
    by_main = collections.defaultdict(list)
    by_digest = collections.defaultdict(list)
    for node in nodes:
        if node.get("main_sha256"):
            by_main[node["main_sha256"]].append(node["id"])
        digest = (node.get("identity_probe") or {}).get("digest")
        if digest:
            by_digest[digest].append(node["id"])

    edges, changed = [], 0
    already_linked = {(e["type"], e["from"], e["to"]) for e in document["edges"]}
    for node in nodes:
        if node["id"] not in capture_ids:
            continue
        main = node.get("main_sha256")
        digest = (node.get("identity_probe") or {}).get("digest")
        matches = [(SAME_MAIN_BYTES, other) for other in by_main.get(main or "", [])
                   if other != node["id"]]
        matches += [(SAME_PROBE_DIGEST, other) for other in by_digest.get(digest or "", [])
                    if other != node["id"]]
        for relation, other in matches:
            if ("behaviorally_same_as", node["id"], other) in already_linked:
                continue
            already_linked.add(("behaviorally_same_as", node["id"], other))
            edges.append({
                "type": "behaviorally_same_as", "from": node["id"], "to": other,
                "evidence": {"relation": relation,
                             "sha256": main if relation == SAME_MAIN_BYTES else digest,
                             "closed_loop": False},
            })
        node["lineage_status"] = matches[0][0] if matches else NOT_MATCHED
        node["matched_against"] = sorted({other for _, other in matches})
        changed += 1
    document["edges"] = list(document["edges"]) + edges
    document["classification"] = {
        "captures_considered": len(capture_ids),
        "captures_updated": changed,
        "reference_nodes_available": {
            "with_main_sha256": sum(1 for n in nodes if n.get("main_sha256")),
            "with_identity_digest": sum(1 for n in nodes
                                        if (n.get("identity_probe") or {}).get("digest")),
            "total_nodes_in_graph": len(nodes),
        },
        "matched": sorted({node["id"] for node in nodes
                           if node["id"] in capture_ids
                           and node.get("lineage_status") in (SAME_MAIN_BYTES, SAME_PROBE_DIGEST)}),
        "unmatched": sorted({node["id"] for node in nodes
                             if node["id"] in capture_ids
                             and node.get("lineage_status") == NOT_MATCHED}),
        "meaning": "byte or behaviour-digest identity against this graph; not a ranking, and not a "
                   "claim that an unmatched payload is unique forever",
    }
    return document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--insight", type=Path, default=INSIGHT)
    parser.add_argument("--refresh", type=Path, default=REFRESH)
    parser.add_argument("--capture", type=Path, default=None,
                        help="static capture index to materialize as source nodes")
    parser.add_argument("--dag", type=Path, default=DAG_PATH)
    parser.add_argument("--check", action="store_true", help="report without writing")
    args = parser.parse_args()
    insight_path = args.insight if args.insight.is_absolute() else ROOT / args.insight
    dag_path = args.dag if args.dag.is_absolute() else ROOT / args.dag
    refresh_path = args.refresh if args.refresh.is_absolute() else ROOT / args.refresh
    capture_path = (
        args.capture if args.capture and args.capture.is_absolute()
        else ROOT / args.capture if args.capture else None
    )
    insight_doc = json.loads(insight_path.read_text(encoding="utf-8"))
    rebuilt = build(insight_doc, json.loads(dag_path.read_text(encoding="utf-8")))
    if refresh_path.is_file():
        rebuilt = merge_refresh(
            rebuilt,
            json.loads(refresh_path.read_text(encoding="utf-8")),
            refresh_path.relative_to(ROOT).as_posix(),
        )
    capture_ids = set()
    if capture_path and capture_path.is_file():
        capture_manifest = capture_path.relative_to(ROOT).as_posix()
        capture_nodes_new = capture_nodes(
            json.loads(capture_path.read_text(encoding="utf-8")), capture_manifest)
        capture_ids = {node["id"] for node in capture_nodes_new}
        merged = {node["id"]: node for node in rebuilt["nodes"]}
        merged.update({node["id"]: node for node in capture_nodes_new})
        rebuilt["nodes"] = list(merged.values())
        rebuilt["refresh_manifests"] = sorted(set(
            rebuilt.get("refresh_manifests", []) + [capture_manifest]
        ))
        rebuilt = classify_captures(rebuilt, capture_ids)
    rebuilt["source"] = " | ".join([
        dag_path.name + " prior content",
        f"python tools/build_oss_lineage_dag.py --insight {insight_path.relative_to(ROOT).as_posix()}",
    ])
    rebuilt["last_rebuild"] = {
        "at": datetime.now(timezone.utc).isoformat(),
        "from": insight_path.relative_to(ROOT).as_posix(),
        "refresh": refresh_path.relative_to(ROOT).as_posix()
        if refresh_path.is_file() else None,
        "capture": capture_path.relative_to(ROOT).as_posix()
        if capture_path and capture_path.is_file() else None,
        "added": "static captures of 2026-09-21, refresh-manifest source/upload nodes, "
                 "the _R108_DATA shared-payload group and the in-slot upload packages",
        "still": "a provenance graph, not a ranking or a promotion gate",
    }
    before = len(json.loads(dag_path.read_text(encoding="utf-8"))["nodes"])
    print(f"nodes {before} -> {len(rebuilt['nodes'])}, edges -> {len(rebuilt['edges'])}")
    if "classification" in rebuilt:
        found = rebuilt["classification"]
        print("captures classified:", found["captures_updated"],
              "matched:", found["matched"] or "none",
              "unmatched:", len(found["unmatched"]))
    if not args.check:
        dag_path.write_text(
            json.dumps(rebuilt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
