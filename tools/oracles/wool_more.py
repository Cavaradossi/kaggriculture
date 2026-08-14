"""Closed-loop wrapper: yarn-branch herd 18 -> 22 (more sheep/WOOL). Last callable is agent."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from prod_mix_policy import WOOL_MORE, patch_staged, yarn_branch

patch_staged(**yarn_branch(WOOL_MORE))

from src.agent.policy import agent  # noqa: E402,F401
