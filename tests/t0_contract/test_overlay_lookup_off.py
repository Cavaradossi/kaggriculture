"""overlay_lookup default OFF is a production no-op."""
import hashlib
import json

from kaggle_environments import make

from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import agent, reset_sessions
from src.agent import strategy as st
from tools.engine_day_teacher import pass_agent
from tools.obs_codec import encode_observation


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def test_overlay_lookup_layer_defaults_off():
    assert st.is_enabled(st.L_OVERLAY_LOOKUP) is False


def test_overlay_lookup_off_matches_unpatched_hash():
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    hasher = hashlib.sha256()
    for _ in range(40):
        a0 = agent(_obs(env, 0), {})
        hasher.update(json.dumps(a0, sort_keys=True, default=str).encode())
        env.step([a0, pass_agent(_obs(env, 1), {})])
    off_hash = hasher.hexdigest()
    reset_sessions()
    env2 = make("kaggriculture", configuration={"seed": 12})
    hasher2 = hashlib.sha256()
    with st.temporary_overrides(layers={"overlay_lookup": False}):
        for _ in range(40):
            a0 = agent(_obs(env2, 0), {})
            hasher2.update(json.dumps(a0, sort_keys=True, default=str).encode())
            env2.step([a0, pass_agent(_obs(env2, 1), {})])
    assert hasher2.hexdigest() == off_hash
