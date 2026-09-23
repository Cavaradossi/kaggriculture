"""Loaders shared by the overlay arms: the frozen base and the pure logic module.

The base is taken from the tracked package `dist/oss-refresh-20260922/pipe18.tar.gz` and its member
hash is pinned, so an arm file cannot be built on a base that is not the one the card froze.
"""

from __future__ import annotations

import hashlib
import importlib.util
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(upper for upper in HERE.parents if (upper / ".git").exists())
PACKAGE = ROOT / "dist/oss-refresh-20260922/pipe18.tar.gz"
BASE_SHA256 = "a4a563c66ea84746cdb5b18341e78d97677ba5a8cef67e9a157afdaf1d6207d7"
CACHE = Path(tempfile.gettempdir()) / f"kaggriculture_base_{BASE_SHA256[:12]}" / "main.py"


def base_source() -> Path:
    if CACHE.exists() and hashlib.sha256(CACHE.read_bytes()).hexdigest() == BASE_SHA256:
        return CACHE
    with tarfile.open(PACKAGE, "r:gz") as bundle:
        member = next(info for info in bundle.getmembers()
                      if Path(info.name).name == "main.py")
        handle = bundle.extractfile(member)
        payload = handle.read()
    if hashlib.sha256(payload).hexdigest() != BASE_SHA256:
        raise RuntimeError(f"{PACKAGE.name} no longer carries the frozen base bytes")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(payload)
    return CACHE


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_base_agent():
    return load_module(base_source(), "oss_component_base").agent


def load_overlay_logic():
    return load_module(HERE / "livestock_substitution.py", "oss_component_livestock_substitution")


def build(arm: str):
    logic = load_overlay_logic()
    base = load_base_agent()
    if arm == "identity":
        def agent(observation, configuration=None):
            return base(observation, configuration)
        agent.report = {"arm": "identity"}
        return agent
    if arm == "herd_swap":
        overlay = logic.LivestockSubstitution(base)
        agent = logic.guarded(overlay)
        agent.report = overlay.report
        return agent
    raise ValueError(f"unknown arm: {arm}")
