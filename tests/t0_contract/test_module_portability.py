import json

from tools.module_portability import (
    PORTABILITY_RULES,
    TARGETS,
    build_matrix,
)


def test_matrix_is_fail_closed_for_unproven_portability():
    matrix = build_matrix()
    assert matrix["targets"] == list(TARGETS)
    assert set(matrix["portability_statuses"]) == set(PORTABILITY_RULES)
    assert all(
        row["portability_status"] != "CROSS_CHASSIS_NONREGRESSION"
        for row in matrix["modules"]
    )


def test_matrix_requires_fallback_and_records_composition_policy():
    matrix = build_matrix()
    assert all(row["targets"]["fallback_required"] for row in matrix["modules"])
    policy = matrix["composition_policy"]
    assert policy["single_module_first"] is True
    assert policy["pairwise_only_after_single_module_pass"] is True
    assert policy["eligible_pairs"] == []
    assert policy["not_upload_authorizing"] is True


def test_existing_v46_attribution_is_not_mislabeled_as_portability():
    matrix = build_matrix()
    evidence = matrix["existing_migration_evidence"][0]
    assert evidence["kind"] == "same_family_diagnostic"
    assert "does not establish cross-version portability" in evidence["boundary"]
