from kaggle_environments import make

from src.agent.policy import agent
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from tests.fixtures.replay_opponents import load_pool, replay_agent


def test_replay_pool_is_complete_hash_pinned_and_runnable():
    pool = load_pool()
    assert pool["schema_version"] == 1
    assert len(pool["episodes"]) == 6
    for episode in pool["episodes"]:
        assert episode["statuses"] == ["DONE", "DONE"]
        assert min(episode["rewards"]) >= 60000
        assert len(episode["actions"]) == 719
        assert len(episode["action_sha256"]) == 64

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    episode = pool["episodes"][0]
    env = make("kaggriculture", configuration={"seed": episode["seed"]})
    env.run([agent, replay_agent(episode["episode_id"], 1)])
    assert [s.status for s in env.state] == ["DONE", "DONE"]
