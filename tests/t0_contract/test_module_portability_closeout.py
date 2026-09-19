from tools.module_portability_closeout import build_closeout


def test_shared_parent_presence_is_not_migration_evidence():
    result = build_closeout()
    assert result["status"] == "DECIDED_STOP_NO_CROSS_CHASSIS_SURVIVOR"
    assert result["migration"]["independent_migrations"] == 0
    assert all(
        item["module_present"] and not item["independent_migration"]
        for item in result["parents"].values()
    )


def test_composition_is_fail_closed_without_a_migration_survivor():
    result = build_closeout()
    assert result["composition"]["status"] == "NOT_AUTHORIZED"
    assert result["composition"]["pairs_tested"] == []
    assert result["production"]["changed"] is False
    assert result["production"]["upload_authorized"] is False
