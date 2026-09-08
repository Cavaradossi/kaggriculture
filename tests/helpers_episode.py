from kaggle_environments import make

from src.agent import policy as main
from src.agent import strategy


def seed0_reward(overrides=None):
    return reward(0, overrides)


def reward(seed, overrides=None):
    env = make("kaggriculture", configuration={"seed": seed})
    if overrides:
        with strategy.temporary_overrides(**overrides):
            env.run([main.agent, "pass"])
    else:
        env.run([main.agent, "pass"])
    return env.state[0].reward
