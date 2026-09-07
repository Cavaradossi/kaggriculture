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
from pathlib import Path

import pytest


def pytest_configure(config):
    """Register the verification tiers used by local and release runs."""
    for name, desc in (
        ("fast", "pure/unit and no-op safety checks"),
        ("integration", "small mechanism and limited episode checks"),
        ("release", "full episode, packaging, performance and multi-seed checks"),
        ("research", "historical or experimental campaign checks; never default"),
        ("promotion", "paired winrate, opponent matrix and replay diagnostic gates"),
        ("archive", "historical OFF-layer tests not on the production hot path"),
    ):
        config.addinivalue_line("markers", f"{name}: {desc}")


def pytest_collection_modifyitems(items):
    """Classify expensive historical experiments without deleting coverage."""
    research_modules = {"test_behavioral_search.py", "test_planner_behavior.py"}
    release_modules = {
        "test_packaging.py",
        "test_seed_coverage.py",
        # These are full-episode production safety checks, not research-only
        # evidence: exact mirror, perturbed, frozen-top, random, and animal
        # survival paths must run in the release gate.
        "test_animal_archetype.py",
    }
    for item in items:
        name = Path(str(item.fspath)).name
        if name in research_modules:
            item.add_marker(pytest.mark.research)
        elif name in release_modules:
            if item.get_closest_marker("archive") is None:
                item.add_marker(pytest.mark.release)
        elif "/t0_contract/" in str(item.fspath):
            item.add_marker(pytest.mark.fast)
        else:
            item.add_marker(pytest.mark.integration)

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    import kaggle_environments  # noqa: F401
except ImportError:  # pragma: no cover - environment guard
    sys.stderr.write(
        "\n[conftest] ERROR: `kaggle_environments` is not importable from the "
        "Python that is running pytest.\n"
        "This project pins kaggle-environments in requirements-engine.txt.\n"
        "Fix: run pytest through the project venv, e.g.\n"
        "    python tools/bootstrap_env.py\n"
        "or invoke the venv interpreter directly:\n"
        "    .venv\\Scripts\\python.exe -m pytest -q\n"
    )
    raise
