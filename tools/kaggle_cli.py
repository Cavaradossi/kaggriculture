"""Windows-safe Kaggle CLI invocation.

Python on Windows reads the WinINET proxy even when HTTP_PROXY is unset.
A stale local proxy (commonly 127.0.0.1:7897) resets TLS to api.kaggle.com.
Child processes inherit that unless NO_PROXY=* is set.

This module is the single allowed place that sets NO_PROXY for Kaggle CLI child
processes.  Shell commands should not sprinkle ad-hoc NO_PROXY assignments:
call ``run_kaggle`` or pass ``kaggle_env()`` to subprocesses instead, so the
proxy workaround remains explicit and auditable.
"""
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
    env = os.environ.copy() if base is None else dict(base)
    env["NO_PROXY"] = "*"
    env["no_proxy"] = "*"
    # 2026-09-21: kaggle.exe crashes writing emoji (e.g. a team name 🏆) to a
    # GBK console and returns exit 1 after printing the full CSV; force UTF-8.
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_kaggle(*args, timeout=120, check=True):
    cmd = [kaggle_executable(), *map(str, args)]
    return subprocess.run(
        cmd, cwd=ROOT, text=True, capture_output=True, encoding="utf-8", errors="replace",
        env=kaggle_env(), timeout=timeout, check=check,
    )
