"""Fail closed if tooling bypasses the operator proxy."""
from __future__ import annotations

import ast
from pathlib import Path

from tools.kaggle_cli import kaggle_env

ROOT = Path(__file__).resolve().parents[2]
PROXY_KEYS = {"NO_PROXY", "no_proxy"}


def _assigns_proxy_bypass(tree):
    for node in ast.walk(tree):
        if not isinstance(node, ast.Subscript) or not isinstance(node.ctx, ast.Store):
            continue
        slice_node = node.slice
        if isinstance(slice_node, ast.Constant) and slice_node.value in PROXY_KEYS:
            return True
    return False


def test_kaggle_env_keeps_operator_proxy():
    base = {
        "HTTP_PROXY": "http://127.0.0.1:7897",
        "HTTPS_PROXY": "http://127.0.0.1:7897",
        "http_proxy": "http://127.0.0.1:7897",
        "https_proxy": "http://127.0.0.1:7897",
        "PATH": "/usr/bin",
    }
    env = kaggle_env(base)
    assert env["HTTPS_PROXY"] == "http://127.0.0.1:7897"
    assert env["HTTP_PROXY"] == "http://127.0.0.1:7897"
    assert "NO_PROXY" not in env
    assert "no_proxy" not in env


def test_tools_do_not_assign_no_proxy():
    offenders = []
    for path in (ROOT / "tools").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        if _assigns_proxy_bypass(tree):
            offenders.append(str(path.relative_to(ROOT)).replace("\\", "/"))
    assert offenders == []
