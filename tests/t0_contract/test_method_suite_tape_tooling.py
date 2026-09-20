"""Contract tests for the special-action tape tooling merged into main.

Covers the pieces the queue lane reuses: the fail-closed window validator, the
registered arms, the second-window mode, and the selector compiler's promise
that unnamed contexts keep the shipped routing exactly.
"""
import copy
import importlib.util
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import method_suite_arms as arms  # noqa: E402


def test_every_registered_arm_validates_and_changes_the_tape():
    parent = arms.base_tapes()
    for name in arms.ARMS:
        tapes, changed, applied = arms.build_variant_tapes(name)
        assert not arms.validate_variant(name, parent, tapes), name
        assert applied is (name != "control") or name == "control"
        assert (len(changed) > 0) == (name != "control"), name


def test_crew_and_seed_and_land_and_followthrough_failures_are_all_refused():
    parent = arms.base_tapes()

    def mutate(step, fn):
        tapes = copy.deepcopy(parent)
        fn(tapes[0][step])
        return tapes

    short_hands = mutate(150, lambda row: row.__setitem__("hands", list(row.get("hands") or [])[:6]))
    assert any("hands length" in p for p in arms.validate_variant("x", parent, short_hands))
    dropped_seeds = mutate(159, lambda row: row.__setitem__("market", []))
    assert any("seed ledger" in p for p in arms.validate_variant("x", parent, dropped_seeds))
    early_land = mutate(144, lambda row: row.__setitem__("market", [["BUY_LAND"]] + (row.get("market") or [])))
    assert any("BUY_LAND moved earlier" in p for p in arms.validate_variant("x", parent, early_land))
    bad_follow = mutate(250, lambda row: row["hands"].__setitem__(0, ["PLACE", "MELON", 3]))
    assert any("follow-through" in p for p in arms.validate_variant("x", parent, bad_follow))


def test_second_window_mode_opens_only_the_declared_band():
    parent = arms.base_tapes()
    tapes = copy.deepcopy(parent)
    row = tapes[0][266]
    orders = [list(o) for o in (row.get("market") or []) if o]
    assert any(o[0] == "BUY_PRODUCT" and o[1] == "WHEAT" for o in orders)
    row["market"] = [["BUY_PRODUCT", "WHEAT", 9] if o[:2] == ["BUY_PRODUCT", "WHEAT"] else o
                     for o in orders]
    assert any("outside the declared window" in p for p in arms.validate_variant("x", parent, tapes))
    assert not [p for p in arms.validate_variant("x", parent, tapes, window=(240, 647))
                if "outside the declared window" in p]


def test_selector_compiler_keeps_shipped_routing_outside_its_table(tmp_path):
    import method_suite_learn as learn
    folder = learn.build_selector_package(str(tmp_path / "sel"), {"wheat-up": 1},
                                          {"PIZZA_SHOP,SMOOTHIE_SHOP|poor": "wheat-up"})
    spec = importlib.util.spec_from_file_location("sel_under_test", os.path.join(folder, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def obs(shops, money):
        return {"step": 144, "player": 0, "farms": [{"money": money, "farmer": [0, 0], "hands": [],
                "tiles": [], "quadrants": []}] * 2, "private": {"inventories": [{}], "shed": {}},
                "market": {"prices": {}}, "town": {"unlocked_shops": shops}}
    assert module._ms_select_plan(obs(["BAKERY", "YARN_STORE"], 500)) == 3      # shipped route untouched
    assert module._ms_select_plan({}) == 0                                       # broken observation falls back
    assert module.agent(obs(["BAKERY", "YARN_STORE"], 500), {}) is not None      # package plays a real action


def test_jitter_generator_is_deterministic_and_validator_clean():
    import method_suite_jitter as jitter
    first = jitter.register_jitter_arms()
    second = jitter.register_jitter_arms()
    parent = arms.base_tapes()
    assert list(first) == list(second)
    for name, (apply, _class) in first.items():
        import copy as _copy
        tapes = _copy.deepcopy(parent)
        apply(tapes[0], {"steps": set()})
        assert not arms.validate_variant(name, parent, tapes)
