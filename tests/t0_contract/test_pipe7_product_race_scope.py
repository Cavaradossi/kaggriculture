import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_product_race_scope.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_product_race_scope.json"
RESULT = ROOT / "src/agent/experiments/results/pipe7_product_race_scope/instrumentation.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_product_race_scope", TOOL)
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


def test_suffix_scopes_only_product_not_values():
    suffix = load_tool()._SUFFIX
    assert "horizon = _RACE_HORIZON_ESCALATED if item in evidenced else _RACE_HORIZON_CLONE" in suffix
    assert "_PS_PRODUCTS.setdefault(player, set()).update(lost)" in suffix
    assert "_PS_PARENT_RESERVE(obs, action)" in suffix
    assert "_RACE_HORIZON_ESCALATED =" not in suffix
    assert "_RACE_HORIZON_CLONE =" not in suffix


def test_shadow_comparison_is_same_observation_protocol():
    source = TOOL.read_text(encoding="utf-8")
    candidate_call = source.index("candidate_action = self.candidate(observation, configuration)")
    parent_call = source.index("parent_action = self.parent(observation, configuration)")
    assert candidate_call < parent_call
    assert "return candidate_action" in source
    assert "evidenced_product_parity" in source


def test_market_filter_keeps_order_shape():
    tool = load_tool()
    action = {"market": [["SELL", "MILK", 2], ["BUY_PRODUCT", "WHEAT", 5],
                         ["SELL", "MILK", 1]]}
    assert tool.market_for(action, "MILK") == [["SELL", "MILK", 2], ["SELL", "MILK", 1]]


def test_instrumentation_rejects_before_outcome_blocks():
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    summary = result["summary"]
    assert summary["games"] == 24
    assert summary["done_done"] == 24
    assert summary["hard_failures"] == 0
    assert summary["candidate_lost_events"] > 0
    assert summary["same_protocol_action_differences"] == 0
    assert summary["behavior_different_seed_clusters"] == 0
