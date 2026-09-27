import json
from pathlib import Path

from tools.validate_research_card import (
    ROOT,
    card_id,
    classify,
    ready_card_ids,
)


def test_legacy_card_is_reported_without_being_rejected():
    result = classify(
        Path("src/agent/experiments/prereg/old.json"),
        {"card": "CARD-OLD", "class": "DIAGNOSTIC"},
    )
    assert result["status"] == "LEGACY_UNCLASSIFIED"
    assert result["errors"] == []


def test_new_rl_card_requires_first_principles_fields():
    card = {
        "card": "CARD-RL",
        "classification_version": 1,
        "method_family": "RL",
        "decision_scope": "CRITICAL_NODE",
        "deployment_form": "ONLINE_MODEL",
        "base_policy": "V50",
        "unique_change": "selector",
        "fallback": "parent",
        "decision_point": "step 144",
        "rl_specification": {"agent": "selector"},
    }
    result = classify(Path("src/agent/experiments/prereg/rl.json"), card)
    assert result["status"] == "INVALID"
    assert any("RL requires environment" in error for error in result["errors"])
    assert any("ONLINE_MODEL requires inference_budget" in error for error in result["errors"])


def test_complete_hybrid_card_is_valid():
    card = {
        "card": "CARD-HYBRID",
        "classification_version": 1,
        "method_family": ["RL", "HEURISTIC", "HYBRID"],
        "method_components": ["RL", "HEURISTIC"],
        "decision_scope": "CRITICAL_NODE",
        "deployment_form": "HYBRID_FALLBACK",
        "base_policy": "V50",
        "unique_change": "local selector",
        "fallback": "parent continuation",
        "decision_point": "step 144",
        "rl_specification": {
            "agent": "selector", "environment": "pinned engine",
            "observation": "public state", "action": "arm",
            "reward": "terminal margin", "return": "finite sum",
            "discount_factor": 1, "policy": "argmax",
            "value_function": "not_used", "transition": "engine",
            "exploration": "enumeration", "learning_algorithm": "BC",
            "hyperparameters": {"seed": 1}, "termination": "DONE",
            "evaluation": "paired H2H",
        },
        "method_specification": {
            "candidate_generation": "parent action",
            "scoring_or_priority": "fixed rule",
            "trigger_condition": "named event",
            "applicability_domain": "parent shape",
            "safety_condition": "schema valid",
            "fallback": "parent",
        },
    }
    result = classify(Path("src/agent/experiments/prereg/hybrid.json"), card)
    assert result["status"] == "VALID"


def archived_prereg_claiming_readiness():
    return {"card": "CARD-ARCHIVED", "status": "PLAN_READY", "class": "PRODUCTION_CANDIDATE"}


def test_a_prereg_status_string_alone_does_not_make_a_card_current():
    """Eleven closed campaigns still carry `PLAN_READY` in their own file; that is a stale label.

    docs/BLUEPRINT.md says a `PLAN_READY` in an old record applied only at the time it was written,
    and docs/RESEARCH.md is the only current-state index. So the validator must not treat the
    prereg string as authorization - it reports the disagreement instead.
    """
    result = classify(Path("src/agent/experiments/prereg/archived.json"),
                      archived_prereg_claiming_readiness())
    assert result["status"] == "LEGACY_UNCLASSIFIED"
    assert result["stale_plan_ready"] is True


def test_only_the_card_the_index_names_is_gated_as_current():
    result = classify(Path("src/agent/experiments/prereg/archived.json"),
                      archived_prereg_claiming_readiness(), ready_ids=frozenset({"CARD-ARCHIVED"}))
    assert result["stale_plan_ready"] is False
    assert result["status"] == "INVALID"
    assert any(field in " ".join(result["missing_classification"])
               for field in ("method_family", "decision_scope"))


def test_a_strict_card_with_no_classification_fields_is_not_valid():
    """A certified-new card that declares none of the six fields used to print VALID.

    Only `errors` decide the status, and the classification fields were collected into a separate
    `missing` list - so a card could claim `classification_version: 1` and be named `PLAN_READY` in
    docs/RESEARCH.md while supplying no method family, decision scope, deployment form, base policy,
    unique change or fallback at all. That is the exact hole the classification regime exists to
    close, and a green line from the validator would have hidden it.
    """
    result = classify(Path("src/agent/experiments/prereg/bare.json"),
                      {"card": "CARD-BARE", "classification_version": 1,
                       "decision_scope": "FULL_POLICY"})
    assert result["status"] == "INVALID"
    assert any("strict card lacks classification fields" in error for error in result["errors"])
    assert "method_family" in result["missing_classification"]


def test_ready_card_ids_pairs_readiness_with_a_card_id(tmp_path):
    doc = tmp_path / "RESEARCH.md"
    doc.write_text("# index\n\n| CARD-CURRENT-20260923 | PLAN_READY |\n\n"
                   "以上不是预注册实验或 `PLAN_READY`。\n", encoding="utf-8")
    assert ready_card_ids(doc) == {"CARD-CURRENT-20260923"}


def test_prose_about_the_token_does_not_authorise_a_card_that_sits_nearby(tmp_path):
    """A decided card was being reported as live because the portfolio line above it said 没有 PLAN_READY.

    The window around a readiness mention exists so a table row whose id sits on the previous line still
    counts, but that also swept up sentences which use the token to deny readiness.
    """
    doc = tmp_path / "RESEARCH.md"
    doc.write_text("### 4.7 第58卡已判定收口 CARD-DECIDED-20260926\n\n"
                   "**本支没有 `PLAN_READY`，`STOP_AND_REPORT` 继续成立。**\n", encoding="utf-8")
    assert ready_card_ids(doc) == set()


def test_the_portfolio_indexes_at_most_one_ready_card():
    """A second live card would silently authorize two campaigns at once.

    Archived preregs are allowed to keep a stale `PLAN_READY` string - this reports on it, it does
    not rewrite history - but a card that claims schema certification may not claim readiness the
    index does not back.
    """
    named = ready_card_ids()
    assert len(named) <= 1
    for path in sorted((ROOT / "src/agent/experiments/prereg").glob("*.json")):
        card = json.loads(path.read_text(encoding="utf-8"))
        if card.get("classification_version") == 1 and str(card.get("status", "")).startswith("PLAN_READY"):
            assert card_id(card, path) in named, path
