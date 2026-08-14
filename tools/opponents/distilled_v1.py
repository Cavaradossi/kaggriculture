"""HEAD + wheat50/melon15 caps. Stand-in for submission 55498624 distilled-v1.

Does not import failed scheduler/capital commits. IsolatedFileAgent loads this
file in its own interpreter so it cannot leak into the candidate.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from src.agent.strategy import L_STAGED_CAP2, temporary_overrides
from src.agent.policy import agent as _head_agent


def agent(obs, config):
    with temporary_overrides(params_by_layer={
        L_STAGED_CAP2: {"wheat_full_cap": 50, "melon_early_cap": 15},
    }):
        return _head_agent(obs, config)
