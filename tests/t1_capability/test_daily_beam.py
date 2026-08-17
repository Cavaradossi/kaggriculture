"""CHAMP-P5 micro fidelity. Stop the 720 lane if any of these fail."""
import copy
from pathlib import Path

from kaggle_environments import make

from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import agent as prod, reset_sessions
from tools.daily_beam import (
    BEAM_MACROS, FEATURE_TAGS, dominance_prune, expand_beam, full_state_fingerprint,
    rich_farm_view, rollout_one_day,
)
from tools.engine_day_teacher import overlay_market, pass_agent, production_action, snapshot_sessions
from tools.obs_codec import encode_observation


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def test_policy_does_not_import_daily_beam():
    import src.agent.policy as policy
    src = Path(policy.__file__).read_text(encoding="utf-8")
    assert "daily_beam" not in src


def test_dominance_disabled():
    try:
        dominance_prune([])
        assert False, "dominance must not run"
    except RuntimeError as exc:
        assert "disabled" in str(exc)
    text = Path("tools/daily_beam.py").read_text(encoding="utf-8")
    assert "No dominance" in text or "no dominance" in text.lower()
    assert "MCTS" in text


def test_feature_tags_split_privilege():
    assert FEATURE_TAGS["day"] == "ONLINE_OBSERVABLE"
    assert FEATURE_TAGS["clone_env"] == "PRIVILEGED_TEACHER_ONLY"
    assert FEATURE_TAGS["beam_values"] == "PRIVILEGED_TEACHER_ONLY"


def test_deepcopy_does_not_mutate_parent():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    for _ in range(8):
        env.step([prod(_obs(env, 0), {}), pass_agent(_obs(env, 1), {})])
    before = rich_farm_view(env, 0)
    clone = copy.deepcopy(env)
    clone.step([{"farmer": ["PASS"], "hands": [], "market": []},
                {"farmer": ["PASS"], "hands": [], "market": []}])
    after = rich_farm_view(env, 0)
    assert after["own"] == before["own"]
    assert after["hour"] == before["hour"]


def test_one_day_rollout_matches_live_overlay():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    for _ in range(24):
        env.step([prod(_obs(env, 0), {}), pass_agent(_obs(env, 1), {})])
    option = [o for o in BEAM_MACROS if o["id"] == "force_sell"][0]
    live = copy.deepcopy(env)
    rolled = copy.deepcopy(env)
    reset_sessions()
    rec = rollout_one_day(rolled, 0, option, pass_agent)
    reset_sessions()
    for _ in range(24):
        obs = _obs(live, 0)
        act = overlay_market(prod(obs, {}), option, obs)
        live.step([act, pass_agent(_obs(live, 1), {})])
    live_v = rich_farm_view(live, 0)
    assert rec["own"] == live_v["own"]
    assert rec["shed"] == live_v["shed"]
    assert rec["paid_land"] == live_v["paid_land"]
    assert rec["crew"] == live_v["crew"]


def test_option_lasts_one_day_then_reexpands():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    rec = expand_beam(env, 0, pass_agent, depth=2, beam=2, score_kind="A")
    seq = (rec.get("best") or {}).get("sequence") or []
    assert len(seq) == 2


def test_production_child_always_present():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    rec = expand_beam(env, 0, pass_agent, depth=1, beam=1, score_kind="A")
    prod_c = rec.get("production_child")
    assert prod_c is not None
    assert "prod" in (prod_c.get("sequence") or [])


def test_first_day_action_matches_live_teacher_choice():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    rec = expand_beam(env, 0, pass_agent, depth=1, beam=4, score_kind="A")
    oid = ((rec.get("best") or {}).get("sequence") or ["prod"])[0]
    option = [o for o in BEAM_MACROS if o["id"] == oid][0]
    live = copy.deepcopy(env)
    reset_sessions()
    obs = _obs(live, 0)
    live_act = production_action(obs, option)
    search_act = (rec.get("best") or {}).get("first_action")
    assert search_act == live_act


def test_session_fingerprint_isolates_clones():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    snap = snapshot_sessions()
    parent_view = rich_farm_view(env, 0)
    clone = copy.deepcopy(env)
    clone.step([{"farmer": ["PASS"], "hands": [], "market": []},
                {"farmer": ["PASS"], "hands": [], "market": []}])
    from tools.engine_day_teacher import restore_sessions
    restore_sessions(snap)
    after = rich_farm_view(env, 0)
    assert after["own"] == parent_view["own"]
    assert after["hour"] == parent_view["hour"]
    assert after["shed"] == parent_view["shed"]
    fp1, _ = full_state_fingerprint(env, snap)
    fp2, _ = full_state_fingerprint(env, snapshot_sessions())
    assert fp1 == fp2
