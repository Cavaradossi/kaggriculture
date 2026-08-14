"""Production defaults: core-planner v2 layers stay OFF until a holdout passes."""
from src.agent.strategy import (
    L_CAPITAL_PLANNER_V2, L_DEADLINE_SCHEDULER_V2, is_enabled, load,
)


def test_core_planner_v2_layers_default_off():
    assert is_enabled(L_CAPITAL_PLANNER_V2) is False
    assert is_enabled(L_DEADLINE_SCHEDULER_V2) is False
    layers = load()["layers"]
    assert layers[L_CAPITAL_PLANNER_V2] is False
    assert layers[L_DEADLINE_SCHEDULER_V2] is False


def test_core_planner_v2_apply_is_identity_when_off():
    from src.agent.capital_planner_v2 import apply
    plan = {"hire_count": 4, "buy_land_target": 1, "animal_target": 5}
    out = apply(None, dict(plan))
    assert out == plan


def test_deadline_scheduler_v2_returns_none_when_off():
    from src.agent.deadline_scheduler_v2 import assign_or_none
    assert assign_or_none([(0, 0)], [{"target": (1, 1), "kind": "water"}]) is None
