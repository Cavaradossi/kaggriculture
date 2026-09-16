import importlib.util
import json
import copy
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_r95_neutral_roundtrip.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json"

def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_r95_neutral_roundtrip", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module

def suffix_namespace(trimmed_action):
    def parent_agent(observation, configuration=None):
        return {"farmer": ["PASS"], "hands": [], "market": []}
    parent_agent.telemetry = {}
    namespace = {
        "agent": parent_agent,
        "_r95_replenish": lambda obs, action: deepcopy(trimmed_action),
        "_r37_market_price": lambda item, inventory: 10 + abs(inventory),
        "_PLANNER_NS": {
            "_clone_state": lambda farm, private: (deepcopy(farm), deepcopy(private)),
            "_apply_unit_action": lambda *args: None,
        },
        "deepcopy": deepcopy,
        "copy": copy,
    }
    exec(load_tool()._SUFFIX, namespace)
    return namespace

def observation(shed=None, cash=1000):
    return {
        "step": 252, "player": 0,
        "farms": [{"money": cash}],
        "private": {"shed": shed or {}, "inventories": []},
        "market": {"inventory": {"WHEAT": 20}},
    }

def test_builder_preserves_exact_parent_prefix_and_compiles(tmp_path):
    tool = load_tool(); card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = card["controls"]["mechanism_control"]
    output = tmp_path / "candidate.py"
    built = tool.build_candidate(ROOT / parent["source"], output, parent["source_sha256"])
    source = output.read_text(encoding="utf-8"); marker = source.index(tool.MARKER)
    prefix = source[:marker].rstrip("\n") + "\n"
    assert tool.common.sha256_bytes(prefix.encode()) == parent["source_sha256"]
    assert built["candidate_sha256"] == tool.common.file_sha256(output)
    compile(source, str(output), "exec")

def test_suffix_wraps_r95_and_has_fail_closed_certificate():
    suffix = load_tool()._SUFFIX
    assert "_RT_PARENT_R95 = _r95_replenish" in suffix
    assert "def _r95_replenish(obs, action):" in suffix
    assert "parent_final != candidate_final" in suffix
    assert "return trimmed" in suffix
    assert "['SELL', 'WHEAT', removed]" in suffix

def test_simulator_is_limited_to_wheat_market_and_checks_execution():
    suffix = load_tool()._SUFFIX
    assert "order[:2] not in (['BUY_PRODUCT', 'WHEAT'], ['SELL', 'WHEAT'])" in suffix
    assert "cash < price" in suffix
    assert "sum(shed.values()) >= 100" in suffix
    assert "shed.get('WHEAT', 0) <= 0" in suffix

def test_microcertificate_accepts_exact_buy_sell_neutralization():
    trimmed = {"farmer": ["PASS"], "hands": [],
               "market": [["BUY_PRODUCT", "WHEAT", 2]]}
    namespace = suffix_namespace(trimmed)
    original = {"farmer": ["PASS"], "hands": [],
                "market": [["BUY_PRODUCT", "WHEAT", 5]]}
    result = namespace["_r95_replenish"](observation(), original)
    assert result["market"] == [
        ["BUY_PRODUCT", "WHEAT", 5], ["SELL", "WHEAT", 3]
    ]
    assert namespace["_RT_REPORT"]["rt_accepted"] == 1
    assert namespace["_RT_REPORT"]["rt_units"] == 3

def test_microcertificate_rejects_unknown_non_wheat_order():
    trimmed = {"farmer": ["PASS"], "hands": [],
               "market": [["BUY_PRODUCT", "WHEAT", 2], ["HIRE"]]}
    namespace = suffix_namespace(trimmed)
    original = {"farmer": ["PASS"], "hands": [],
                "market": [["BUY_PRODUCT", "WHEAT", 5], ["HIRE"]]}
    result = namespace["_r95_replenish"](observation(), original)
    assert result == trimmed
    assert namespace["_RT_REPORT"]["rt_certificate_rejects"] == 1
    assert namespace["_RT_REPORT"]["rt_certificate_errors"] == 0

def test_microcertificate_rejects_insufficient_cash_and_full_shed():
    trimmed = {"farmer": ["PASS"], "hands": [],
               "market": [["BUY_PRODUCT", "WHEAT", 1]]}
    original = {"farmer": ["PASS"], "hands": [],
                "market": [["BUY_PRODUCT", "WHEAT", 3]]}
    low_cash = suffix_namespace(trimmed)
    assert low_cash["_r95_replenish"](observation(cash=0), original) == trimmed
    full = suffix_namespace(trimmed)
    assert full["_r95_replenish"](observation(shed={"WHEAT": 100}), original) == trimmed

def test_instrumentation_summary_clusters_by_seed():
    tool = load_tool()
    rows = [
        {"seed": 1, "status": ["DONE", "DONE"], "failure": None,
         "same_protocol_action_differences": 1, "field_difference_failures": 0,
         "telemetry": {"rt_accepted": 1, "rt_units": 2, "rt_parity_checks": 1}},
        {"seed": 1, "status": ["DONE", "DONE"], "failure": None,
         "same_protocol_action_differences": 0, "field_difference_failures": 0,
         "telemetry": {}},
    ]
    summary = tool.summarize_instrumentation(rows)
    assert summary["accepted_seed_clusters"] == 1
    assert summary["behavior_different_seed_clusters"] == 1
    assert summary["roundtrip_units"] == 2

def test_stage_s_failure_closes_direct_pipe7_promotion():
    stage = json.loads((ROOT / "src/agent/experiments/results/pipe7_r95_neutral_roundtrip/stage_s_holdout.json").read_text(encoding="utf-8"))["summary"]
    assert stage["mean_game_margin_delta"] > 0
    assert stage["hard_failures"] == 0
    assert stage["overall"]["wilson_low"] <= 0.5
    registry = json.loads((ROOT / "src/agent/experiments/prereg/seed_registry.json").read_text(encoding="utf-8"))
    promotion = registry["reserved_future_blocks"]["pipe7_r95_neutral_roundtrip"]["pipe7_promotion_h2h"]
    assert promotion["sealed_unread"] is True
    assert promotion["closed"] is True
