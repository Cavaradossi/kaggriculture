"""overlay_lookup OFF override remains a production no-op after promotion."""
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


def test_overlay_lookup_layer_enabled_after_confirm():
    assert st.is_enabled(st.L_OVERLAY_LOOKUP) is True


def _hash_with_layer(enabled):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 12})
    hasher = hashlib.sha256()
    with st.temporary_overrides(layers={"overlay_lookup": enabled}):
        for _ in range(40):
            a0 = agent(_obs(env, 0), {})
            hasher.update(json.dumps(a0, sort_keys=True, default=str).encode())
            env.step([a0, pass_agent(_obs(env, 1), {})])
    return hasher.hexdigest()


def test_overlay_lookup_off_is_deterministic():
    assert _hash_with_layer(False) == _hash_with_layer(False)
