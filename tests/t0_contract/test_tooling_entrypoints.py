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


def test_print_build_id_emits_the_five_segment_id():
    """BLUEPRINT §8 also fingerprints strategy.json, the behavior switch source."""
    out = _run("print_build_id.py").stdout.strip().splitlines()[-1]
    assert re.fullmatch(r"\d+\.\d+\+[0-9a-ft]+(-dirty)?(?:\.[0-9a-f]{8}){4}",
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
    # four dot-separated segments, not everything after the first one.
    assert offline.split(".")[-4:] == shipped.split(".")[-4:], (offline, shipped)


def test_build_id_changes_when_only_strategy_changes(tmp_path, monkeypatch):
    import json
    from src.agent import build_id

    root = tmp_path
    params = root / "src" / "agent" / "params"
    ledger = root / "src" / "agent" / "ledger"
    params.mkdir(parents=True)
    ledger.mkdir(parents=True)
    (root / "src" / "agent" / "agent.py").write_text("VALUE = 1\n")
    (ledger / "core.py").write_text("VALUE = 1\n")
    (params / "caps.json").write_text("{}")
    (params / "budget.json").write_text("{}")
    strategy = params / "strategy.json"
    strategy.write_text(json.dumps({"layers": {"staged_cap2": False}}))
    monkeypatch.setattr(build_id, "_ROOT", str(root))
    before = build_id.compute_build_id()
    strategy.write_text(json.dumps({"layers": {"staged_cap2": True}}))
    assert build_id.compute_build_id() != before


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
    with open(CHECKLIST, encoding="utf-8") as f:
        text = f.read()
    referenced = sorted(set(re.findall(r"tools/([A-Za-z0-9_]+\.py)", text)))
    assert referenced, "checklist no longer references any tool -- did the format change?"
    missing = [s for s in referenced if not os.path.exists(os.path.join(ROOT, "tools", s))]
    assert missing == [], "SUBMIT_CHECKLIST references missing tools: %s" % missing
