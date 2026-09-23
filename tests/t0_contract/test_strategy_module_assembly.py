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


def test_a_compatibility_row_written_at_module_level_is_rejected():
    """A spliced line that lands outside its object used to validate clean; it must not.

    A JSON document still parses with a stray key where a sibling belongs, so the queue silently
    loses the row: the guard is on the field set, not on the parser.
    """
    document = load_registry()
    document["modules"][0]["Pipe18"] = "PRESENT_IN_PARENT"
    try:
        validate_registry(document)
    except ValueError as error:
        assert "at module level" in str(error)
    else:
        raise AssertionError("a stray module-level key passed validation")


def test_pipe18_column_records_presence_and_blocked_interfaces():
    document = load_registry()
    queue = {row["module_id"]: row for row in queue_for_parent(document, "Pipe18")}
    assert queue["terminal_dominance_certificate"]["status"] == "PRESENT_IN_PARENT"
    assert queue["carrot2_herd2_cowswap"]["status"] == "BLOCKED_INTERFACE"
    assert queue["zero_idle_wheat_microcycle"]["status"] == "BLOCKED_INTERFACE"
    assert queue["anti_wheat_shock"]["status"] == "NOT_TESTED"
    assert not queue["front_run_bundle"]["queueable"]
