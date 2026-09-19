"""Build an auditable portability and composition matrix from the mechanism ledger.

This tool classifies evidence; it does not claim that static state-function
rows are portable. A module is portable only after it passes migration tests on
at least two distinct parent chassis with the same fallback and safety contract.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "replay_catalog" / "references" / "oss-mechanism-inventory.json"
V46_DECISION = ROOT / "src" / "agent" / "experiments" / "results" / "v46_module_attribution" / "decision.json"

TARGETS = ("production_0909", "pipe7_repaired", "ahmed_v46", "ahmed_v49")

PORTABILITY_RULES = {
    "NOT_TESTED": "No cross-chassis migration run with a frozen parent fallback.",
    "SAME_FAMILY_ONLY": "Evidence is limited to one lineage or same-family diagnostics.",
    "STATIC_ONLY": "The mechanism is readable, but no controlled runtime migration evidence exists.",
    "CROSS_CHASSIS_NONREGRESSION": "At least two distinct parent chassis passed the registered migration contract.",
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _target_context(row: dict[str, Any]) -> dict[str, Any]:
    context = " ".join(row.get("required_context") or []).lower()
    risks = set(row.get("risk") or [])
    node = row.get("node_id", "")
    if node == "pipe7_repaired_20260916":
        eligible = ["pipe7_repaired"]
    elif node == "ahmed_v46":
        eligible = ["ahmed_v46"]
    elif node == "ahmed_v49":
        eligible = ["ahmed_v49"]
    elif node == "ahmed_v43":
        eligible = ["ahmed_v46", "ahmed_v49"]
    else:
        eligible = []
    return {
        "declared_parent_context": row.get("required_context") or [],
        "eligible_targets_by_static_context": eligible,
        "portable_state_interface": row.get("composable") == "state_function"
        and "tape_dependent" not in risks
        and "action_sequence" not in (row.get("composable"),),
        "fallback_required": True,
        "static_context_text": context,
    }


def _v46_migration_evidence() -> dict[str, Any]:
    if not V46_DECISION.exists():
        return {"available": False}
    decision = load_json(V46_DECISION)
    return {
        "available": True,
        "kind": "same_family_diagnostic",
        "card_id": decision.get("card_id"),
        "cells": decision.get("run", {}).get("cells"),
        "crashes": decision.get("run", {}).get("crashes"),
        "variants": {
            "opening": "v46_no_open",
            "race": "v46_no_race",
            "sale_advance": "v46_no_advance",
        },
        "boundary": (
            "All variants share the V46 source and the test is diagnostic. "
            "It does not establish cross-version portability."
        ),
    }


def build_matrix() -> dict[str, Any]:
    ledger = load_json(LEDGER)
    rows = []
    for row in ledger.get("mechanisms", []):
        if row.get("composable") != "state_function" or row.get("ablatable") is not True:
            continue
        context = _target_context(row)
        status = "STATIC_ONLY"
        evidence: list[dict[str, Any]] = []
        if row.get("mechanism_id") in {
            "PIPE7_TERMINAL_DOMINANCE_CERTIFICATE",
            "_V49_FUNDED_SALE_TIMING_AND_WORKER",
            "_R95_REPLENISHMENT",
            "_R51_WAREHOUSE_CLOSE",
        }:
            status = "SAME_FAMILY_ONLY"
        if row.get("mechanism_id") == "GAME_THEORETIC_SELL_FRONTLOAD_AND_FINITE_ROLLOUT":
            status = "STATIC_ONLY"
        rows.append(
            {
                "mechanism_id": row["mechanism_id"],
                "node_id": row["node_id"],
                "version": row.get("version"),
                "claim_status": row.get("claim_status"),
                "portability_status": status,
                "targets": context,
                "risks": row.get("risk") or [],
                "evidence": evidence,
            }
        )

    return {
        "schema_version": 1,
        "kind": "module_portability_matrix",
        "matrix_rule": (
            "A module is CROSS_CHASSIS_NONREGRESSION only after the same "
            "state interface, parent fallback, and safety contract pass on "
            "two distinct parent chassis. Package H2H is not migration evidence."
        ),
        "targets": list(TARGETS),
        "portability_statuses": PORTABILITY_RULES,
        "existing_migration_evidence": [_v46_migration_evidence()],
        "modules": rows,
        "composition_policy": {
            "single_module_first": True,
            "pairwise_only_after_single_module_pass": True,
            "conflict_keys": [
                "opening_market_order",
                "sale_horizon",
                "sale_advance",
                "terminal_window",
                "shed_capacity",
                "parent_continuation",
            ],
            "eligible_pairs": [],
            "eligible_pairs_reason": (
                "No module currently has CROSS_CHASSIS_NONREGRESSION evidence; "
                "composition is therefore not authorized."
            ),
            "not_upload_authorizing": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    document = build_matrix()
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
