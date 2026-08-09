"""SUBMIT_CHECKLIST tools must actually run the way the checklist invokes them.

`tools/print_build_id.py` was broken in exactly this way: it did
`from src.agent.build_id import ...` with no sys.path setup, so
`python tools/print_build_id.py` (checklist item 1, run from the repo root) died
with ModuleNotFoundError while every test that imported it via a helper passed.
A green test suite said nothing about whether the gate itself was usable.

Only the cheap tools run here. The expensive ones are exercised elsewhere:
  * tools/package.py     -> tests/t6_stress/test_packaging.py
  * tools/perf_baseline.py -> tests/t6_stress/test_perf.py
  * tools/smoke720.py    -> tests/t4_e2e (full-episode coverage)
"""
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECKLIST = os.path.join(ROOT, "docs", "SUBMIT_CHECKLIST.md")

FAST_TOOLS = ["boundary_scan.py", "print_build_id.py"]


def _run(script):
    return subprocess.run(
        [sys.executable, os.path.join("tools", script)],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
    )


@pytest.mark.parametrize("script", FAST_TOOLS)
def test_checklist_tool_runs_from_the_repo_root(script):
    res = _run(script)
    assert res.returncode == 0, "%s failed:\n%s\n%s" % (script, res.stdout, res.stderr)


def test_print_build_id_emits_the_four_segment_id():
    """BLUEPRINT §8: {VERSION}+{VCS7}.{CAPS_SHA8}.{LEDGER_SHA8}.{BUDGET_SHA8}."""
    out = _run("print_build_id.py").stdout.strip().splitlines()[-1]
    assert re.fullmatch(r"\d+\.\d+\+[0-9a-ft]+(-dirty)?\.[0-9a-f]{8}\.[0-9a-f]{8}\.[0-9a-f]{8}",
                        out), out


def test_offline_and_shipped_build_ids_agree_on_the_pinned_segments():
    """The git-SHA form (tools) and the tree-hash form (shipped agent) may differ
    in VCS7 only -- the caps/ledger/budget fingerprints must be identical, or the
    id recorded in SUBMISSIONS.md would not describe the submitted artifact."""
    sys.path.insert(0, ROOT)
    from src.agent.build_id import compute_build_id

    offline = _run("print_build_id.py").stdout.strip().splitlines()[-1]
    shipped = compute_build_id()
    # VERSION itself contains a dot ("0.1"), so the fingerprints are the LAST
    # three dot-separated segments, not everything after the first one.
    assert offline.split(".")[-3:] == shipped.split(".")[-3:], (offline, shipped)


def test_run_episode_accepts_every_builtin_opponent_the_env_registers():
    """run_episode.py whitelisted only pass/random, so `--p1 starter` fell
    through to open("starter") and died with FileNotFoundError -- the strongest
    built-in opponent was silently unbenchmarkable. The whitelist must be
    derived from, and stay in sync with, what the environment actually
    registers (COMPETITION_OVERVIEW §16 minimum opponent matrix)."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from kaggle_environments import make

    import run_episode

    registered = set(make("kaggriculture").agents.keys())
    assert registered <= set(run_episode.BUILTIN_AGENTS), (
        "env registers opponents the harness cannot load: %s"
        % sorted(registered - set(run_episode.BUILTIN_AGENTS))
    )
    for name in registered:
        assert run_episode.load_agent(name) == name


def test_every_checklist_tool_reference_exists():
    """Catches a checklist that names a script the repo no longer has."""
    with open(CHECKLIST) as f:
        text = f.read()
    referenced = sorted(set(re.findall(r"tools/([A-Za-z0-9_]+\.py)", text)))
    assert referenced, "checklist no longer references any tool -- did the format change?"
    missing = [s for s in referenced if not os.path.exists(os.path.join(ROOT, "tools", s))]
    assert missing == [], "SUBMIT_CHECKLIST references missing tools: %s" % missing
