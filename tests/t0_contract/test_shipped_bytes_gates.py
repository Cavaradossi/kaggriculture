"""Gates that decide what may sit inside bytes the contest machine runs.

Three separate holes are closed here, each checked the way it will actually be used:

* ``tools/package.py`` added root sidecars only ``if os.path.isfile``, and its own gate named just
  ``actions.json``, so a production archive without the Apache licence file was still "submission
  safe". A package built from an upstream Apache-2.0 lineage must carry that licence.
* ``tools/atomic_policy_export.py`` copied the forward verbatim and reported a static audit whose
  findings the verdict ignored, and it never looked for assertions or training helpers in the
  generated file - the two ways AGENTS.md rule 3 and the package audit say shipped bytes are wrong.
* The copied module must itself stay free of assertion-as-control-flow, or the audit would have
  nothing to find.
"""
import ast
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy_export, package  # noqa: E402


def test_the_production_layout_gate_names_every_required_member():
    full = {"main.py", "actions.json", "LICENSE.txt"}
    assert package.missing_production_members(full, legacy=False) == []
    assert package.missing_production_members({"main.py", "actions.json"}, legacy=False) == ["LICENSE.txt"]
    assert package.missing_production_members({"main.py", "LICENSE.txt"}, legacy=False) == ["actions.json"]
    # The legacy archive is a different layout with a different owner; it must not inherit this gate.
    assert package.missing_production_members({"main.py"}, legacy=True) == []


def test_the_shipped_forward_carries_no_assertion_and_no_training_helper():
    tree = ast.parse(open(os.path.join(ROOT, "tools", "atomic_policy.py"), encoding="utf-8").read())
    assert atomic_policy_export.online_code_problems(tree) == []
    source = open(os.path.join(ROOT, "tools", "atomic_policy.py"), encoding="utf-8").read()
    for name in atomic_policy_export.TRAINING_ONLY_NAMES:
        assert "def %s(" % name not in source


def test_the_audit_names_injected_assertions_and_training_helpers(tmp_path):
    tainted = tmp_path / "tainted.py"
    tainted.write_text("import math\n\n\nassert math.pi > 0\n\n\n"
                       "def fail():\n    raise AssertionError('drift')\n\n\n"
                       "def random_weights(seed):\n    return {}\n\n\n"
                       "def agent(observation, configuration):\n    return {}\n",
                       encoding="utf-8")
    problems = atomic_policy_export.audit_vendored(str(tainted))["problems"]
    assert any("assert statement at line 4" in problem for problem in problems)
    assert any("raised AssertionError at line 8" in problem for problem in problems)
    assert any("training-only helper" in problem and "random_weights" in problem
               for problem in problems)


def test_a_clean_generated_file_still_passes_the_same_audit(tmp_path):
    clean = tmp_path / "clean.py"
    clean.write_text("import math\nimport time\n\n\n"
                     "def agent(observation, configuration):\n    return {'farmer': 'PASS'}\n",
                     encoding="utf-8")
    assert atomic_policy_export.audit_vendored(str(clean))["problems"] == []


def test_the_export_refuses_to_guess_which_cards_weights_to_read():
    result = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "atomic_policy_export.py")],
                            capture_output=True, text=True)
    assert result.returncode == 2
    assert "--weights" in result.stderr
