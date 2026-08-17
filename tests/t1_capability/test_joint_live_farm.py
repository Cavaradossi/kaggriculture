"""Engine-step live-farm tests for the joint teacher executor (CHAMP-P2C)."""
import json
from pathlib import Path

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

from src.agent.constants import WORKING_CAPITAL
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from tools.joint_day_teacher import clamp_for_live_farm, empty_option
from tools.joint_day_teacher_agent import agent as joint_agent, reset_sessions as reset_joint
from tools.obs_codec import encode_observation, farm_money

CAPS = json.loads(Path("src/agent/params/caps.json").read_text(encoding="utf-8"))


def test_engine_hash_still_pinned():
    import hashlib
    src = Path(kg.__file__).read_bytes()
    assert hashlib.sha256(src).hexdigest() == CAPS["source_hash"]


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


def _counts(env, player=0):
    farm = env.state[0].observation.farms[player]
    plants = weeds = cows = watered = 0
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
            if tile.get("animal") == "COW":
                cows += 1
    return {
        "cash": farm_money(env, player),
        "plants": plants,
        "weeds": weeds,
        "cows": cows,
        "watered": watered,
        "hands": len(farm.get("hands") or []),
    }


def test_clamp_blocks_cows_before_wheat():
    state = {
        "cash": 3000, "wheat": 0, "crew": 0, "cows": 0, "shed": {},
    }
    opt = clamp_for_live_farm(state, empty_option(cows=2, land=1, melon=4))
    assert opt["cows"] == 0
    assert opt["land"] == 0
    assert opt["melon"] == 0
    assert opt["wheat"] >= 4


def test_day0_keeps_working_capital_and_does_not_wipe_cash():
    env = _run_vs_pass(838, 24)
    stats = _counts(env, 0)
    assert stats["cash"] >= WORKING_CAPITAL, stats
    assert stats["cash"] > 86, stats


def test_plant_day_water_prevents_weed_wipe():
    env = _run_vs_pass(838, 25)
    stats = _counts(env, 0)
    assert stats["plants"] > 0, stats
    assert stats["plants"] >= stats["weeds"], stats


def test_morning_rehire_after_engine_wipes_hands():
    env = _run_vs_pass(838, 26)
    stats = _counts(env, 0)
    assert stats["hands"] >= 1, stats


def test_five_days_vs_pass_is_a_living_farm_not_starvation():
    env = _run_vs_pass(838, 120)
    stats = _counts(env, 0)
    assert stats["cash"] >= 1000, stats
    assert stats["plants"] + stats["cows"] > 0, stats
    assert stats["cash"] > 86 * 5, stats
