import pytest

from tools.build_v43_late_variants import build_variant
from tools.compare_late_action_paths import summarize_action_changes


def test_build_variant_disables_only_requested_guard():
    source = "\n".join(
        [
            "if step%24==23:result=_r51_close_warehouse(observation,result)",
            "result=_r95_replenish(observation,result)",
            (
                "if configuration is None or all(configuration.get(k,v)==v for k,v in "
                "[('boardSize',10),('turnsPerDay',24),('shedCapacity',100),"
                "('maxMarketOrdersPerTurn',10),('farmHandCostMult',1)]):result=_r97_supply(observation,result)"
            ),
        ]
    )
    result = build_variant(
        source,
        "without_r95",
        disable_r51=False,
        disable_r95=True,
        disable_r97=False,
    )
    assert "if _V43_LATE_R95:result=_r95_replenish(observation,result)" in result
    assert "if step%24==23:result=_r51_close_warehouse(observation,result)" in result
    assert "if _V43_LATE_R97" not in result
    assert "_V43_LATE_R95=False" in result


def test_build_variant_rejects_missing_requested_guard():
    with pytest.raises(RuntimeError, match="expected one replacement"):
        build_variant(
            "result=_r95_replenish(observation,result)",
            "missing_r51",
            disable_r51=True,
            disable_r95=False,
            disable_r97=False,
        )


def test_summarize_action_changes_separates_late_steps():
    same = {"farmer": ["PASS"], "hands": [], "market": []}
    early = {"farmer": ["NORTH"], "hands": [], "market": []}
    late = {"farmer": ["SOUTH"], "hands": [], "market": []}
    candidate = [same for _ in range(433)]
    control = [same for _ in range(433)]
    candidate[10] = early
    candidate[432] = late
    changed, late_changed = summarize_action_changes(candidate, control)
    assert changed == [10, 432]
    assert late_changed == [432]
