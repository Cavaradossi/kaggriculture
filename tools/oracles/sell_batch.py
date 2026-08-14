"""Layer-OFF HEAD identity (batch sell cap already in production)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from src.agent.policy import agent  # noqa: E402,F401
