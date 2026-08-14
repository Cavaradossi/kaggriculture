"""Closed-loop wrapper: strawberry cap 34 -> 26. Last callable is agent."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from prod_mix_policy import STRAW_LESS, patch_staged, strawberry_caps

patch_staged(**strawberry_caps(STRAW_LESS))

from src.agent.policy import agent  # noqa: E402,F401
