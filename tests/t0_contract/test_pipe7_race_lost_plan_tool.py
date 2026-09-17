import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_race_lost_plan.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_race_lost_plan.json"
RESULT = ROOT / "src/agent/experiments/results/pipe7_race_lost_plan/instrumentation.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_race_lost_plan", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_candidate_build_preserves_parent_and_compiles(tmp_path):
    tool = load_tool()
    data = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = ROOT / data["controls"]["mechanism_control"]["source"]
    output = tmp_path / "candidate.py"
    built = tool.build_candidate(
        parent, output, data["controls"]["mechanism_control"]["source_sha256"]
    )
    source = output.read_text(encoding="utf-8")
    marker = source.index(tool.MARKER)
    parent_text = source[:marker].rstrip("\n") + "\n"
    assert tool.common.sha256_bytes(parent_text.encode()) == built["parent_sha256"]
    compile(source, str(output), "exec")


def test_suffix_replaces_only_race_lost_not_mirror_or_horizon():
    suffix = load_tool()._SUFFIX
    assert "def _race_lost(observation, state):" in suffix
    assert "_rlp_parent_broad_evidence" in suffix
    assert "_rlp_planned_sale" in suffix
    assert "_RACE_HORIZON_MIRROR" not in suffix
    assert "_RACE_HORIZON_ESCALATED =" not in suffix
    assert "def agent(" not in suffix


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
    assert summary["rlp_errors"] == 0
    assert summary["broad_evidence_seed_clusters"] == 0
    assert summary["strict_planned_seed_clusters"] == 0
    assert summary["behavior_different_seed_clusters"] == 0
