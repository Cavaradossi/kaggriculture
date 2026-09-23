"""Validate and plan the strategy module assembly pipeline.

This tool is intentionally conservative.  It builds auditable registry,
compatibility, and compose-plan artifacts, but it does not copy public source
into production or claim that a module has passed EVAL-01.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "replay_catalog" / "references" / "strategy-module-registry.json"

REQUIRED_TOP_LEVEL = (
    "schema_version",
    "kind",
    "captured_at",
    "source",
    "statuses",
    "layers",
    "parents",
    "modules",
)
REQUIRED_MODULE_FIELDS = (
    "module_id",
    "display_name",
    "source_type",
    "source_ref",
    "layer",
    "trigger",
    "action_surface",
    "fallback",
    "risk",
    "evidence",
    "low_power",
    "present_in_parent",
    "compatibility",
)
TERMINAL_STATUSES = {"REGRESSED", "BLOCKED_INTERFACE", "PRESENT_IN_PARENT"}
COMPOSE_QUEUE_STATUSES = {"STATIC_COMPATIBLE", "RUNTIME_SAFE", "NONREGRESSION", "INCONCLUSIVE_LOW_POWER", "NOT_TESTED"}
COMBO_POOL_STATUSES = {"RUNTIME_SAFE", "NONREGRESSION"}
MODULE_PRIORITY = {
    "terminal_dominance_certificate": 0,
    "overflow_shedroom": 1,
    "h5_sale_race": 2,
    "orderpri2": 10,
    "front_run_bundle": 11,
    "anti_wheat_shock": 12,
    "zero_idle_wheat_microcycle": 20,
    "carrot2_herd2_cowswap": 30,
    "third_land_option": 31,
    "macro_mix": 40,
    "market_priority": 41,
    "yarn_selector": 42,
    "jitter_residual": 43,
}
SOURCE_AUDIT_PATTERNS = {
    "terminal_dominance_certificate": [
        r"def\s+plan_terminal\s*\(",
        r"def\s+dominates\s*\(",
        r"No claim to simulate shared prices",
    ],
    "overflow_shedroom": [
        r"_PRE_ROOM_AGENT",
        r"_ROOM_STATS",
        r"needed\s*=\s*sum\(view\.shed\.values\(\)\)\s*\+\s*carried\s*-\s*99",
    ],
    "h5_sale_race": [
        r"EXP283 adaptive arm",
        r"_RACE_PARENT",
        r"race_lost_races",
    ],
    "orderpri2": [
        r"def\s+_adv_frontload\s*\(",
        r"sales first, then product purchases",
        r"_ADV_FRONT",
    ],
    "front_run_bundle": [
        r"def\s+_front_run\s*\(",
        r"FRONT_RUN_ITEMS",
        r"_RACE_HORIZON",
    ],
    "funded_opening": [
        r"_R42_OPENING",
        r"\['BUY_PRODUCT',\s*'WHEAT'",
        r"\['SELL',\s*'WHEAT'",
    ],
    "day11_sheep_v233x": [
        r"YARN_STORE",
        r"BUY_ANIMAL','SHEEP'",
        r"_R46_SHEEP_AGENT",
    ],
    "weedlag": [
        r"weed",
        r"DIG",
        r"blocked",
    ],
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_path(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def validate_registry(document: dict[str, Any]) -> None:
    missing = [field for field in REQUIRED_TOP_LEVEL if not document.get(field)]
    if missing:
        raise ValueError("registry missing required fields: " + ", ".join(missing))
    if document["kind"] != "strategy_module_registry":
        raise ValueError("kind must be strategy_module_registry")
    if document["schema_version"] != 1:
        raise ValueError("unsupported registry schema_version")

    statuses = set(document["statuses"])
    required_statuses = TERMINAL_STATUSES | COMPOSE_QUEUE_STATUSES
    missing_statuses = sorted(required_statuses - statuses)
    if missing_statuses:
        raise ValueError("registry statuses missing: " + ", ".join(missing_statuses))

    layers = set(document["layers"])
    parent_ids = set()
    for parent in document["parents"]:
        parent_id = parent.get("parent_id")
        if not parent_id:
            raise ValueError("parent_id is required")
        if parent_id in parent_ids:
            raise ValueError(f"duplicate parent_id: {parent_id}")
        parent_ids.add(parent_id)

    module_ids = set()
    for module in document["modules"]:
        missing_module = [field for field in REQUIRED_MODULE_FIELDS if field not in module]
        if missing_module:
            module_id = module.get("module_id", "<unknown>")
            raise ValueError(f"{module_id} missing fields: {', '.join(missing_module)}")
        module_id = module["module_id"]
        misplaced = sorted(set(module) & parent_ids)
        if misplaced:
            raise ValueError(
                f"{module_id} carries compatibility for {', '.join(misplaced)} at module level; "
                "those rows belong inside its compatibility object"
            )
        if module_id in module_ids:
            raise ValueError(f"duplicate module_id: {module_id}")
        module_ids.add(module_id)
        if module["layer"] not in layers:
            raise ValueError(f"{module_id} has unknown layer: {module['layer']}")
        if not isinstance(module["low_power"], bool):
            raise ValueError(f"{module_id} low_power must be boolean")
        for parent_id in module.get("present_in_parent", []):
            if parent_id not in parent_ids:
                raise ValueError(f"{module_id} references unknown present_in_parent: {parent_id}")
        for parent_id, status in module["compatibility"].items():
            if parent_id not in parent_ids:
                raise ValueError(f"{module_id} has compatibility for unknown parent: {parent_id}")
            if status not in statuses:
                raise ValueError(f"{module_id} has invalid compatibility status: {status}")
            if parent_id in module.get("present_in_parent", []) and status != "PRESENT_IN_PARENT":
                raise ValueError(
                    f"{module_id} is present in {parent_id} but compatibility is {status}"
                )
        for relation in module.get("before", []) + module.get("after", []):
            if relation not in module_ids and relation not in {row.get("module_id") for row in document["modules"]}:
                raise ValueError(f"{module_id} references unknown ordering relation: {relation}")


def parent_ids(document: dict[str, Any]) -> list[str]:
    return [row["parent_id"] for row in document["parents"]]


def compatibility_matrix(document: dict[str, Any]) -> dict[str, Any]:
    validate_registry(document)
    parents = parent_ids(document)
    rows = []
    for module in document["modules"]:
        cells = {}
        for parent_id in parents:
            status = module["compatibility"].get(parent_id, "NOT_TESTED")
            if parent_id in module.get("present_in_parent", []):
                status = "PRESENT_IN_PARENT"
            cells[parent_id] = status
        rows.append(
            {
                "module_id": module["module_id"],
                "display_name": module["display_name"],
                "layer": module["layer"],
                "low_power": module["low_power"],
                "cells": cells,
            }
        )
    return {
        "schema_version": 1,
        "kind": "strategy_module_compatibility_matrix",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/strategy_module_assembly.py matrix",
        "parents": parents,
        "statuses": document["statuses"],
        "rows": rows,
    }


def _status_for(module: dict[str, Any], parent_id: str) -> str:
    if parent_id in module.get("present_in_parent", []):
        return "PRESENT_IN_PARENT"
    return module.get("compatibility", {}).get(parent_id, "NOT_TESTED")


def queue_for_parent(document: dict[str, Any], parent_id: str) -> list[dict[str, Any]]:
    validate_registry(document)
    if parent_id not in parent_ids(document):
        raise ValueError(f"unknown parent_id: {parent_id}")
    rows = []
    layer_rank = {layer: index for index, layer in enumerate(document["layers"])}
    for module in document["modules"]:
        status = _status_for(module, parent_id)
        reason = "candidate_for_single_module_screen"
        if status == "PRESENT_IN_PARENT":
            reason = "already_present_in_parent"
        elif status in {"BLOCKED_INTERFACE", "REGRESSED"}:
            reason = "blocked_or_regressed"
        rows.append(
            {
                "module_id": module["module_id"],
                "display_name": module["display_name"],
                "layer": module["layer"],
                "status": status,
                "queueable": status in COMPOSE_QUEUE_STATUSES,
                "combo_pool_eligible": status in COMBO_POOL_STATUSES,
                "low_power": module["low_power"],
                "reason": reason,
                "sort_key": [
                    layer_rank[module["layer"]],
                    MODULE_PRIORITY.get(module["module_id"], 1000),
                    module["module_id"],
                ],
            }
        )
    return sorted(rows, key=lambda row: row["sort_key"])


def _selected_modules(
    document: dict[str, Any], parent_id: str, requested: list[str], mode: str
) -> list[dict[str, Any]]:
    modules_by_id = {row["module_id"]: row for row in document["modules"]}
    if requested:
        unknown = sorted(set(requested) - set(modules_by_id))
        if unknown:
            raise ValueError("unknown module_id: " + ", ".join(unknown))
        selected = [modules_by_id[module_id] for module_id in requested]
    elif mode == "combo-pool":
        selected = [
            row
            for row in document["modules"]
            if _status_for(row, parent_id) in COMBO_POOL_STATUSES
        ]
    elif mode == "queue":
        selected = [
            row
            for row in document["modules"]
            if _status_for(row, parent_id) in COMPOSE_QUEUE_STATUSES
        ]
    else:
        raise ValueError(f"unknown selection mode: {mode}")
    return selected


def _order_modules(document: dict[str, Any], modules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    layer_rank = {layer: index for index, layer in enumerate(document["layers"])}
    def order_key(row: dict[str, Any]) -> tuple[int, int, str]:
        return (
            layer_rank[row["layer"]],
            MODULE_PRIORITY.get(row["module_id"], 1000),
            row["module_id"],
        )

    selected_ids = {row["module_id"] for row in modules}
    indegree = {row["module_id"]: 0 for row in modules}
    edges: dict[str, set[str]] = defaultdict(set)
    for row in modules:
        module_id = row["module_id"]
        for before in row.get("before", []):
            if before in selected_ids and before not in edges[module_id]:
                edges[module_id].add(before)
                indegree[before] += 1
        for after in row.get("after", []):
            if after in selected_ids and module_id not in edges[after]:
                edges[after].add(module_id)
                indegree[module_id] += 1

    ready = deque(
        sorted(
            [row for row in modules if indegree[row["module_id"]] == 0],
            key=order_key,
        )
    )
    ordered = []
    by_id = {row["module_id"]: row for row in modules}
    while ready:
        row = ready.popleft()
        ordered.append(row)
        for target in sorted(edges[row["module_id"]]):
            indegree[target] -= 1
            if indegree[target] == 0:
                ready.append(by_id[target])
                ready = deque(
                    sorted(
                        ready,
                        key=order_key,
                    )
                )
    if len(ordered) != len(modules):
        cycle = sorted(module_id for module_id, count in indegree.items() if count > 0)
        raise ValueError("module ordering cycle: " + ", ".join(cycle))
    return ordered


def compose_plan(
    document: dict[str, Any],
    parent_id: str,
    requested_modules: list[str] | None = None,
    mode: str = "queue",
) -> dict[str, Any]:
    validate_registry(document)
    if parent_id not in parent_ids(document):
        raise ValueError(f"unknown parent_id: {parent_id}")
    selected = _selected_modules(document, parent_id, requested_modules or [], mode)
    ordered = _order_modules(document, selected)
    steps = []
    excluded = []
    for module in ordered:
        status = _status_for(module, parent_id)
        row = {
            "module_id": module["module_id"],
            "display_name": module["display_name"],
            "layer": module["layer"],
            "status": status,
            "fallback": module["fallback"],
            "trigger": module["trigger"],
            "risk": module["risk"],
            "low_power": module["low_power"],
        }
        if status in TERMINAL_STATUSES:
            row["decision"] = "exclude"
            excluded.append(row)
        elif mode == "combo-pool" and status not in COMBO_POOL_STATUSES:
            row["decision"] = "exclude"
            row["reason"] = "not in combo pool"
            excluded.append(row)
        else:
            row["decision"] = "single_module_screen_before_runtime_composition"
            steps.append(row)

    return {
        "schema_version": 1,
        "kind": "strategy_module_compose_plan",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/strategy_module_assembly.py compose-plan",
        "parent_id": parent_id,
        "selection_mode": mode,
        "not_upload_authorizing": True,
        "control": "parent_continuation",
        "ordered_steps": steps,
        "excluded": excluded,
        "release_rule": (
            "Only a later generated candidate that passes single-module safety, "
            "combination ablation, strict paired gate, package audit, and "
            "submission guard may enter upload flow."
        ),
    }


def strongest_summary(document: dict[str, Any]) -> dict[str, Any]:
    validate_registry(document)
    current = document.get("current_local_strongest") or {}
    return {
        "schema_version": 1,
        "kind": "strategy_module_current_local_strongest",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/strategy_module_assembly.py strongest",
        "current_local_strongest": current,
        "boundary": (
            "This is the strongest recorded local parent before strategy-module "
            "assembly screens. It is not a convergence claim about public score."
        ),
    }


def audit_source(document: dict[str, Any], parent_id: str, source_path: Path) -> dict[str, Any]:
    validate_registry(document)
    if parent_id not in parent_ids(document):
        raise ValueError(f"unknown parent_id: {parent_id}")
    source = resolve_path(source_path)
    text = source.read_text(encoding="utf-8", errors="replace")
    modules = []
    for module in document["modules"]:
        patterns = SOURCE_AUDIT_PATTERNS.get(module["module_id"], [])
        matches = []
        for pattern in patterns:
            found = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE) is not None
            matches.append({"pattern": pattern, "matched": found})
        present = bool(patterns) and all(item["matched"] for item in matches)
        current_status = _status_for(module, parent_id)
        recommendation = (
            "PRESENT_IN_PARENT"
            if present and current_status != "PRESENT_IN_PARENT"
            else current_status
        )
        modules.append(
            {
                "module_id": module["module_id"],
                "display_name": module["display_name"],
                "current_status": current_status,
                "source_patterns": matches,
                "present_by_static_audit": present,
                "recommended_status": recommendation,
            }
        )
    return {
        "schema_version": 1,
        "kind": "strategy_module_source_audit",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": (
            "python tools/strategy_module_assembly.py audit-source "
            f"--parent {parent_id} --source {source.relative_to(ROOT).as_posix()}"
        ),
        "parent_id": parent_id,
        "source_path": source.relative_to(ROOT).as_posix(),
        "boundary": (
            "Static source audit can mark a module as already present in a parent. "
            "It cannot prove independent causal value or promotion readiness."
        ),
        "modules": modules,
    }


def write_or_print(document: dict[str, Any], output: Path | None) -> None:
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    if output:
        path = resolve_path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("--quiet", action="store_true")

    matrix_parser = subparsers.add_parser("matrix")
    matrix_parser.add_argument("--output", type=Path)

    queue_parser = subparsers.add_parser("queue")
    queue_parser.add_argument("--parent", default="V50")
    queue_parser.add_argument("--output", type=Path)

    compose_parser = subparsers.add_parser("compose-plan")
    compose_parser.add_argument("--parent", default="V50")
    compose_parser.add_argument("--mode", choices=["queue", "combo-pool"], default="queue")
    compose_parser.add_argument("--module", action="append", default=[])
    compose_parser.add_argument("--output", type=Path)

    strongest_parser = subparsers.add_parser("strongest")
    strongest_parser.add_argument("--output", type=Path)

    audit_parser = subparsers.add_parser("audit-source")
    audit_parser.add_argument("--parent", default="V50")
    audit_parser.add_argument("--source", type=Path, required=True)
    audit_parser.add_argument("--output", type=Path)

    args = parser.parse_args(argv)
    registry_path = resolve_path(args.registry)
    document = load_json(registry_path)

    if args.command == "validate":
        validate_registry(document)
        if not args.quiet:
            print(f"ok {registry_path.relative_to(ROOT).as_posix()}")
        return 0
    if args.command == "matrix":
        write_or_print(compatibility_matrix(document), args.output)
        return 0
    if args.command == "queue":
        validate_registry(document)
        write_or_print(
            {
                "schema_version": 1,
                "kind": "strategy_module_queue",
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "source": "python tools/strategy_module_assembly.py queue",
                "parent_id": args.parent,
                "modules": queue_for_parent(document, args.parent),
            },
            args.output,
        )
        return 0
    if args.command == "compose-plan":
        write_or_print(
            compose_plan(document, args.parent, args.module, args.mode),
            args.output,
        )
        return 0
    if args.command == "strongest":
        write_or_print(strongest_summary(document), args.output)
        return 0
    if args.command == "audit-source":
        write_or_print(audit_source(document, args.parent, args.source), args.output)
        return 0
    raise AssertionError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
