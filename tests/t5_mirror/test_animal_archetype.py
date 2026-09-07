import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pytest
import hashlib
import json
from kaggle_environments import make
from main import agent
from src.agent.contracts import RunMode, set_run_mode
from src.agent.archetypes import FERTILIZER_BOOTSTRAP
from src.agent.opening_book import _DAY0, opening_action
from src.agent.planner_day import _animal_target, decide
from src.agent.state_parser import GameState
from tests.fixtures.frozen_top_opening import (
    agent as frozen_top_opening,
    perturbed_agent,
)


def _run(opp, seed=0):
    set_run_mode(RunMode.LOCAL_DEV)
    env = make("kaggriculture", configuration={"seed": seed})
    env.run([agent, opp])
    return [s.status for s in env.state], env.state[0].reward


@pytest.fixture
def enable_animals(monkeypatch):
    """Pin the competitive transient animal archetype for this test module."""
    monkeypatch.setattr(
        "src.agent.planner_day._load_animal_cfg",
        lambda: {"enable": True, "archetype": FERTILIZER_BOOTSTRAP["name"]},
    )


def test_e2e003_exact_mirror(enable_animals):
    status, reward = _run(agent)
    assert status == ["DONE", "DONE"]          # no self-destruct on exact mirror
    assert reward > 3000


def test_e2e004_param_perturb(enable_animals):
    status, _ = _run(perturbed_agent, seed=7)
    assert status == ["DONE", "DONE"]


def test_frozen_top_opening_opponent(enable_animals):
    status, _ = _run(frozen_top_opening, seed=7)
    assert status == ["DONE", "DONE"]


def test_e2e005_opponent_extreme(enable_animals):
    status, _ = _run("random")                # extreme opponent
    assert status == ["DONE", "DONE"]


def test_fertilizer_bootstrap_runnable_and_profitable(enable_animals):
    status, reward = _run("pass")
    assert status == ["DONE", "DONE"]
    assert reward > 5000


@pytest.mark.archive
def test_fertilizer_bootstrap_keeps_all_animals_alive_after_financing_day(enable_animals):
    set_run_mode(RunMode.LOCAL_DEV)
    from src.agent import strategy
    env = make("kaggriculture", configuration={"seed": 0})
    with strategy.temporary_overrides(layers={"opening_book": True}):
        env.run([agent, "pass"])
    day3 = env.steps[72][0].observation
    animals = [tile.get("animal") for row in day3.farms[0].tiles
               for tile in row if isinstance(tile, dict) and tile.get("animal")]
    assert sorted(animals) == ["COW", "SHEEP", "SHEEP", "SHEEP", "SHEEP"]


def test_fertilizer_bootstrap_is_exact_public_replay_prefix():
    assert len(_DAY0) == 49
    payload = json.dumps(list(_DAY0), sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(payload.encode()).hexdigest() == (
        "398956f2a9242ed0358568e4e51ba88d4b6c59a9b1c49566c35f79d2bb3f9baa"
    )
    assert FERTILIZER_BOOTSTRAP["day1_fertilizer"] == 5


def test_fertilizer_bootstrap_plan_uses_its_real_primary_species(enable_animals):
    with open("tests/fixtures/server_obs_step0.json") as source:
        observation = json.load(source)["observation"]
    plan = decide(GameState(observation))
    assert plan["animal_species"] == "COW"
    assert plan["animal_mix"] == {"COW": 1, "SHEEP": 4}


def test_opening_book_override_isolated_and_default_disabled(enable_animals):
    state = GameState(json.load(open("tests/fixtures/server_obs_step0.json"))["observation"])
    default_plan = decide(state)
    assert default_plan["opening_book"] is None
    from src.agent import strategy
    with strategy.temporary_overrides(layers={"opening_book": True}):
        enabled_plan = decide(state)
    assert enabled_plan["opening_book"] == FERTILIZER_BOOTSTRAP["opening_book"]
    assert enabled_plan["opening_book_max_step"] == 49
    assert default_plan["plant_caps"] == enabled_plan["plant_caps"]
    assert default_plan["buy_land_target"] == enabled_plan["buy_land_target"]
    with strategy.temporary_overrides(
            layers={"opening_book": True},
            params_by_layer={"opening_book": {"max_step": 24}}):
        prefix_plan = decide(state)
    assert prefix_plan["opening_book"] == FERTILIZER_BOOTSTRAP["opening_book"]
    assert prefix_plan["opening_book_max_step"] == 24


def test_opening_book_max_step_cuts_the_static_prefix():
    class State:
        step = 23

    assert opening_action(State(), {"opening_book": True,
                                    "opening_book_max_step": 24}) is not None
    State.step = 24
    assert opening_action(State(), {"opening_book": True,
                                    "opening_book_max_step": 24}) is None


def test_terminal_day_does_not_buy_worthless_hands(enable_animals):
    with open("tests/fixtures/server_obs_step0.json") as source:
        observation = json.load(source)["observation"]
    observation["day"] = 29
    observation["step"] = 29 * 24
    plan = decide(GameState(observation))
    assert plan["hire_count"] == 0


def test_terminal_crew_is_an_explicit_off_by_default_experiment(enable_animals):
    from src.agent import strategy
    with open("tests/fixtures/server_obs_step0.json") as source:
        observation = json.load(source)["observation"]
    observation["day"] = 29
    observation["step"] = 29 * 24
    with strategy.temporary_overrides(
            layers={"terminal_crew": True, "terminal_sweep": False},
            params_by_layer={"terminal_crew": {"hands": 4}}):
        plan = decide(GameState(observation))
    assert plan["hire_count"] == 4


def test_maintenance_fallback_is_explicit_and_freezes_shallow_commitments(enable_animals):
    from src.agent import strategy
    tiles = [[None] * 10 for _ in range(10)]
    tiles[0][0] = {
        "kind": "PLANT", "crop": "STRAWBERRY", "planted_day": 0,
        "yield_units": 0, "watered_today": False,
        "consecutive_unwatered": 1,
    }
    tiles[0][1] = {
        "kind": "PLANT", "crop": "STRAWBERRY", "planted_day": 0,
        "yield_units": 0, "watered_today": False,
        "consecutive_unwatered": 1,
    }
    tiles[0][2] = {
        "kind": "PLANT", "crop": "MELON", "planted_day": 0,
        "yield_units": 6, "watered_today": False,
        "consecutive_unwatered": 0,
    }
    state = GameState({
        "player": 0, "day": 10, "hour": 0, "step": 240,
        "farms": [{"money": 500, "tiles": tiles, "farmer": [4, 4],
                   "hands": [[5, 4]], "unlocked_quadrants": ["NW", "NE"]}],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}, {}]},
        "market": {"prices": {}}, "town": {"unlocked_shops": []},
    })

    default_plan = decide(state)
    assert default_plan["maintenance_fallback"] is False
    assert default_plan["plant_caps"]["STRAWBERRY"] > state.crop_count("STRAWBERRY")

    with strategy.temporary_overrides(
            params_by_layer={"staged_cap2": {"maintenance_fallback": True}}):
        fallback_plan = decide(state)
    assert fallback_plan["maintenance_fallback"] is True
    assert fallback_plan["plant_caps"]["STRAWBERRY"] == state.crop_count("STRAWBERRY")
    assert fallback_plan["plant_caps"]["MELON"] == state.crop_count("MELON")


def test_phase_policy_changes_only_sell_cadence_fields(enable_animals):
    from src.agent import strategy
    state = GameState(json.load(open("tests/fixtures/server_obs_step0.json"))["observation"])
    state.day = 13
    state.hour = 2
    state.step = state.day * 24 + state.hour

    base = decide(state)
    with strategy.temporary_overrides(layers={"phase_policy": True}):
        candidate = decide(state)

    changed = {key for key in candidate if candidate.get(key) != base.get(key)}
    assert changed == {"phase_policy", "phase_sell_slots", "phase_sell_cap"}
    assert candidate["phase_sell_slots"]["production"] == 4
    assert candidate["phase_sell_cap"]["production"] == 12


def test_macro_mix_changes_only_crop_mix_fields(enable_animals):
    from src.agent import strategy
    tiles = [[None] * 10 for _ in range(10)]
    for i in range(14):
        y, x = divmod(i, 10)
        tiles[y][x] = {
            "kind": "PASTURE", "animal": "COW", "yield_units": 0,
            "fed_today": True, "cared_today": True,
            "fertilizer_available": False, "consecutive_unfed": 0,
        }
    for i in range(14, 64):
        y, x = divmod(i, 10)
        tiles[y][x] = {
            "kind": "PLANT", "crop": "MELON", "planted_day": 0,
            "yield_units": 0, "watered_today": True,
            "consecutive_unwatered": 0,
        }
    state = GameState({
        "player": 0, "day": 13, "hour": 2, "step": 13 * 24 + 2,
        "farms": [{"money": 20000, "tiles": tiles, "farmer": [4, 4],
                   "hands": [[5, 4], [5, 5], [4, 5], [3, 4]],
                   "unlocked_quadrants": ["NW", "NE", "SW"]}],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}, {}, {}, {}, {}]},
        "market": {"prices": {}}, "town": {"unlocked_shops": []},
    })

    base = decide(state)
    with strategy.temporary_overrides(layers={"macro_mix": True}):
        candidate = decide(state)

    changed = {key for key in candidate if candidate.get(key) != base.get(key)}
    assert "macro_mix" in changed
    assert "macro_phase" in changed
    assert "plant_priority" in changed
    assert "seed_priority" in changed
    assert candidate["plant_priority"] == [
        "STRAWBERRY", "CARROT", "TOMATO", "WHEAT", "MELON"
    ]
    assert candidate["seed_priority"] == [
        "STRAWBERRY", "CARROT", "TOMATO", "WHEAT", "MELON"
    ]
    assert candidate["plant_caps"]["MELON"] <= base["plant_caps"]["MELON"]


@pytest.mark.archive
def test_market_commitment_guard_freezes_soft_shallow_crop_caps(enable_animals):
    from src.agent import strategy
    state = GameState(json.load(open("tests/fixtures/server_obs_step0.json"))["observation"])
    state.day = 13
    state.hour = 0
    state.step = state.day * 24
    state.market["prices"] = {"MELON": 120, "STRAWBERRY": 70}

    base = decide(state)
    with strategy.temporary_overrides(layers={"market_commitment_guard": True}):
        candidate = decide(state)

    assert base["market_commitment_guard"] is False
    assert candidate["market_commitment_guard"] is True
    assert candidate["market_commitment_guarded"] is True
    assert candidate["plant_caps"]["MELON"] == state.crop_count("MELON")
    assert candidate["plant_caps"]["STRAWBERRY"] == state.crop_count("STRAWBERRY")
    changed = {key for key in candidate if candidate.get(key) != base.get(key)}
    assert changed == {
        "plant_caps", "market_commitment_guard", "market_commitment_guarded",
    }


@pytest.mark.archive
def test_supply_aware_macro_freezes_melon_only_under_visible_pressure(enable_animals):
    from src.agent import strategy
    state = GameState(json.load(open("tests/fixtures/server_obs_step0.json"))["observation"])
    state.day = 10
    state.hour = 0
    state.step = state.day * 24
    state.market["prices"] = {"MELON": 250}
    opponent_tiles = [[None] * 10 for _ in range(10)]
    for i in range(4):
        y, x = divmod(i, 5)
        opponent_tiles[y][x] = {
            "kind": "PLANT", "crop": "MELON", "planted_day": 0,
            "yield_units": 6, "watered_today": True,
            "consecutive_unwatered": 0,
        }
    state.farms.append({
        "money": 3000, "tiles": opponent_tiles, "farmer": [4, 4],
        "hands": [], "unlocked_quadrants": ["NW"],
    })

    base = decide(state)
    with strategy.temporary_overrides(layers={strategy.L_SUPPLY_AWARE_MACRO: True}):
        candidate = decide(state)

    assert base["supply_aware_macro"] is False
    assert candidate["supply_aware_macro"] is True
    assert candidate["supply_aware_macro_triggered"] is True
    assert candidate["plant_caps"]["MELON"] == state.crop_count("MELON")
    changed = {key for key in candidate if candidate.get(key) != base.get(key)}
    assert changed == {
        "plant_caps", "supply_aware_macro", "supply_aware_macro_triggered",
    }


def test_pressure_exec_macro_requires_self_executable_melon_and_records_state(enable_animals):
    from src.agent import strategy
    state = GameState(json.load(open("tests/fixtures/server_obs_step0.json"))["observation"])
    state.day = 9
    state.hour = 18
    state.step = state.day * 24 + state.hour
    state.market["prices"] = {"MELON": 250}
    state.private["shed"] = {"MELON": 1}
    opponent_tiles = [[None] * 10 for _ in range(10)]
    for i in range(4):
        y, x = divmod(i, 5)
        opponent_tiles[y][x] = {
            "kind": "PLANT", "crop": "MELON", "planted_day": -1,
            "yield_units": 6, "watered_today": True,
            "consecutive_unwatered": 0,
        }
    state.farms.append({
        "money": 3000, "tiles": opponent_tiles, "farmer": [4, 4],
        "hands": [], "unlocked_quadrants": ["NW"],
    })

    with strategy.temporary_overrides(layers={strategy.L_PRESSURE_EXEC_MACRO: True}):
        candidate = decide(state)

    macro = candidate["pressure_exec_macro_state"]
    assert candidate["pressure_exec_macro"] is True
    assert macro["triggered"] is True
    assert macro["opponent_reachable"] == 24
    assert macro["self_executable"] == 1
    assert candidate["plant_caps"]["MELON"] == state.crop_count("MELON")


def test_pressure_exec_macro_does_not_trigger_without_self_executable_melon(enable_animals):
    from src.agent import strategy
    state = GameState(json.load(open("tests/fixtures/server_obs_step0.json"))["observation"])
    state.day = 9
    state.hour = 18
    state.step = state.day * 24 + state.hour
    state.market["prices"] = {"MELON": 250}
    state.private["shed"] = {}
    opponent_tiles = [[None] * 10 for _ in range(10)]
    for i in range(4):
        y, x = divmod(i, 5)
        opponent_tiles[y][x] = {
            "kind": "PLANT", "crop": "MELON", "planted_day": -1,
            "yield_units": 6, "watered_today": True,
            "consecutive_unwatered": 0,
        }
    state.farms.append({
        "money": 3000, "tiles": opponent_tiles, "farmer": [4, 4],
        "hands": [], "unlocked_quadrants": ["NW"],
    })

    with strategy.temporary_overrides(layers={strategy.L_PRESSURE_EXEC_MACRO: True}):
        candidate = decide(state)

    macro = candidate["pressure_exec_macro_state"]
    assert macro["triggered"] is False
    assert macro["opponent_reachable"] == 24
    assert macro["self_executable"] == 0


def test_backlog_crew_raises_only_day_level_crew_target(enable_animals):
    from src.agent import strategy
    tiles = [[None] * 10 for _ in range(10)]
    for i in range(20):
        y, x = divmod(i, 10)
        tiles[y][x] = {
            "kind": "PLANT", "crop": "WHEAT", "planted_day": 1,
            "yield_units": 0, "watered_today": False,
            "consecutive_unwatered": 1,
        }
    state = GameState({
        "player": 0, "day": 5, "hour": 0, "step": 5 * 24,
        "farms": [{"money": 20000, "tiles": tiles, "farmer": [4, 4],
                   "hands": [], "unlocked_quadrants": ["NW", "NE"]}],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
        "market": {"prices": {}}, "town": {"unlocked_shops": []},
    })

    base = decide(state)
    with strategy.temporary_overrides(layers={"backlog_crew": True}):
        candidate = decide(state)

    assert base["backlog_crew"] is False
    assert candidate["backlog_crew"] is True
    assert candidate["hire_count"] > base["hire_count"]
    assert candidate["max_planted"] > base["max_planted"]
    changed = {key for key in candidate if candidate.get(key) != base.get(key)}
    assert changed == {"hire_count", "max_planted", "backlog_crew"}


def test_animal_target_is_bounded_pending_a_conditional_fast_ramp():
    assert [_animal_target(day) for day in (0, 4, 5, 6, 7, 8, 10, 11, 29)] == [
        5, 7, 7, 8, 8, 9, 10, 10, 13,
    ]
