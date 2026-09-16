import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_step1_wheat_netting.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_step1_wheat_netting", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_builder_normalizes_parent_and_appends_single_marker(tmp_path):
    tool = load_tool()
    parent = tmp_path / "parent.py"
    parent.write_bytes(b"def agent(o, c=None):\r\n    return {}\r\n")
    expected = tool.sha256_bytes(parent.read_bytes().replace(b"\r\n", b"\n"))
    output = tmp_path / "candidate.py"
    result = tool.build_candidate(parent, output, expected)
    source = output.read_text(encoding="utf-8")
    assert source.count(tool.MARKER) == 1
    assert result["parent_sha256"] == expected


def test_preregistered_transform_is_net_inventory_not_quantity_grid():
    prereg = json.loads((ROOT / "src/agent/experiments/prereg/pipe7_step1_wheat_netting.json")
                         .read_text(encoding="utf-8"))
    assert prereg["algorithm"]["transform"].startswith(
        "Replace only the first two exact parent orders with SELL WHEAT 8")
    assert prereg["algorithm"]["candidate_count"] == 1
    assert prereg["budgets"]["candidate_search"] == (
        "one algebraically derived candidate; zero quantity sweep")


def test_instrumentation_summary_fails_closed_on_parity_mismatch():
    tool = load_tool()
    row = {
        "seed": 5688, "status": ["DONE", "DONE"],
        "parent_status": ["DONE", "DONE"], "failure": None,
        "step2_own_physical_equal": False,
        "step2_market_inventory_equal": True,
        "candidate_actions": [{"market": [["SELL", "WHEAT", 8]]}],
        "parent_actions": [{"market": [["SELL", "WHEAT", 13]]}],
        "telemetry": {"wn_eligible": 1, "wn_transformed": 1,
                      "wn_unknown": 0, "wn_errors": 0, "wn_max_ms": 0.1},
    }
    summary = tool.summarize_instrumentation([row])
    assert summary["own_physical_mismatches"] == 1
    assert summary["transformed_seed_clusters"] == 1

