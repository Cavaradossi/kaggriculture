import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_race_mirror.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_race_mirror.json"
RESULT = ROOT / "src/agent/experiments/results/pipe7_race_mirror/instrumentation.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_race_mirror", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_candidate_build_preserves_parent_and_compiles(tmp_path):
    tool = load_tool()
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = ROOT / card["controls"]["mechanism_control"]["source"]
    output = tmp_path / "candidate.py"
    built = tool.build_candidate(
        parent, output, card["controls"]["mechanism_control"]["source_sha256"]
    )
    source = output.read_text(encoding="utf-8")
    marker = source.index(tool.MARKER)
    parent_text = source[:marker].rstrip("\n") + "\n"
    assert tool.common.sha256_bytes(parent_text.encode()) == built["parent_sha256"]
    compile(source, str(output), "exec")


def test_suffix_changes_only_step1_mirror_level():
    suffix = load_tool()._SUFFIX
    assert "_MIRROR_PARENT_AGENT = agent" in suffix
    assert "step == 1 and _mirror_standard_config(configuration)" in suffix
    assert "abs(float(own) - float(rival)) < 0.5" in suffix
    assert "state['level'] = _RACE_HORIZON_ESCALATED" in suffix
    assert "_race_lost" not in suffix
    assert "_RACE_HORIZON_ESCALATED =" not in suffix


def test_shadow_protocol_calls_candidate_and_parent_on_same_observation():
    source = TOOL.read_text(encoding="utf-8")
    candidate_call = source.index("candidate_action = self.candidate(observation, configuration)")
    parent_call = source.index("parent_action = self.parent(observation, configuration)")
    assert candidate_call < parent_call
    assert "return candidate_action" in source


def test_instrumentation_rejects_before_outcome_blocks():
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    summary = result["summary"]
    assert summary["games"] == 24
    assert summary["done_done"] == 24
    assert summary["hard_failures"] == 0
    assert summary["mirror_errors"] == 0
    assert summary["mirror_positive_seed_clusters"] == 0
    assert summary["behavior_different_seed_clusters"] == 0
