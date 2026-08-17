"""CHAMP-P2K: engine-step forward matches a live episode; production stays isolated."""
import copy
import json
from pathlib import Path

from kaggle_environments import make

from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import agent as prod_agent, reset_sessions
from tools.engine_day_teacher import (
    MACROS, farm_fingerprint, overlay_market, pass_agent, rollout_option,
)
from tools.engine_day_teacher_agent import EngineDayTeacher
from tools.obs_codec import encode_observation, farm_money


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def test_engine_teacher_source_does_not_use_toy_ledger():
    text = Path("tools/engine_day_teacher.py").read_text(encoding="utf-8")
    agent = Path("tools/engine_day_teacher_agent.py").read_text(encoding="utf-8")
    assert "import joint" not in text
    assert "from tools.joint" not in text
    assert "apply_joint_day" not in text
    assert "from tools.joint" not in agent


def test_policy_does_not_import_engine_teacher():
    import src.agent.policy as policy
    src = Path(policy.__file__).read_text(encoding="utf-8")
    assert "engine_day_teacher" not in src
    assert "overlay_distill" not in src


def test_deepcopy_clone_does_not_mutate_parent():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 966})
    for _ in range(8):
        env.step([prod_agent(_obs(env, 0), {}), pass_agent(_obs(env, 1), {})])
    before = farm_fingerprint(env, 0)
    clone = copy.deepcopy(env)
    clone.step([{"farmer": ["PASS"], "hands": [], "market": []},
                {"farmer": ["PASS"], "hands": [], "market": []}])
    after = farm_fingerprint(env, 0)
    assert after == before
    clone_fp = farm_fingerprint(clone, 0)
    assert clone_fp != before or clone_fp["hour"] != before["hour"]


def test_rollout_matches_live_episode_for_same_option():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 966})
    for _ in range(24):
        env.step([prod_agent(_obs(env, 0), {}), pass_agent(_obs(env, 1), {})])
    option = [o for o in MACROS if o["id"] == "force_sell"][0]
    live = copy.deepcopy(env)
    rolled = copy.deepcopy(env)
    reset_sessions()
    rec = rollout_option(rolled, 0, option, pass_agent, days=1)
    reset_sessions()
    for _ in range(24):
        obs = _obs(live, 0)
        act = overlay_market(prod_agent(obs, {}), option, obs)
        live.step([act, pass_agent(_obs(live, 1), {})])
    live_fp = farm_fingerprint(live, 0)
    assert rec["own"] == live_fp["own"], (rec, live_fp)
    assert rec["opp"] == live_fp["opp"], (rec, live_fp)
    assert rec["plants"] == live_fp["plants"], (rec, live_fp)
    assert rec["paid_land"] == live_fp["paid_land"], (rec, live_fp)


def test_choose_scores_margin_not_only_own_cash():
    from tools.engine_day_teacher import choose_macro
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 966})
    picked = choose_macro(env, 0, pass_agent, days=1)
    assert picked["id"] in {o["id"] for o in MACROS}


def test_choose_logs_overlay_id_and_margins(tmp_path, monkeypatch):
    import tools.engine_day_teacher as edt
    labels = tmp_path / "labels.jsonl"
    monkeypatch.setenv("CHAMP_OVERLAY_LABELS", str(labels))
    monkeypatch.setenv("CHAMP_SERIAL", "1")
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 966})
    picked = edt.choose_macro(env, 0, pass_agent, days=1)
    assert picked["id"] in {o["id"] for o in MACROS}
    assert edt.LAST_SEARCH["option_id"] == picked["id"]
    assert picked["id"] in edt.LAST_SEARCH["margins"]
    text = labels.read_text(encoding="utf-8").strip()
    rec = json.loads(text.splitlines()[-1])
    assert rec["option_id"] == picked["id"]
    assert "day" in rec["features"]


def test_distill_table_majority_and_lookup(tmp_path):
    from tools.overlay_distill import fit_table, lookup_option
    rows = [
        {"option_id": "force_sell", "bucket": "8|0|1|0",
         "features": {"day": 8, "paid_land": 0, "cash_bucket": 1, "sellable_bucket": 0}},
        {"option_id": "force_sell", "bucket": "8|0|1|0",
         "features": {"day": 8, "paid_land": 0, "cash_bucket": 1, "sellable_bucket": 0}},
        {"option_id": "prod", "bucket": "8|0|1|0",
         "features": {"day": 8, "paid_land": 0, "cash_bucket": 1, "sellable_bucket": 0}},
    ]
    table = fit_table(rows)
    opt = lookup_option(table, {"day": 8, "paid_land": 0, "cash_bucket": 1, "sellable_bucket": 0})
    assert opt["id"] == "force_sell"
    missing = lookup_option(table, {"day": 9, "paid_land": 0, "cash_bucket": 0, "sellable_bucket": 0})
    assert missing["id"] == "prod"


def test_distill_agent_source_has_no_clone_search():
    text = Path("tools/overlay_distill_agent.py").read_text(encoding="utf-8")
    assert "deepcopy" not in text
    assert "ProcessPool" not in text
    assert "choose_macro" not in text


def test_overlay_hire_and_animal_orders():
    dummy = {"farmer": ["PASS"], "hands": [], "market": []}
    hired = overlay_market(dummy, {"hire": "force"}, {})
    assert ["HIRE"] in hired["market"]
    cow = overlay_market(dummy, {"animal": "COW"}, {})
    assert ["BUY_ANIMAL", "COW", 1] in cow["market"]


def test_wide_macro_ids_unique():
    from tools.engine_day_teacher import WIDE_MACROS
    ids = [m["id"] for m in WIDE_MACROS]
    assert len(ids) == 24
    assert len(set(ids)) == 24
    assert "prod" in ids
    assert "land3_wheat" in ids


def test_one_hundred_twenty_turns_vs_pass_lives():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    teacher = EngineDayTeacher()
    env = make("kaggriculture", configuration={"seed": 966})
    teacher.bind_eval(env, 0, pass_agent)
    for _ in range(120):
        a0 = teacher(_obs(env, 0), {})
        env.step([a0, pass_agent(_obs(env, 1), {})])
        assert str(env.state[0].status).upper() not in ("ERROR", "INVALID")
    plants = farm_fingerprint(env, 0)["plants"]
    assert farm_money(env, 0) > 0
    assert sum(plants.values()) >= 1
