"""The fastsim gate must refuse to start on a fresh clone and name every remedy.

Two dependencies are deliberately absent from Git: the C++ binaries are build products
(`tools/fastsim/*.exe` is gitignored; `rollout.exe` stays committed as this gate's fixture) and
`refs/ref_<seed>.txt` are regenerable screening substrate whose audited sha256 lives in
`tools/fastsim/refs/refs_manifest.json`. Before this check both surfaced as a `FileNotFoundError`
from inside the per-seed loop -- after the engine replay had already been paid for.
"""
import os
import subprocess
import sys

import pytest

import tools.fastsim_gate as gate


class _point_at:
    """Point the gate's binary and reference-trace constants at a temporary directory."""

    def __init__(self, root):
        self.root = root

    def __enter__(self):
        self.saved = (gate.fs.ROLLOUT, gate.VALIDATE, gate.fs.REFS)
        gate.fs.ROLLOUT = os.path.join(self.root, "rollout.exe")
        gate.VALIDATE = os.path.join(self.root, "validate.exe")
        gate.fs.REFS = os.path.join(self.root, "refs")
        return self

    def __exit__(self, *exc):
        gate.fs.ROLLOUT, gate.VALIDATE, gate.fs.REFS = self.saved


def _touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").close()


def test_every_absent_input_is_named_with_its_own_remedy(tmp_path):
    with _point_at(str(tmp_path)):
        problems = gate.missing_inputs([1200000])
    text = "\n".join(problems)
    assert "rollout.exe is missing" in text
    assert "validate.exe is missing" in text
    assert "g++ -O2 -std=c++17 validate.cpp -o validate.exe" in text
    assert "ref_1200000.txt" in text or "1200000" in text
    assert "tools/fastsim_record_refs.py --band 1200000 1200000" in text


def test_precheck_passes_once_binaries_and_reference_exist(tmp_path):
    root = str(tmp_path)
    with _point_at(root):
        _touch(gate.fs.ROLLOUT)
        _touch(gate.VALIDATE)
        _touch(os.path.join(gate.fs.REFS, "ref_1200000.txt"))
        assert gate.missing_inputs([1200000]) == []
        gate.require_inputs([1200000])  # must not raise


def test_present_inputs_are_not_reported(tmp_path):
    root = str(tmp_path)
    with _point_at(root):
        _touch(gate.fs.ROLLOUT)
        _touch(gate.VALIDATE)
        _touch(os.path.join(gate.fs.REFS, "ref_1200000.txt"))
        problems = gate.missing_inputs([1200000, 1200007])
    assert len(problems) == 1, problems
    assert "1200007" in problems[0]
    assert "rollout.exe" not in problems[0]


def test_gate_resolves_the_validator_through_one_constant():
    """A second hardcoded path would let the precheck pass while the run still crashed."""
    source = open(gate.__file__, encoding="utf-8").read()
    assert source.count('"fastsim", "validate.exe"') == 1
    after_main = source.split("def main(")[1]
    assert "subprocess.run([VALIDATE" in after_main, \
        "main() must shell out through gate.VALIDATE, not rebuild the path"


def test_help_does_not_require_the_bootstrap_inputs():
    """The precheck must not swallow usage: --help has to answer before anything is built."""
    env = dict(os.environ, PYTHONPATH=os.path.dirname(os.path.dirname(gate.__file__)))
    done = subprocess.run([sys.executable, gate.__file__, "--help"],
                          capture_output=True, text=True, env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "--cand" in done.stdout


def test_work_directory_is_created_and_absolute(tmp_path):
    target = tmp_path / "nested" / "not-yet-made"
    resolved = gate.prepare_work_dir(str(target))
    assert os.path.isabs(resolved)
    assert os.path.isdir(resolved)
    assert resolved == os.path.abspath(str(target))


def test_gate_resolves_its_scratch_through_one_argument():
    """Every scratch and evidence path must come from --work-dir, not a sibling card's constant."""
    source = open(gate.__file__, encoding="utf-8").read()
    occurrences = [line for line in source.splitlines() if "fs.WORK" in line]
    assert len(occurrences) == 1 and "default=fs.WORK" in occurrences[0], occurrences
    body = source.split("def main(")[1]
    assert "os.path.join(fs.WORK" not in body, \
        "scratch and evidence paths must use the resolved work directory"
    assert body.count("os.path.join(work, ") == 3
