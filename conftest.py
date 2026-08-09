"""Repo-root pytest configuration (BLUEPRINT §11 submission hardening).

Two jobs:
  1. Make the repository root importable so `from main import agent` and
     `import src.agent...` resolve under any invocation directory (belt-and-
     suspenders with the per-test sys.path.insert already present in modules).
  2. Fail fast with an actionable message when `kaggle_environments` is missing
     -- the usual cause of collection errors when pytest is run outside .venv.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    import kaggle_environments  # noqa: F401
except ImportError:  # pragma: no cover - environment guard
    sys.stderr.write(
        "\n[conftest] ERROR: `kaggle_environments` is not importable from the "
        "Python that is running pytest.\n"
        "This project pins kaggle_environments==1.32.4 inside its own .venv.\n"
        "Fix: run pytest through the project venv, e.g.\n"
        "    source .venv/bin/activate && python -m pytest -q\n"
        "or invoke the venv interpreter directly:\n"
        "    .venv/bin/python -m pytest -q\n"
    )
    raise
