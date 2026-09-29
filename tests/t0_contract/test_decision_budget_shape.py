"""Contract tests for the package-shape and entry-resolution rules of the decision-budget instrument.

Two failures it has to survive. First, shape: the submitted file-agent archives of the current lineage
carry exactly one member (`main.py`, no actions.json), so a rule demanding actions.json could never price
the bytes we actually upload - while an unknown shape must still be refused, because this tool once priced
the wrong agent for sixteen episodes and said nothing in the report. Second, resolution: the shipped head
rebinds the name `agent` many times inside its own wrappers, and the callable Kaggle binds is the LAST
module-level one (`ig_agent`), so reading `module.agent` times a function that never runs online.
"""
import pytest

from tools.decision_budget_measure import load_entry, shape_of

WRAPPING_HEAD = (
    "def agent(observation, configuration):\n"
    "    return {'farmer': ['PASS']}\n"
    "\n"
    "\n"
    "def build():\n"
    "    def agent(observation, configuration):\n"
    "        return {'farmer': ['PASS']}\n"
    "    return agent\n"
    "\n"
    "\n"
    "def ig_agent(observation, configuration):\n"
    "    return {'farmer': ['IG']}\n")


def test_a_root_with_actions_is_named_by_the_production_shape(tmp_path):
    (tmp_path / "actions.json").write_text("{}", encoding="utf-8")
    assert shape_of(tmp_path) == "root-with-actions"


def test_a_single_member_file_agent_archive_is_accepted_only_when_declared(tmp_path):
    assert shape_of(tmp_path, declared="file-agent") == "file-agent-single-member"


def test_an_unknown_shape_is_refused_rather_than_priced(tmp_path):
    with pytest.raises(RuntimeError, match="shape is unknown"):
        shape_of(tmp_path)


def test_load_entry_binds_the_last_module_level_callable_not_the_name_agent(tmp_path):
    path = tmp_path / "main.py"
    path.write_text(WRAPPING_HEAD, encoding="utf-8")
    (tmp_path / "actions.json").write_text("{}", encoding="utf-8")
    _module, chosen, _cold_ms, _shape, name = load_entry(str(path))
    assert name == "ig_agent", "the platform binds the last module-level callable, whatever it is named"
    assert chosen({}, {}) == {"farmer": ["IG"]}


def test_load_entry_refuses_a_bound_callable_that_takes_the_wrong_arguments(tmp_path):
    path = tmp_path / "main.py"
    path.write_text("def ig_agent(observation):\n    return {}\n", encoding="utf-8")
    (tmp_path / "actions.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="not 2"):
        load_entry(str(path))
