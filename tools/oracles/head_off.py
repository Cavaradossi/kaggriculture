"""Layer-OFF HEAD control. Last callable is agent."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from src.agent.policy import agent  # noqa: E402,F401
