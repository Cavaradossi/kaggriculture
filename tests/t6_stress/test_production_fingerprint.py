"""Current production-only behavior canary for the pinned engine.

This is deliberately separate from mechanism and OFF-path tests. Update it only
for an audited production behavior change or engine milestone; it must not be
used to prove that a subsystem such as the degrade ladder is correct.
"""
import pytest

from tests.helpers_episode import seed0_reward


pytestmark = pytest.mark.release

PRODUCTION_SEED0_REWARD_1_32_7 = 151593.0


def test_current_production_seed0_fingerprint():
    assert seed0_reward() == PRODUCTION_SEED0_REWARD_1_32_7
