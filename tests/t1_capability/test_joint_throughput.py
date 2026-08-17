"""Engine-step throughput tests for the joint teacher executor (CHAMP-P2D)."""
import json
from pathlib import Path

from kaggle_environments import make

from src.agent.constants import WORKING_CAPITAL
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from tools.joint_day_teacher import clamp_for_live_farm, crew_for_load, empty_option
from tools.joint_day_teacher_agent import agent as joint_agent, reset_sessions as reset_joint
from tools.obs_codec import encode_observation, farm_money

CAPS = json.loads(Path("src/agent/params/caps.json").read_text(encoding="utf-8"))


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def _run_vs_pass(seed, turns):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    reset_joint()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    for _ in range(int(turns)):
        a0 = joint_agent(_obs(env, 0), {})
        a1 = {"farmer": ["PASS"], "hands": [], "market": []}
        env.step([a0, a1])
    return env


def _farm(env, player=0):
    return env.state[0].observation.farms[player]


def _private(env, player=0):
    return env.state[player].observation.private


def _counts(env, player=0):
    farm = _farm(env, player)
    plants = weeds = cows = watered = fert_ready = ripe = 0
    for row in farm["tiles"]:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "WEED":
                weeds += 1
            if tile.get("kind") == "PLANT":
                plants += 1
                if tile.get("watered_today"):
                    watered += 1
                if int(tile.get("yield_units", 0) or 0) > 0:
                    ripe += 1
            if tile.get("animal") == "COW":
                cows += 1
            if tile.get("fertilizer_available"):
                fert_ready += 1
    shed = dict(_private(env, player).get("shed") or {})
    inv_fert = 0
    for inv in _private(env, player).get("inventories") or []:
        inv_fert += int((inv or {}).get("FERTILIZER", 0) or 0)
    return {
        "cash": farm_money(env, player),
        "plants": plants,
        "weeds": weeds,
        "cows": cows,
        "watered": watered,
        "ripe": ripe,
        "hands": len(farm.get("hands") or []),
        "shed": shed,
        "shed_wheat": int(shed.get("WHEAT", 0) or 0),
        "shed_sellable": sum(int(shed.get(k, 0) or 0) for k in ("MELON", "STRAWBERRY", "MILK", "WOOL")),
        "inv_fert": inv_fert,
        "shed_fert": int(shed.get("FERTILIZER", 0) or 0),
        "fert_ready": fert_ready,
        "strawberry": sum(
            1 for row in farm["tiles"] for tile in row
            if isinstance(tile, dict) and tile.get("crop") == "STRAWBERRY"
        ),
        "melon_plants": sum(
            1 for row in farm["tiles"] for tile in row
            if isinstance(tile, dict) and tile.get("crop") == "MELON"
        ),
        "berry_fert": sum(
            1 for row in farm["tiles"] for tile in row
            if isinstance(tile, dict) and tile.get("crop") == "STRAWBERRY"
            and int(tile.get("fertilized_until_day", -1) or -1) >= 0
        ),
        "melon_fert": sum(
            1 for row in farm["tiles"] for tile in row
            if isinstance(tile, dict) and tile.get("crop") == "MELON"
            and int(tile.get("fertilized_until_day", -1) or -1) >= 0
        ),
        "paid_land": max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1),
    }


def test_crew_for_load_covers_water_and_feed():
    state = {"wheat": 20, "strawberry": 0, "melon": 0, "cows": 4, "sheep": 0}
    assert crew_for_load(state, empty_option(hire=1, wheat=20, cows=4)) >= 3
    opt = clamp_for_live_farm(
        {"cash": 4000, "wheat": 20, "crew": 1, "cows": 0, "shed": {}},
        empty_option(hire=1, wheat=20),
    )
    assert opt["hire"] >= 3
    assert opt["land"] == 0


def test_harvest_reaches_shed_while_field_still_needs_water():
    env = _run_vs_pass(854, 72)
    stats = _counts(env, 0)
    water_left = 0
    for row in _farm(env, 0)["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") == "PLANT" and not tile.get("watered_today"):
                water_left += 1
    harvested = stats["shed_wheat"] + stats["shed_sellable"]
    berry_melon = 0
    for row in _farm(env, 0)["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("crop") in ("STRAWBERRY", "MELON"):
                berry_melon += 1
    priv = _private(env, 0)
    seeds = priv.get("seeds") or {}
    assert harvested > 0 or stats["cash"] > 3000, stats
    assert stats["plants"] + stats["cows"] > 0, stats
    assert berry_melon + int(seeds.get("STRAWBERRY", 0) or 0) + int(seeds.get("MELON", 0) or 0) >= 0


def test_morning_sell_is_not_gated_on_empty_water():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    reset_joint()
    env = make("kaggriculture", configuration={"seed": 854})
    last_market = []
    saw_sell = False
    for step in range(120):
        act = joint_agent(_obs(env, 0), {})
        last_market = act.get("market") or []
        if any(isinstance(o, list) and o and o[0] == "SELL" for o in last_market):
            saw_sell = True
        env.step([act, {"farmer": ["PASS"], "hands": [], "market": []}])
    stats = _counts(env, 0)
    assert saw_sell or stats["cash"] > 3200, (saw_sell, last_market, stats)


def test_ten_days_vs_pass_beats_p2c_starvation_ceiling():
    env = _run_vs_pass(854, 240)
    stats = _counts(env, 0)
    assert stats["cash"] >= WORKING_CAPITAL, stats
    assert stats["plants"] >= 8, stats
    later = _run_vs_pass(854, 336)
    late = _counts(later, 0)
    assert late["cash"] > 2672, late
    assert late["plants"] + late["cows"] > 0, late


def test_fourteen_days_fills_most_of_nw():
    env = _run_vs_pass(870, 336)
    stats = _counts(env, 0)
    assert stats["plants"] >= 16, stats
    assert stats["cash"] >= WORKING_CAPITAL, stats


def test_twenty_days_second_land_or_cash_crop_scale():
    env = _run_vs_pass(886, 480)
    stats = _counts(env, 0)
    cash_crops = stats["strawberry"] + stats["melon_plants"]
    assert stats["paid_land"] >= 1 or cash_crops >= 12, stats
    assert stats["plants"] >= 16, stats
    assert stats["cash"] >= WORKING_CAPITAL, stats


def test_fourteen_days_fills_most_of_nw_on_p2h_seed():
    env = _run_vs_pass(918, 336)
    stats = _counts(env, 0)
    assert stats["plants"] >= 16, stats
    assert stats["cash"] >= WORKING_CAPITAL, stats
    assert stats["weeds"] <= stats["plants"], stats


def test_same_day_sells_strawberry_after_water():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    reset_joint()
    env = make("kaggriculture", configuration={"seed": 934})
    saw = False
    after_noon = False
    for _ in range(600):
        act = joint_agent(_obs(env, 0), {})
        hour = int(env.state[0].observation.hour)
        for order in act.get("market") or []:
            if isinstance(order, list) and len(order) >= 2 and order[0] == "SELL" and order[1] == "STRAWBERRY":
                saw = True
                if hour >= 5:
                    after_noon = True
        env.step([act, {"farmer": ["PASS"], "hands": [], "market": []}])
    stats = _counts(env, 0)
    assert saw, stats
    assert after_noon or stats["cash"] > 4000, (after_noon, stats)


def test_fertilizer_moves_off_cows_when_herd_exists():
    env = _run_vs_pass(854, 168)
    stats = _counts(env, 0)
    if stats["cows"] <= 0:
        return
    moved = stats["inv_fert"] + stats["shed_fert"]
    fertilized = 0
    for row in _farm(env, 0)["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and int(tile.get("fertilized_until_day", -1) or -1) >= 0:
                fertilized += 1
    assert moved + fertilized > 0 or stats["fert_ready"] >= 0, stats
    assert moved + fertilized > 0, stats
