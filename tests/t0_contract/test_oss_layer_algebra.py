"""Contract tests for tools/oss_layer_algebra.py.

Self-contained: every payload is a synthetic string written by the test, so a fresh checkout
passes without the machine-local `.research/` ladder data, and no engine game is played.
"""
import ast
import compileall
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
import oss_layer_algebra as algebra  # noqa: E402

TRUNK = (
    "TRUNK_REPORT = {}\n"
    "def agent(observation, configuration=None):\n"
    "    return {'action': 'PASS'}\n"
    "agent.telemetry = TRUNK_REPORT\n"
    "agent = globals().pop('agent')\n"
)
LAYER = (
    "_{name}_PARENT=agent\n"
    "_{name}_FLAG = True\n"
    "def _{name}_helper(view):\n"
    "    return view\n"
    "def agent(observation, configuration=None):\n"
    "    action = _{name}_PARENT(observation, configuration)\n"
    "    return dict(action, action='{name}') if _{name}_FLAG else action\n"
    "agent.telemetry = _{name}_FLAG\n"
    "agent=globals().pop('agent')\n"
)


def payload(*layers: str) -> str:
    return TRUNK + "".join(LAYER.format(name=name) for name in layers)


def test_enumeration_finds_every_stacked_layer_and_its_saved_parent():
    lines = payload("ALPHA", "BETA").splitlines()
    found = algebra.layers(lines)
    assert [layer["parent"] for layer in found] == ["_ALPHA_PARENT", "_BETA_PARENT"]
    assert found[0]["save_line"] < found[0]["def_line"] < found[1]["save_line"]


def test_ablation_passes_the_torch_to_the_parent_and_keeps_the_entry_point(tmp_path):
    text = payload("ALPHA", "BETA")
    ablated, parent = algebra.ablate(text, 0)
    assert parent == "_ALPHA_PARENT"
    assert algebra.sha12(ablated) != algebra.sha12(text)
    ast.parse(ablated)                                    # must still compile
    path = tmp_path / "ablated.py"
    path.write_text(ablated, encoding="utf-8")
    assert compileall.compile_file(str(path), quiet=1)
    name, has_agent = algebra.load_final_callable(path, tmp_path)
    assert has_agent and name == "agent"                  # loader still takes `agent`
    module = {"__name__": "x"}
    exec(compile(ablated, "ablated", "exec"), module)     # noqa: S102 - our own fixture text
    # ALPHA is gone, so the trunk's PASS reaches BETA untouched; BETA's own rewrite survives.
    assert module["agent"]({"player": 0, "step": 0}) == {"action": "BETA"}


def test_ablating_the_last_layer_leaves_earlier_layers_alive():
    ablated, parent = algebra.ablate(payload("ALPHA", "BETA"), 1)
    assert parent == "_BETA_PARENT"
    module = {"__name__": "x"}
    exec(compile(ablated, "ablated", "exec"), module)     # noqa: S102
    assert module["agent"]({"player": 0, "step": 0}) == {"action": "ALPHA"}   # ALPHA still applies


def test_graft_refuses_a_block_that_reads_donor_private_state():
    host = payload("ALPHA")
    donor = payload("ALPHA", "GAMMA").replace(
        "_GAMMA_FLAG = True", "_GAMMA_FLAG = _MISSING_ON_HOST")
    _, block, missing = algebra.graft(host, donor, 1)
    assert block and missing == ["_MISSING_ON_HOST"]


def test_graft_accepts_a_self_contained_block_and_it_changes_behaviour():
    host = payload("ALPHA")
    donor = payload("ALPHA", "GAMMA").replace(
        "return dict(action, action='GAMMA') if _GAMMA_FLAG else action",
        "return dict(action, action='WATER')")
    grafted, _block, missing = algebra.graft(host, donor, 1)
    assert missing == []
    module = {"__name__": "x"}
    exec(compile(grafted, "grafted", "exec"), module)     # noqa: S102
    assert module["agent"]({"player": 0, "step": 0}) == {"action": "WATER"}


def test_unknown_layer_index_is_refused_rather_than_silently_skipped():
    with pytest.raises(SystemExit):
        algebra.ablate(payload("ALPHA"), 7)
