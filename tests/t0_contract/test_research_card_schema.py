from pathlib import Path

from tools.validate_research_card import classify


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
