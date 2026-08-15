import pytest

from tools.day_option_compiler import (
    SHED_CAPACITY,
    apply_option,
    compile_options,
)


def _scenario(**overrides):
    base = {
        "day": 10,
        "cash": 3200,
        "paid_land": 1,
        "crew": 4,
        "herd": 10,
        "crop_units": {"WHEAT": 20, "MELON": 12},
        "mature_reachable_24": {"MELON": 4},
        "shed_used": 40,
        "forecast_sell_24": {"MELON": 8},
    }
    base.update(overrides)
    return base


def _option(report, name):
    return next(item for item in report["options"] if item["name"] == name)


def test_compiler_is_deterministic_and_emits_all_option_families():
    first = compile_options(_scenario())
    second = compile_options(_scenario())
    assert first == second
    assert [item["name"] for item in first["options"]] == [
        "maintain", "expand_land", "production_push", "liquidate",
    ]
    assert all("precondition" in item and "fallback" in item
               for item in first["options"])


def test_expand_land_requires_cash_reserve_and_crew():
    assert _option(compile_options(_scenario(cash=2999)), "expand_land")["feasible"]
    assert not _option(compile_options(_scenario(cash=1079)), "expand_land")["feasible"]
    assert not _option(compile_options(_scenario(crew=1)), "expand_land")["feasible"]


def test_land_ceiling_and_day_window_are_respected():
    assert not _option(compile_options(_scenario(paid_land=3)), "expand_land")["feasible"]
    assert not _option(compile_options(_scenario(day=4)), "expand_land")["feasible"]
    assert not _option(compile_options(_scenario(day=19)), "expand_land")["feasible"]


def test_production_and_liquidation_respect_shed_capacity():
    full = compile_options(_scenario(shed_used=SHED_CAPACITY))
    assert not _option(full, "production_push")["feasible"]
    assert not _option(full, "liquidate")["feasible"]
    assert _option(compile_options(_scenario(day=27, shed_used=90)), "liquidate")["feasible"]


def test_transition_preserves_cash_land_and_shed_invariants():
    scenario = _scenario()
    report = compile_options(scenario)
    for item in report["options"]:
        if item["feasible"]:
            state = apply_option(scenario, item)
            assert state["cash"] >= 0
            assert 0 <= state["paid_land"] <= 3
            assert 0 <= state["shed_used"] <= SHED_CAPACITY


def test_terminal_liquidation_requires_day_and_reachable_mature_units():
    scenario = _scenario(day=26, mature_reachable_24={"MELON": 3})
    assert not _option(compile_options(scenario), "liquidate")["feasible"]
    scenario["day"] = 27
    assert _option(compile_options(scenario), "liquidate")["feasible"]
    scenario["mature_reachable_24"] = {"MELON": 20}
    scenario["shed_used"] = 90
    assert not _option(compile_options(scenario), "liquidate")["feasible"]
