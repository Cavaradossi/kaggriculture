"""T0: the boundary scanner itself is under test (BLUEPRINT §8 CI gate).

Two duties, and the second one is the important one:

  1. the gate must be GREEN on the current tree, otherwise SUBMIT_CHECKLIST is
     permanently blocked and a real violation would drown in standing noise;
  2. the gate must still FIRE on every rule it claims to enforce. A scanner is
     trivially green if you delete its checks, so each rule gets a synthetic
     violating module and each historical false positive gets a regression case.
"""
import importlib.util
import os
import sys
import textwrap

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

_spec = importlib.util.spec_from_file_location(
    "boundary_scan", os.path.join(ROOT, "tools", "boundary_scan.py")
)
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)


def _fixture(tmp_path, rel_name, source):
    """Write one synthetic module under <tmp>/src/agent/ and scan that tree."""
    agent_dir = tmp_path / "src" / "agent"
    agent_dir.mkdir(parents=True, exist_ok=True)
    target = agent_dir / rel_name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(textwrap.dedent(source))
    return bs.scan(agent_dir=str(agent_dir), root=str(tmp_path))


# --------------------------------------------------------------------------
# 1. the real tree must be clean
# --------------------------------------------------------------------------

def test_current_tree_passes_boundary_scan():
    violations = bs.scan()
    assert violations == [], "boundary scan must stay green:\n" + "\n".join(violations)


def test_layer_table_covers_every_first_party_module():
    """An unregistered module would be reported, so the table must be complete."""
    missing = []
    for cur, dirs, files in os.walk(bs.AGENT):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in files:
            if not fn.endswith(".py"):
                continue
            mod = bs.module_name_of(os.path.join(cur, fn))
            if bs.layer_of(mod) is None:
                missing.append(mod)
    assert missing == [], f"modules missing from the §4 LAYER table: {missing}"


# --------------------------------------------------------------------------
# 2. every rule must still fire (mutation cases)
# --------------------------------------------------------------------------

def test_detects_upper_layer_import(tmp_path):
    # constants is layer 0; safety_layer is layer 5.
    out = _fixture(tmp_path, "constants.py", "from src.agent.safety_layer import sanitize\n")
    assert any("UPPER layer" in v for v in out), out


def test_detects_tools_import(tmp_path):
    out = _fixture(tmp_path, "policy.py", "from tools.boundary_scan import scan\n")
    assert any("forbidden tools/" in v for v in out), out


def test_detects_tests_import(tmp_path):
    out = _fixture(tmp_path, "policy.py", "import tests.t0_contract\n")
    assert any("forbidden tests/" in v for v in out), out


def test_detects_unwhitelisted_third_party(tmp_path):
    out = _fixture(tmp_path, "policy.py", "import pandas\n")
    assert any("not in whitelist" in v for v in out), out


def test_whitelisted_third_party_passes(tmp_path):
    out = _fixture(tmp_path, "policy.py", "import numpy\n")
    assert out == [], out


def test_detects_subprocess_import(tmp_path):
    out = _fixture(tmp_path, "policy.py", "import subprocess\n")
    assert any("forbidden runtime import" in v for v in out), out


def test_detects_network_import(tmp_path):
    out = _fixture(tmp_path, "policy.py", "from urllib import request\n")
    assert any("forbidden runtime import" in v for v in out), out


def test_detects_env_read(tmp_path):
    out = _fixture(tmp_path, "policy.py", """
        import os
        KEY = os.environ.get("SECRET")
    """)
    assert any("os.environ" in v for v in out), out


def test_detects_getenv(tmp_path):
    out = _fixture(tmp_path, "policy.py", """
        import os
        KEY = os.getenv("SECRET")
    """)
    assert any("os.getenv" in v for v in out), out


@pytest.mark.parametrize("mode", ["w", "a", "wb", "r+"])
def test_detects_disk_write_open(tmp_path, mode):
    out = _fixture(tmp_path, "policy.py", f"""
        def dump():
            with open("/tmp/x", "{mode}") as f:
                f.write("x")
    """)
    assert any("disk write" in v for v in out), (mode, out)


def test_detects_pathlib_write(tmp_path):
    out = _fixture(tmp_path, "policy.py", """
        def dump(p):
            p.write_text("x")
    """)
    assert any("disk write" in v for v in out), out


def test_detects_assert(tmp_path):
    out = _fixture(tmp_path, "policy.py", """
        def f(x):
            assert x > 0
            return x
    """)
    assert any("assert is forbidden" in v for v in out), out


def test_detects_unregistered_module(tmp_path):
    out = _fixture(tmp_path, "mystery_module.py", "X = 1\n")
    assert any("not registered in the §4 LAYER table" in v for v in out), out


def test_detects_same_layer_cross_package_import(tmp_path):
    # opponent_tracker and ledger are both layer 2 but live in different packages.
    out = _fixture(tmp_path, "opponent_tracker.py", "from src.agent.ledger.core import score_candidate\n")
    assert any("SAME layer" in v for v in out), out


# --------------------------------------------------------------------------
# 3. regressions for the two historical false positives
# --------------------------------------------------------------------------

def test_stdlib_from_import_in_layer0_is_not_an_upper_layer_violation(tmp_path):
    """The old scanner mapped unknown modules to layer 2, so `from enum import
    Enum` inside a layer-0 module was reported as an upward edge."""
    out = _fixture(tmp_path, "contracts.py", """
        from enum import Enum
        from dataclasses import dataclass
    """)
    assert out == [], out


def test_docstring_mentioning_subprocess_is_not_a_violation(tmp_path):
    """build_id.py documents that it uses NO subprocess; the substring scan used
    to fail the gate on exactly that sentence."""
    out = _fixture(tmp_path, "build_id.py", '''
        """Pure hashing only (no subprocess, no .git read, no network, no os.environ)."""
        VERSION = "1"
    ''')
    assert out == [], out


def test_read_only_open_is_allowed(tmp_path):
    out = _fixture(tmp_path, "planner_day.py", """
        import json
        def load(path):
            with open(path) as f:
                return json.load(f)
    """)
    assert out == [], out


def test_intra_package_same_layer_import_is_allowed(tmp_path):
    """§4 explicitly allows ledger/core.py to compose ledger sub-modules."""
    out = _fixture(tmp_path, os.path.join("ledger", "core.py"),
                   "from src.agent.ledger.absorption import absorb\n")
    assert out == [], out
