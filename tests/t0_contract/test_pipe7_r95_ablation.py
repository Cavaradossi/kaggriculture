import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_r95_ablation.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_ablation.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_r95_ablation", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_builder_changes_exactly_one_reversible_r95_call_and_compiles(tmp_path):
    tool = load_tool()
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = card["controls"]["mechanism_control"]
    output = tmp_path / "candidate.py"
    built = tool.build_candidate(
        ROOT / parent["source"], output, parent["source_sha256"]
    )
    source = output.read_text(encoding="utf-8")
    assert source.count(tool.CANDIDATE_LINE) == 1
    assert tool.PARENT_LINE not in source
    reconstructed = source.replace(tool.CANDIDATE_LINE, tool.PARENT_LINE).encode()
    assert tool.common.sha256_bytes(reconstructed) == parent["source_sha256"]
    assert built["transform_count"] == 1
    compile(source, str(output), "exec")


def test_attribution_accepts_only_more_wheat_buy_with_everything_else_equal():
    tool = load_tool()
    parent = {
        "farmer": ["PASS"], "hands": [],
        "market": [["BUY_PRODUCT", "WHEAT", 4], ["HIRE"]],
    }
    candidate = {
        "farmer": ["PASS"], "hands": [],
        "market": [["BUY_PRODUCT", "WHEAT", 9], ["HIRE"]],
    }
    check = tool.first_difference_attribution(candidate, parent)
    assert check["valid"] is True
    assert check["preserved_wheat_buy_units"] == 5
    candidate["market"].append(["SELL", "MILK", 1])
    assert tool.first_difference_attribution(candidate, parent)["valid"] is False


def test_attribution_rejects_field_or_nonpositive_buy_difference():
    tool = load_tool()
    action = {
        "farmer": ["PASS"], "hands": [],
        "market": [["BUY_PRODUCT", "WHEAT", 4]],
    }
    assert tool.first_difference_attribution(action, action)["valid"] is False
    changed = {**action, "farmer": ["MOVE", 1, 0],
               "market": [["BUY_PRODUCT", "WHEAT", 9]]}
    assert tool.first_difference_attribution(changed, action)["valid"] is False


def test_candidate_verifier_reconstructs_frozen_parent(tmp_path):
    tool = load_tool()
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = card["controls"]["mechanism_control"]
    output = tmp_path / "candidate.py"
    tool.build_candidate(ROOT / parent["source"], output, parent["source_sha256"])
    tool.verify_candidate(output, parent["source_sha256"])


def test_stage_s_strict_gate_failure_closes_promotion_block():
    stage = json.loads((
        ROOT / "src/agent/experiments/results/pipe7_r95_ablation/stage_s_holdout.json"
    ).read_text(encoding="utf-8"))["summary"]
    assert stage["overall"]["paired_score"] > 0.5
    assert stage["mean_game_margin_delta"] > 0
    assert stage["hard_failures"] == 0
    assert stage["overall"]["wilson_low"] <= 0.5
    registry = json.loads((
        ROOT / "src/agent/experiments/prereg/seed_registry.json"
    ).read_text(encoding="utf-8"))
    promotion = registry["reserved_future_blocks"]["pipe7_r95_ablation"][
        "pipe7_promotion_h2h"
    ]
    assert promotion["sealed_unread"] is True
    assert promotion["closed"] is True
