"""Kaggle CLI invocation. Inherit the operator proxy; do not set NO_PROXY."""
from __future__ import annotations

import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kaggle_executable():
    candidates = (
        os.path.join(ROOT, ".venv", "Scripts", "kaggle.exe"),
        os.path.join(ROOT, ".venv", "bin", "kaggle"),
        os.path.join(os.path.dirname(ROOT), ".venv", "Scripts", "kaggle.exe"),
    )
    for path in candidates:
        if os.path.isfile(path):
            return path
    found = shutil.which("kaggle")
    if not found:
        raise FileNotFoundError("kaggle CLI not found; install it in .venv or PATH")
    return found


def kaggle_env(base=None):
    return os.environ.copy() if base is None else dict(base)


def run_kaggle(*args, timeout=120, check=True):
    cmd = [kaggle_executable(), *map(str, args)]
    return subprocess.run(
        cmd, cwd=ROOT, text=True, capture_output=True,
        env=kaggle_env(), timeout=timeout, check=check,
    )
