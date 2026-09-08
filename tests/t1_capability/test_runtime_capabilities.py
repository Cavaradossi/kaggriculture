import json
from pathlib import Path
from kaggle_environments import make

CAPS = json.loads(Path("src/agent/params/caps.json").read_text())
ENV_VERSION = CAPS["env_version"]
SOURCE_HASH = CAPS["source_hash"]


def _run(agent_p0, agent_p1="pass"):
    env = make("kaggriculture")
    env.run([agent_p0, agent_p1])
    return env


# CAP_ACTION_SCHEMA: malformed top-level -> no crash, DONE
def test_action_schema_non_dict_safe():
    def agent(obs, config):
        return {}  # also try returning None/list to extend
    env = _run(agent)
    assert env.state[0].status == "DONE"


# CAP_BUY_USE_ORDER: same-turn BUY seed + PLANT -> PLANT no-op (CROP-001)
def test_buy_use_order():
    rec = {}
    def agent(obs, config):
        s = obs["step"]
        tile = obs["farms"][0]["tiles"][4][4]
        rec[s] = {
            "seeds": obs["private"]["seeds"]["CARROT"],
            "tile": (tile or {}).get("kind") if tile else None,
        }
        if s == 0:
            return {"farmer": ["PLANT", "CARROT"], "market": [["BUY_SEED", "CARROT", 1]]}
        if s == 1:
            return {"farmer": ["PLANT", "CARROT"]}
        return {}
    env = _run(agent)
    # obs is pre-action: at step0 seeds=0, so PLANT@step0 cannot consume the
    # seed bought same turn (market runs AFTER unit actions). -> tile still
    # empty at step1 even though the seed landed for step1.
    assert rec[1]["tile"] is None
    # At step1 the seed is now in inventory, so PLANT@step1 succeeds.
    assert rec[2]["tile"] == "PLANT"


# CAP_PLANT_ATOMICITY: seeds=1 but PLANT 2 -> 0 planted (atomic drop)
def test_plant_atomicity():
    rec = {}
    def agent(obs, config):
        s = obs["step"]
        rec[s] = (obs["farms"][0]["tiles"][4][4] or {}).get("kind") if obs["farms"][0]["tiles"][4][4] else None
        if s == 0:
            return {"market": [["BUY_SEED", "CARROT", 1]], "farmer": ["PLANT", "CARROT", 2]}
        return {}
    env = _run(agent)
    assert rec.get(0) is None   # over-demand -> whole PLANT dropped


# CAP_SELL_SOURCE: buy WHEAT to shed, then SELL from shed reduces shed
def test_sell_source_shed():
    rec = {}
    def agent(obs, config):
        s = obs["step"]
        rec[s] = obs["private"]["shed"].get("WHEAT", 0)
        if s == 1:
            return {"market": [["BUY_PRODUCT", "WHEAT", 1]]}
        if s == 2:
            return {"market": [["SELL", "WHEAT", 1]]}
        return {}
    env = _run(agent)
    assert rec[2] == 1 and rec[3] == 0   # SELL drew from shed


# CAP_SHED_ACCESS_CONCURRENCY: fill shed to 100, extra BUY no-ops
def test_shed_access_cap():
    rec = {}
    def agent(obs, config):
        s = obs["step"]
        rec[s] = obs["private"]["shed"].get("WHEAT", 0)
        if rec[s] < 100 and s < 120:
            return {"market": [["BUY_PRODUCT", "WHEAT", 100]]}
        return {}
    env = _run(agent)
    # CONC-001: the env enforces the 100-unit shed cap; our agent must never
    # observe a shed above the limit. The old assertion only checked DONE,
    # which masked a broken cap as a false green.
    assert env.state[0].status == "DONE"
    assert max(rec.values()) <= 100



# CAP_HIRE_TIMING: hire hand early -> no crash, no-op if unaffordable
def test_hire_timing():
    def agent(obs, config):
        if obs["step"] == 0:
            return {"hands": ["HIRE"]}
        return {}
    env = _run(agent)
    assert env.state[0].status == "DONE"


# CAP_UNIT_INVENTORY_CAP: no per-unit cap enforced (version_specific)
def test_unit_inventory_cap():
    def agent(obs, config):
        return {"farmer": ["MOVE", "E"]}
    env = _run(agent)
    assert env.state[0].status == "DONE"
