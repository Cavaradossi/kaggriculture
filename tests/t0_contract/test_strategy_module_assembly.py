import json
from pathlib import Path

from tools.strategy_module_assembly import (
    DEFAULT_REGISTRY,
    COMBO_POOL_STATUSES,
    audit_source,
    compatibility_matrix,
    compose_plan,
    queue_for_parent,
    strongest_summary,
    validate_registry,
)


ROOT = Path(__file__).resolve().parents[2]


def load_registry():
    return json.loads(DEFAULT_REGISTRY.read_text(encoding="utf-8"))


def test_strategy_module_registry_validates_and_names_v50_parent():
    document = load_registry()
    validate_registry(document)
    assert document["kind"] == "strategy_module_registry"
    assert document["current_local_strongest"]["parent_id"] == "V50"
    assert any(parent["parent_id"] == "V50" for parent in document["parents"])


def test_v50_queue_excludes_modules_already_present_in_parent():
    document = load_registry()
    queue = queue_for_parent(document, "V50")
    by_id = {row["module_id"]: row for row in queue}
    assert by_id["funded_opening"]["status"] == "PRESENT_IN_PARENT"
    assert by_id["funded_opening"]["queueable"] is False
    assert by_id["day11_sheep_v233x"]["status"] == "PRESENT_IN_PARENT"
    assert by_id["weedlag"]["queueable"] is False
    assert by_id["terminal_dominance_certificate"]["status"] == "PRESENT_IN_PARENT"
    assert by_id["terminal_dominance_certificate"]["queueable"] is False
    assert by_id["anti_wheat_shock"]["queueable"] is False
    assert by_id["anti_wheat_shock"]["status"] == "BLOCKED_INTERFACE"


def test_matrix_uses_extensible_statuses_without_rewriting_old_tools():
    document = load_registry()
    matrix = compatibility_matrix(document)
    assert matrix["kind"] == "strategy_module_compatibility_matrix"
    assert "INCONCLUSIVE_LOW_POWER" in matrix["statuses"]
    v50_cells = {row["module_id"]: row["cells"]["V50"] for row in matrix["rows"]}
    assert v50_cells["h5_sale_race"] == "PRESENT_IN_PARENT"
    assert v50_cells["anti_wheat_shock"] == "BLOCKED_INTERFACE"
    assert v50_cells["lightgbm_xgboost_selector"] == "BLOCKED_INTERFACE"


def test_compose_plan_is_ordered_and_not_upload_authorizing():
    document = load_registry()
    plan = compose_plan(
        document,
        "V50",
        requested_modules=[
            "orderpri2",
            "terminal_dominance_certificate",
            "zero_idle_wheat_microcycle",
        ],
    )
    assert plan["not_upload_authorizing"] is True
    assert [row["module_id"] for row in plan["ordered_steps"]] == ["zero_idle_wheat_microcycle"]
    assert [row["module_id"] for row in plan["excluded"]] == [
        "terminal_dominance_certificate",
        "orderpri2",
    ]
    assert all(row["fallback"] == "parent_continuation" for row in plan["ordered_steps"])


def test_combo_pool_mode_only_accepts_runtime_safe_or_nonregression_modules():
    document = load_registry()
    plan = compose_plan(document, "V50", mode="combo-pool")
    assert plan["ordered_steps"] == []
    assert all(row["status"] not in COMBO_POOL_STATUSES for row in plan["excluded"])


def test_strongest_summary_keeps_public_score_boundary_out_of_scope():
    document = load_registry()
    summary = strongest_summary(document)
    assert summary["current_local_strongest"]["parent_id"] == "V50"
    assert "not a convergence claim" in summary["boundary"]


def test_static_source_audit_detects_modules_already_in_v50():
    document = load_registry()
    v50 = ROOT / ".research/open_source/extracted_agents/ahmedberatozer__kaggriculture-v50-early-yarn-commit/capture-refresh/main.py"
    if not v50.is_file():
        return
    audit = audit_source(document, "V50", v50)
    by_id = {row["module_id"]: row for row in audit["modules"]}
    assert by_id["terminal_dominance_certificate"]["present_by_static_audit"] is True
    assert by_id["overflow_shedroom"]["present_by_static_audit"] is True
    assert by_id["h5_sale_race"]["present_by_static_audit"] is True
    assert by_id["orderpri2"]["present_by_static_audit"] is True


def test_a_measured_no_gain_module_is_not_queued_again():
    """The queue must not re-propose a module that was already measured at the funding bar."""
    document = load_registry()
    assert "NO_MEASURED_GAIN" in document["statuses"]
    module = dict(document["modules"][0])
    module["module_id"] = "probe_measured_no_gain"
    module["compatibility"] = {"V50": "NO_MEASURED_GAIN"}
    module["present_in_parent"] = []
    document["modules"] = document["modules"] + [module]
    validate_registry(document)
    row = {r["module_id"]: r for r in queue_for_parent(document, "V50")}["probe_measured_no_gain"]
    assert row["queueable"] is False
    assert row["combo_pool_eligible"] is False
    assert row["reason"] == "measured_without_gain_at_the_bar"
    plan = compose_plan(document, "V50", requested_modules=["probe_measured_no_gain"])
    assert plan["ordered_steps"] == []


def test_the_funded_sale_release_guard_is_recorded_against_its_parent():
    document = load_registry()
    validate_registry(document)
    assert any(parent["parent_id"] == "V53" for parent in document["parents"])
    guard = [m for m in document["modules"] if m["module_id"] == "funded_forward_sale_release"]
    assert len(guard) == 1
    assert guard[0]["compatibility"]["V53"] == "NO_MEASURED_GAIN"
    assert guard[0]["low_power"] is False
    measured = guard[0]["measured"]
    assert measured["band"].startswith("7480-7495")
    assert measured["funding_bar_coins_per_cluster"] == 2000
    assert measured["funding_bar_met"] is False
    assert set(measured["paired_by_examiner"]) == set(measured["se_by_examiner"])
