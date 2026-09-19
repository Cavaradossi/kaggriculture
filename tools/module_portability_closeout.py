"""Close out module portability and composition gates without false promotion.

This audit deliberately distinguishes a module that is already present in two
parents from a module that was independently migrated into both parents.
The former is shared lineage evidence, not portability evidence.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PARENTS = {
    "pipe7_repaired": ROOT / "src/agent/experiments/results/oss_late_v45_screen/pipe7_repaired_main.py",
    "ahmed_v46": ROOT / "src/agent/experiments/candidates/v46_module_attribution/v46_full.py",
}
MARKERS = (
    "START, FINAL = (712, 718)",
    "def dominates(",
    "def plan_terminal(",
    "def terminal_action(",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def audit_parent(path: Path) -> dict[str, Any]:
    source = path.read_text(encoding="utf-8")
    ast.parse(source, filename=str(path))
    present = {marker: marker in source for marker in MARKERS}
    return {
        "path": str(path.relative_to(ROOT)),
        "source_sha256": sha256(path.read_bytes()),
        "syntax_valid": True,
        "terminal_module_markers": present,
        "module_present": all(present.values()),
        "independent_migration": False,
        "reason": (
            "The parent already contains the terminal planner. No separately "
            "compiled module was injected and compared against its parent fallback."
        ),
    }


def build_closeout() -> dict[str, Any]:
    parents = {name: audit_parent(path) for name, path in PARENTS.items()}
    return {
        "schema_version": 1,
        "kind": "module_portability_closeout",
        "card_id": "CARD-MODULE-PORTABILITY-TRIAGE-20260919",
        "status": "DECIDED_STOP_NO_CROSS_CHASSIS_SURVIVOR",
        "scope": "compatibility matrix -> migration gate -> composition gate",
        "module": "PIPE7_TERMINAL_DOMINANCE_CERTIFICATE",
        "parents": parents,
        "migration": {
            "status": "NOT_PROVEN",
            "distinct_parent_count": len(parents),
            "independent_migrations": 0,
            "trigger_probe": "not interpreted as migration evidence",
            "fallback_probe": "not interpreted as migration evidence",
            "decision": (
                "Both audited parents already expose the same terminal-planner "
                "family. Shared presence cannot establish that a separately "
                "ported module preserves behavior or has no regression."
            ),
        },
        "composition": {
            "status": "NOT_AUTHORIZED",
            "pairs_tested": [],
            "reason": (
                "Composition requires at least one module with "
                "CROSS_CHASSIS_NONREGRESSION evidence. The migration gate "
                "produced none, so running pairwise ablations would violate "
                "the preregistered gate and would repeat the invalid assembly "
                "failure documented for CARD-OSS-V39-MODULE-COMPOSITION."
            ),
        },
        "other_candidates": {
            "status": "NO_QUALIFIED_SURVIVOR",
            "items": [
                "_R51_WAREHOUSE_CLOSE",
                "_R95_REPLENISHMENT",
                "_V49_FUNDED_SALE_TIMING_AND_WORKER",
                "GAME_THEORETIC_SELL_FRONTLOAD_AND_FINITE_ROLLOUT",
            ],
            "reason": (
                "The matrix contains only same-family, package-level, or static "
                "evidence for these candidates; none has two independent "
                "parent-fallback migration passes."
            ),
        },
        "production": {
            "changed": False,
            "upload_authorized": False,
            "next_card": "STOP_AND_REPORT",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    document = build_closeout()
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
