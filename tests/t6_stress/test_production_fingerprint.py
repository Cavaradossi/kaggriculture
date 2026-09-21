"""Current production-only behavior canary for the pinned engine.

Production is root ``main.py`` (shop-router-0909). This is deliberately
separate from mechanism and OFF-path tests. Update it only for an audited
production behavior change or engine milestone; it must not be used to
prove that a subsystem such as the degrade ladder is correct.
"""
import main as production_main
import pytest
from kaggle_environments import make


pytestmark = pytest.mark.release

PRODUCTION_SEED0_REWARD_1_32_7 = 195736.0
PRODUCTION_SEED1_REWARD_1_32_7 = 149098.0


def test_current_production_seed0_fingerprint():
    env = make("kaggriculture", configuration={"seed": 0})
    env.run([production_main.agent, "pass"])
    assert env.state[0].reward == PRODUCTION_SEED0_REWARD_1_32_7


def test_current_production_seed1_fingerprint():
    env = make("kaggriculture", configuration={"seed": 1})
    env.run([production_main.agent, "pass"])
    assert env.state[0].reward == PRODUCTION_SEED1_REWARD_1_32_7
