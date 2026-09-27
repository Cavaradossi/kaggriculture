"""Validate research-card method classification without rewriting legacy cards."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PREREG_DIR = ROOT / "src" / "agent" / "experiments" / "prereg"
RESEARCH_DOC = ROOT / "docs" / "RESEARCH.md"
CARD_ID_PATTERN = re.compile(r"CARD-[A-Z0-9]+(?:-[A-Z0-9]+)*")

METHOD_FAMILIES = {
    "RL", "DP", "SUPERVISED_ML", "OR", "HEURISTIC", "SEARCH",
    "GAME_THEORY", "HYBRID",
}
DECISION_SCOPES = {
    "FULL_POLICY", "CRITICAL_NODE", "MACRO_ACTION", "ORDER_SELECTOR",
    "PARAMETER_SELECTOR", "RESIDUAL_PATCH",
}
DEPLOYMENT_FORMS = {
    "ONLINE_MODEL", "LOOKUP_TABLE", "COMPILED_RULES", "FIXED_TAPE",
    "HYBRID_FALLBACK",
}
CLASSIFICATION_FIELDS = (
    "method_family", "decision_scope", "deployment_form", "base_policy",
    "unique_change", "fallback",
)
RL_FIELDS = (
    "agent", "environment", "observation", "action", "reward", "return",
    "discount_factor", "policy", "value_function", "transition",
    "exploration", "learning_algorithm", "hyperparameters", "termination",
    "evaluation",
)
METHOD_REQUIREMENTS = {
    "DP": (
        "state_definition", "transition_equation", "optimal_substructure",
        "boundary_conditions", "recurrence", "complexity", "oracle_or_gap",
    ),
    "SUPERVISED_ML": (
        "label_source", "feature_boundary", "target_or_loss", "data_split",
        "calibration", "ood_protocol", "deployment_consumer",
    ),
    "OR": (
        "decision_variables", "objective", "hard_constraints", "feasibility",
        "solver_or_heuristic", "optimality_gap", "budget", "fallback",
    ),
    "HEURISTIC": (
        "candidate_generation", "scoring_or_priority", "trigger_condition",
        "applicability_domain", "safety_condition", "fallback",
    ),
    "SEARCH": (
        "search_space", "mutation_operator", "evaluator", "budget",
        "acceptance_rule", "deduplication", "compiled_output",
    ),
    "GAME_THEORY": (
        "players", "information_structure", "move_order", "payoff",
        "opponent_assumptions", "solution_concept", "deployment_output",
    ),
}


def present(value: Any) -> bool:
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def card_id(card: dict[str, Any], path: Path) -> str:
    return str(card.get("card_id") or card.get("card") or path.stem)


def strict_card(card: dict[str, Any], cid: str, ready_ids: set[str]) -> bool:
    """Whether this card must satisfy the full schema rather than be reported as legacy.

    A preregistration's own `status` string is not evidence that the card is current: eleven archived
    preregs still say `PLAN_READY` long after their campaigns closed, and docs/BLUEPRINT.md states
    that a `PLAN_READY` in an old record applied only at the time it was written. docs/RESEARCH.md is
    the only current-state index, so readiness is read from there and a prereg status alone never
    makes a card strict.
    """
    return card.get("classification_version") == 1 or cid in ready_ids


def ready_card_ids(path: Path = RESEARCH_DOC) -> set[str]:
    """Card ids docs/RESEARCH.md marks PLAN_READY, the only live authorization in the portfolio.

    A mention of the token inside backticks is prose about the token, not an index entry: the portfolio
    section repeatedly writes ``没有 `PLAN_READY` `` next to a decided card's id to say it is not authorised,
    and the ±3-line window used to read that as a readiness claim for whatever id happened to sit nearby.
    """
    if not path.is_file():
        return set()
    lines = path.read_text(encoding="utf-8").splitlines()
    ready = set()
    for index, line in enumerate(lines):
        if "PLAN_READY" not in line:
            continue
        if line.count("`PLAN_READY`") == line.count("PLAN_READY"):
            continue
        for window in lines[max(0, index - 3):index + 4]:
            ready.update(CARD_ID_PATTERN.findall(window))
    return ready


def display_path(path: Path) -> str:
    resolved = path if path.is_absolute() else ROOT / path
    return str(resolved.resolve().relative_to(ROOT.resolve())).replace("\\", "/")


def classify(path: Path, card: dict[str, Any], ready_ids: frozenset[str] = frozenset()) -> dict[str, Any]:
    cid = card_id(card, path)
    missing: list[str] = []
    errors: list[str] = []
    legacy = not strict_card(card, cid, ready_ids)
    stale_plan_ready = str(card.get("status", "")).startswith("PLAN_READY") and cid not in ready_ids
    for field in CLASSIFICATION_FIELDS:
        if not present(card.get(field)):
            missing.append(field)
    if missing and not legacy:
        errors.append("strict card lacks classification fields: " + ", ".join(missing))

    families = card.get("method_family")
    if isinstance(families, str):
        families = [families]
    if families is not None:
        if not isinstance(families, list) or not families:
            errors.append("method_family must be a non-empty string or list")
            families = []
        for family in families:
            if family not in METHOD_FAMILIES:
                errors.append(f"invalid method_family: {family}")
    for field, allowed in (
        ("decision_scope", DECISION_SCOPES),
        ("deployment_form", DEPLOYMENT_FORMS),
    ):
        value = card.get(field)
        if value is not None and value not in allowed:
            errors.append(f"invalid {field}: {value}")
    if isinstance(families, list) and "HYBRID" in families and not present(card.get("method_components")):
        errors.append("HYBRID requires method_components")
    if card.get("decision_scope") != "FULL_POLICY" and not legacy:
        if not (present(card.get("trigger_condition")) or present(card.get("decision_point"))):
            errors.append("non-FULL_POLICY requires trigger_condition or decision_point")
    if card.get("deployment_form") == "ONLINE_MODEL":
        for field in ("inference_budget", "model_artifact_hash", "fallback"):
            if not present(card.get(field)):
                errors.append(f"ONLINE_MODEL requires {field}")
    if card.get("deployment_form") == "FIXED_TAPE":
        for field in ("tape_or_action_artifact", "replay_equivalence"):
            if not present(card.get(field)):
                errors.append(f"FIXED_TAPE requires {field}")

    for family in families or []:
        source = {**card}
        if family == "RL":
            source.update(card.get("rl_specification", {}) or {})
            for field in RL_FIELDS:
                ok = present(source.get(field))
                if field == "value_function" and source.get(field) == "not_used":
                    ok = True
                if not ok and not legacy:
                    errors.append(f"RL requires {field}")
        elif family in METHOD_REQUIREMENTS:
            source.update(card.get("method_specification", {}) or {})
            for field in METHOD_REQUIREMENTS[family]:
                if not present(source.get(field)) and not legacy:
                    errors.append(f"{family} requires {field}")

    return {
        "card_id": cid,
        "path": display_path(path),
        "status": "LEGACY_UNCLASSIFIED" if legacy else ("INVALID" if errors else "VALID"),
        "missing_classification": missing,
        "errors": errors,
        "stale_plan_ready": stale_plan_ready,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="JSON cards; default scans prereg/")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()
    paths = [Path(value) for value in args.paths] or sorted(PREREG_DIR.glob("*.json"))
    ready_ids = ready_card_ids()
    rows = []
    for raw_path in paths:
        path = raw_path if raw_path.is_absolute() else ROOT / raw_path
        try:
            card = json.loads(path.read_text(encoding="utf-8"))
            rows.append(classify(path, card, ready_ids))
        except Exception as exc:
            rows.append({
                "card_id": path.stem,
                "path": display_path(path),
                "status": "INVALID",
                "missing_classification": [],
                "errors": [f"{type(exc).__name__}: {exc}"],
                "stale_plan_ready": False,
            })
    if args.as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            detail = "; ".join(row["errors"]) or ", ".join(row["missing_classification"])
            if row["stale_plan_ready"]:
                detail = "; ".join(filter(None, [detail, "status says PLAN_READY but "
                                                           "docs/RESEARCH.md does not index it"]))
            print(f"{row['status']:20} {row['card_id']} {detail}".rstrip())
    if any(row["status"] == "INVALID" for row in rows):
        return 2
    return 1 if any(row["status"] == "LEGACY_UNCLASSIFIED" for row in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
