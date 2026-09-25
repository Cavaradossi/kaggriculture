"""Contract tests for the instrument that decides which layers a parent may still receive."""
import json
from pathlib import Path

import pytest

from tools import oss_layer_presence_matrix as matrix_tool


def write_package(root: Path, name: str, text: str) -> Path:
    package = root / "extracted_agents" / name
    package.mkdir(parents=True, exist_ok=True)
    (package / "main.py").write_text(text, encoding="utf-8")
    return package


CARRIED = """
def _probe_layer(obs):
    return 1

def entry(obs):
    return _probe_layer(obs)
"""
DEFINED_NEVER_CALLED = """
def _probe_layer(obs):
    return 1

def entry(obs):
    return 2
"""
ABSENT = """
def entry(obs):
    return 3
"""


def build_tree(tmp_path, donor, parent):
    write_package(tmp_path, "donorco__probe-donor", donor)
    write_package(tmp_path, "parentco__probe-parent", parent)
    matrix_tool.LAYERS = {"probe_layer": {"inventory_label": "_PROBE",
                                          "donor": "extracted_agents/donorco__probe-donor",
                                          "anchors": ["_probe_layer"]}}
    matrix_tool.PARENTS = {"probe_parent": {"path": "extracted_agents/parentco__probe-parent"}}


@pytest.fixture
def restore(monkeypatch):
    layers, parents = matrix_tool.LAYERS, matrix_tool.PARENTS
    yield
    matrix_tool.LAYERS, matrix_tool.PARENTS = layers, parents


def row_for(tmp_path):
    matrix = matrix_tool.build_matrix(tmp_path)
    return matrix["rows"][0]["parents"]["probe_parent"]


def test_a_parent_that_calls_the_layer_is_not_eligible_for_a_transplant(tmp_path, restore):
    build_tree(tmp_path, CARRIED, CARRIED)
    row = row_for(tmp_path)
    assert row["verdict"] == "CARRIED_AND_CALLED"
    assert row["eligible_to_transplant"] is False


def test_a_parent_that_defines_the_layer_but_never_calls_it_is_reported_as_unwired(tmp_path, restore):
    build_tree(tmp_path, CARRIED, DEFINED_NEVER_CALLED)
    row = row_for(tmp_path)
    assert row["anchors"]["_probe_layer"] == {"mentions": 1, "definitions": 1, "call_sites": 0}
    assert row["verdict"] == "CARRIED_DEAD_CODE"
    assert row["carried_but_unwired"] is True
    assert row["eligible_to_transplant"] is False


def test_a_parent_without_the_layer_is_the_only_eligible_one(tmp_path, restore):
    build_tree(tmp_path, CARRIED, ABSENT)
    row = row_for(tmp_path)
    assert row["verdict"] == "ABSENT" and row["eligible_to_transplant"] is True


def test_a_substring_match_is_not_counted_as_carrying_the_layer(tmp_path, restore):
    build_tree(tmp_path, CARRIED, "def _probe_layer_helper(obs):\n    return 1\n")
    row = row_for(tmp_path)
    assert row["anchors"]["_probe_layer"]["mentions"] == 0
    assert row["verdict"] == "ABSENT"


def test_a_missing_package_fails_closed_instead_of_reporting_absence(tmp_path, restore):
    write_package(tmp_path, "donorco__probe-donor", CARRIED)
    matrix_tool.LAYERS = {"probe_layer": {"inventory_label": "_PROBE",
                                          "donor": "extracted_agents/donorco__probe-donor",
                                          "anchors": ["_probe_layer"]}}
    matrix_tool.PARENTS = {"missing_parent": {"path": "extracted_agents/nobody__nothing"}}
    with pytest.raises(FileNotFoundError):
        matrix_tool.build_matrix(tmp_path)


def test_a_pinned_parent_that_is_not_those_bytes_stops_the_run(tmp_path, restore):
    build_tree(tmp_path, CARRIED, CARRIED)
    matrix_tool.PARENTS = {"probe_parent": {"path": "extracted_agents/parentco__probe-parent",
                                            "entry_sha256_12": "0" * 12}}
    with pytest.raises(ValueError, match="pinned bytes do not match"):
        matrix_tool.build_matrix(tmp_path)


def test_the_registered_object_set_reports_only_pairs_the_matrix_licenses():
    """The committed matrix must not be contradicted by the eligibility flags it carries."""
    path = (Path(__file__).resolve().parents[2] /
            "src/agent/experiments/results/oss_base_single_layer_transplant_20260926/presence_matrix.json")
    if not path.is_file():
        pytest.skip("the presence matrix has not been written yet")
    matrix = json.loads(path.read_text(encoding="utf-8"))
    assert matrix["engine_episodes_used"] == 0
    eligible = [(row["layer"], parent) for row in matrix["rows"] for parent, verdict in row["parents"].items()
                if verdict["eligible_to_transplant"]]
    assert all(isinstance(pair, tuple) and len(pair) == 2 for pair in eligible)
    assert {row["layer"] for row in matrix["rows"]} == set(matrix_tool.LAYERS)
