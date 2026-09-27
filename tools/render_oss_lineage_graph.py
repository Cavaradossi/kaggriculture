"""Render the complete OSS lineage DAG as an author-labelled Mermaid graph."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DAG = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
DEFAULT_OUT = ROOT / "docs" / "OSS_LINEAGE_DAG.md"


def safe_label(value: object) -> str:
    text = str(value or "").replace('"', "'").replace("\n", " ")
    return re.sub(r"\s+", " ", text).strip()


def render(dag: dict) -> str:
    nodes = dag.get("nodes", [])
    ids = {node["id"]: f"n{index}" for index, node in enumerate(nodes)}
    groups: dict[str, list[dict]] = {}
    for node in nodes:
        groups.setdefault(node.get("author") or "UNKNOWN", []).append(node)
    lines = [
        "# OSS Lineage DAG",
        "",
        "> Complete provenance view generated from "
        "`replay_catalog/references/oss-lineage-dag.json`. "
        "This is not a ranking or promotion gate.",
        "",
        f"Nodes: **{len(nodes)}**  |  Edges: **{len(dag.get('edges', []))}**  |  "
        f"Authors/groups: **{len(groups)}**",
        "",
        "Every label starts with `[author]`. `UNKNOWN` means the source record "
        "does not establish an author.",
        "",
        "```mermaid",
        "flowchart LR",
    ]
    for index, author in enumerate(sorted(groups, key=str.casefold)):
        group_id = f"author_{index}"
        lines.append(f'  subgraph {group_id}["Author: {safe_label(author)}"]')
        for node in groups[author]:
            key = ids[node["id"]]
            label = f"[{author}] {node['id']}\\n{node.get('kind', 'node')}"
            lines.append(f'    {key}["{safe_label(label)}"]')
        lines.append("  end")
    for edge in dag.get("edges", []):
        left, right = ids.get(edge.get("from")), ids.get(edge.get("to"))
        if left and right:
            lines.append(
                f"  {left} -->|{safe_label(edge.get('type', 'related'))}| {right}"
            )
    lines.extend(["```", "", "## Author Coverage", "",
                  "| Author | Nodes | Status |", "|---|---:|---|"])
    for author in sorted(groups, key=str.casefold):
        statuses = sorted({n.get("author_status", "UNKNOWN") for n in groups[author]})
        lines.append(f"| `{safe_label(author)}` | {len(groups[author])} | "
                     f"{', '.join(statuses)} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dag", type=Path, default=DEFAULT_DAG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    dag_path = args.dag if args.dag.is_absolute() else ROOT / args.dag
    out_path = args.out if args.out.is_absolute() else ROOT / args.out
    dag = json.loads(dag_path.read_text(encoding="utf-8"))
    out_path.write_text(render(dag), encoding="utf-8")
    print(f"wrote {out_path} ({len(dag.get('nodes', []))} nodes, "
          f"{len(dag.get('edges', []))} edges)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
