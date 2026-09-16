import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_overflow_quote_order.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_overflow_quote_order.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_overflow_quote_order", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def suffix_namespace(parent_overflow):
    def parent_agent(observation, configuration=None):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    parent_agent.telemetry = {}
    namespace = {
        "agent": parent_agent,
        "_r148_overflow": parent_overflow,
        "_r37_market_price": lambda item, inventory: {
            "WHEAT": 100 - inventory,
            "MILK": 80 - inventory,
            "EGG": 80 - inventory,
        }[item],
        "_R148_PENDING": {},
    }
    exec(load_tool()._SUFFIX, namespace)
    return namespace


def test_candidate_build_preserves_exact_parent_prefix_and_compiles(tmp_path):
    tool = load_tool()
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = card["controls"]["mechanism_control"]
    output = tmp_path / "candidate.py"
    built = tool.build_candidate(
        ROOT / parent["source"], output, parent["source_sha256"]
    )
    source = output.read_text(encoding="utf-8")
    marker = source.index(tool.MARKER)
    prefix = source[:marker].rstrip("\n") + "\n"
    assert tool.common.sha256_bytes(prefix.encode()) == parent["source_sha256"]
    assert built["candidate_sha256"] == tool.common.file_sha256(output)
    compile(source, str(output), "exec")


def test_suffix_wraps_only_r148_overflow():
    suffix = load_tool()._SUFFIX
    assert "_OQ_PARENT_OVERFLOW = _r148_overflow" in suffix
    assert "def _r148_overflow(obs, action):" in suffix
    assert "_OQ_PARENT_AGENT = agent" in suffix
    assert "def _r148_atomic" not in suffix
    assert "def _r37_market_price" not in suffix


def test_attribution_requires_fields_prefix_and_complete_order_multiset_parity():
    tool = load_tool()
    parent = {
        "farmer": ["PASS"],
        "hands": [["HARVEST", 1]],
        "market": [["HIRE"], ["SELL", "WHEAT", 2], ["SELL", "MILK", 1]],
    }
    candidate = {
        "farmer": ["PASS"],
        "hands": [["HARVEST", 1]],
        "market": [["HIRE"], ["SELL", "MILK", 1], ["SELL", "WHEAT", 2]],
    }
    check = tool.attribution(candidate, parent, {"prefix_len": 1})
    assert check == {
        "fields_equal": True,
        "prefix_equal": True,
        "multiset_equal": True,
        "suffix_is_sell": True,
        "valid": True,
    }
    candidate["market"][-1][2] = 1
    assert tool.attribution(candidate, parent, {"prefix_len": 1})["valid"] is False


def test_revenue_uses_public_inventory_plus_fixed_own_prefix_units():
    namespace = suffix_namespace(lambda obs, action: action)
    obs = {"market": {"inventory": {"WHEAT": 10}}}
    order = ["SELL", "WHEAT", 2]
    prefix = [["SELL", "WHEAT", 3], ["SELL", "MILK", 9]]
    assert namespace["_oq_revenue"](obs, order, prefix) == (100 - 13) + (100 - 14)


def test_eligible_suffix_reorders_by_revenue_with_stable_ties():
    parent_result = {
        "farmer": ["PASS"],
        "hands": [],
        "market": [
            ["HIRE"],
            ["SELL", "MILK", 1],
            ["SELL", "WHEAT", 1],
            ["SELL", "EGG", 1],
        ],
    }
    namespace = suffix_namespace(lambda obs, action: parent_result)
    namespace["_R148_PENDING"][0] = (24, {"WHEAT": 4})
    obs = {
        "step": 23,
        "player": 0,
        "market": {"inventory": {"WHEAT": 0, "MILK": 0, "EGG": 0}},
    }
    original = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    result = namespace["_r148_overflow"](obs, original)
    assert result["market"] == [
        ["HIRE"],
        ["SELL", "WHEAT", 1],
        ["SELL", "MILK", 1],
        ["SELL", "EGG", 1],
    ]
    assert namespace["_OQ_REPORT"]["oq_reordered_turns"] == 1
    assert namespace["_OQ_REPORT"]["oq_events"][0]["expected_warehouse"] == {"WHEAT": 4}


def test_noneligible_parent_result_is_exact_noop():
    parent_result = {
        "farmer": ["PASS"], "hands": [],
        "market": [["HIRE"], ["SELL", "WHEAT", 2]],
    }
    namespace = suffix_namespace(lambda obs, action: parent_result)
    obs = {"step": 23, "player": 0, "market": {"inventory": {"WHEAT": 0}}}
    original = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    assert namespace["_r148_overflow"](obs, original) is parent_result
    assert namespace["_OQ_REPORT"]["oq_multi_product_triggers"] == 0


def test_instrumentation_failure_closes_all_outcome_blocks():
    result = json.loads((
        ROOT / "src/agent/experiments/results/pipe7_overflow_quote_order/instrumentation.json"
    ).read_text(encoding="utf-8"))
    summary = result["summary"]
    assert summary["games"] == summary["done_done"] == 24
    assert summary["hard_failures"] == summary["oq_errors"] == 0
    assert summary["multi_product_triggers"] == 0
    assert summary["same_protocol_action_differences"] == 0
    registry = json.loads((
        ROOT / "src/agent/experiments/prereg/seed_registry.json"
    ).read_text(encoding="utf-8"))
    allocation = registry["reserved_future_blocks"]["pipe7_overflow_quote_order"]
    for block in ("stage_p_train", "stage_p_validation", "stage_s_holdout",
                  "pipe7_promotion_h2h"):
        assert allocation[block]["sealed_unread"] is True
        assert allocation[block]["closed"] is True
