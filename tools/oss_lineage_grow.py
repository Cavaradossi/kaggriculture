"""Grow the OSS lineage DAG with the payload layer from today's reproduction pass.

The prior DAG (schema 1) linked notebooks by author claims. This adds one node per
reproduced agent payload plus four evidence kinds that only an executed corpus can
support: a self-declared derivation from the payload's own Apache/attribution header,
behavioural identity by issued action stream, equal effect by terminal cash pair,
and shared embedded data blobs (baked tapes, route tables, network weights).

Existing nodes and edges are carried over untouched; last_rebuild records the delta.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".research/oss_reproduce_20260921"
DAG = ROOT / "replay_catalog/references/oss-lineage-dag.json"
HEADER = re.compile(r"^#\s*(.{0,400})")
FROM_CLAIM = re.compile(r"(?:modified from|adapted from|derived from|based on|extends|repackage of)"
                        r"\s[\"']?([A-Za-z0-9_.:/+ -]{3,70})")
NAMED = re.compile(r"(?:attribution|upstream|thanks)\s*[:]\s*([^\n]{3,300})", re.I)
VERSION = re.compile(r"\b(?:V|v)\d{2}\b|\bEXP[- ]?\d{2,4}\b")


def header_claims(path: Path):
    """Parse only the leading comment block: these packs declare their ancestry there."""
    claims, versions = [], []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[:60]:
        match = HEADER.match(line)
        if not match:
            if line.strip() and not line.startswith("#"):
                break
            continue
        text = match.group(1)
        claims += [c.strip(" .,;") for c in FROM_CLAIM.findall(text)]
        found = NAMED.search(text)
        if found:
            claims += [name.strip() for name in re.split(r"[,/]", found.group(1)) if len(name.strip()) > 2]
        versions += VERSION.findall(text)
    return sorted(set(claims))[:6], sorted(set(versions))[:8]


def main():
    scan = json.loads((BASE / "scan.json").read_text(encoding="utf-8"))
    finger = json.loads((BASE / "fingerprint.json").read_text(encoding="utf-8"))
    dedupe = json.loads((ROOT / "replay_catalog/references/oss-behaviour-dedupe-2026-09-21.json")
                        .read_text(encoding="utf-8"))
    dag = json.loads(DAG.read_text(encoding="utf-8"))
    before_nodes = {node["id"] for node in dag["nodes"]}
    before_edges = {(e["type"], e["from"], e["to"]) for e in dag["edges"]}
    payload_titles = {p["payload_sha"]: p["notebooks"] for p in scan["payloads"]}
    rows = {(r["payload"], r["seed"]): r for r in finger["rows"] if "stream_sha" in r}

    for sha, titles in sorted(payload_titles.items()):
        claims, versions = header_claims(BASE / "payloads" / f"{sha}.py")
        dag["nodes"].append({
            "id": f"payload:{sha}", "kind": "payload", "role": "reproduced_agent",
            "notebooks": titles, "declared_derivation": claims, "declared_versions": versions,
            "embedded_blobs": finger["embedded_blobs"].get(sha, []),
            "reproduced": sha in rows and not any(r.get("error") for r in finger["rows"]
                                                  if r["payload"] == sha)})
    for sha, titles in sorted(payload_titles.items()):
        for title in titles:
            node = f"notebook:{title}"
            if title != "kaggriculture" and not any(n["id"] == node for n in dag["nodes"]):
                dag["nodes"].append({"id": node, "kind": "notebook", "role": "downloaded_kernel"})
            dag["edges"].append({"type": "extracted_to", "from": node, "to": f"payload:{sha}",
                                 "evidence": "tools/oss_reproduce.py extracted a runnable agent "
                                             "payload from this downloaded kernel"})
    for group in dedupe["identical_play_groups"]:
        first = group[0]
        for member in group[1:]:
            dag["edges"].append({"type": "behaviorally_same_as", "from": f"payload:{member}",
                                 "to": f"payload:{first}",
                                 "evidence": "byte-identical issued action stream against pipe16 on "
                                             "seeds 1650300-1650301 (tools/oss_reproduce_fingerprint.py)"})
    for group in dedupe["identical_effect_groups"]:
        first = group[0]
        for member in group[1:]:
            if not any(e["type"] == "behaviorally_same_as" and e["from"] == f"payload:{member}"
                       for e in dag["edges"]):
                dag["edges"].append({"type": "outcome_same_as", "from": f"payload:{member}",
                                     "to": f"payload:{first}",
                                     "evidence": "same terminal cash pair on the same seed and seat, "
                                                 "different action stream"})
    shared = {}
    for sha, blobs in finger["embedded_blobs"].items():
        for blob in blobs:
            shared.setdefault(blob, []).append(sha)
    for blob, owners in sorted(shared.items()):
        if len(owners) > 1:
            for member in owners[1:]:
                dag["edges"].append({"type": "shares_payload_with", "from": f"payload:{member}",
                                     "to": f"payload:{owners[0]}",
                                     "evidence": f"embedded data blob {blob} is byte-identical"})
    for sha, titles in payload_titles.items():
        claims, _ = header_claims(BASE / "payloads" / f"{sha}.py")
        for claim in claims:
            node = f"claim:{claim.lower()[:48].strip()}"
            if not any(n["id"] == node for n in dag["nodes"]):
                dag["nodes"].append({"id": node, "kind": "attribution_claim", "role": "declared_upstream",
                                     "raw": claim})
            dag["edges"].append({"type": "derived_from", "from": f"payload:{sha}",
                                 "to": node, "evidence": "stated in the payload's own header comments"})
    seen, unique = set(), []
    for edge in dag["edges"]:
        key = (edge["type"], edge["from"], edge["to"])
        if key not in seen:
            seen.add(key)
            unique.append(edge)
    dag["edges"] = unique
    dag["schema_version"] = 2
    # edge_types is the declared vocabulary the contract test pins, not the set of types
    # that happen to appear in edges: the prior graph declared "wraps" and never used it.
    vocabulary = {"derived_from", "shares_payload_with", "wraps", "behaviorally_same_as",
                  "behaviorally_distinct_from"}
    dag["edge_types"] = sorted(vocabulary | {edge["type"] for edge in dag["edges"]}
                               | set(dag.get("edge_types") or []))
    dag["captured_at"] = datetime.now(timezone.utc).isoformat()
    dag["source"] = (dag["source"][:400] + " | python tools/oss_lineage_grow.py reusing "
                     ".research/oss_reproduce_20260921/{scan,fingerprint}.json and the behaviour dedupe file")
    dag["note"] = ("Provenance graph, not a ranking and not a promotion gate. Payload nodes are third-party "
                   "reproductions: they are reference material and examiners, never self-research results or "
                   "upload candidates. behaviorally_same_as and outcome_same_as edges come from executed play "
                   "in the pinned engine, so they survive repackaging that changes file hashes.")
    dag["last_rebuild"] = {"at": dag["captured_at"], "from": "oss-lineage-dag.json schema 1 (2026-09-21T05:53Z)",
                           "added_nodes": len({n["id"] for n in dag["nodes"]}) - len(before_nodes),
                           "added_edges": len(dag["edges"]) - len(before_edges),
                           "still": len(before_nodes)}
    DAG.write_text(json.dumps(dag, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"nodes": len(dag["nodes"]), "edges": len(dag["edges"]),
                      "edge_types": dag["edge_types"],
                      "payload_nodes": sum(1 for n in dag["nodes"] if n["kind"] == "payload")}, indent=1))


if __name__ == "__main__":
    main()
