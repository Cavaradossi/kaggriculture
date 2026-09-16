import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_r95_r97_event_attribution.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_r97_event_attribution.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_r95_r97_event_attribution", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def action(quantity):
    return {"farmer": ["PASS"], "hands": [],
            "market": [["BUY_PRODUCT", "WHEAT", quantity]]}


def observation(step=252):
    return {"step": step, "player": 0,
            "private": {"shed": {"WHEAT": 4}},
            "market": {"inventory": {"WHEAT": 20}}}


def suffix_namespace(mode):
    def base_agent(obs, configuration=None):
        return action(5)
    base_agent.telemetry = {"errors": 0}
    values = {
        "agent": base_agent,
        "_r95_replenish": lambda obs, before: action(2),
        "_r97_supply": lambda obs, before: action(8),
        "copy": copy,
    }
    exec(load_tool()._suffix(mode), values)
    return values


def test_builder_pins_both_frozen_lineages_and_compiles(tmp_path):
    tool = load_tool()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    parent_output = tmp_path / "parent.py"
    ablation_output = tmp_path / "ablation.py"
    result = tool.build_sources(prereg, parent_output, ablation_output)
    assert result["frozen_parent"]["canonical_sha256"] == prereg["controls"]["pipe7_parent"]["canonical_sha256"]
    assert result["frozen_ablation"]["canonical_sha256"] == prereg["controls"]["r95_ablation"]["canonical_sha256"]
    for output in (parent_output, ablation_output):
        source = output.read_text(encoding="utf-8")
        assert tool.MARKER in source
        compile(source, str(output), "exec")


def test_registered_opponent_hashes_use_canonical_source_bytes():
    tool = load_tool()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    for meta in prereg["data"]["heterogeneous_opponents"].values():
        path = ROOT / meta["path"]
        assert tool.common.sha256_bytes(tool.common.canonical_bytes(path)) == meta["source_sha256"]


def test_parent_wrapper_logs_actual_trim_and_returns_exact_result():
    values = suffix_namespace("parent")
    result = values["_r95_replenish"](observation(), action(5))
    assert result == action(2)
    assert values["_JOIN_REPORT"]["join_r95_events"] == [{
        "step": 252, "units": 3, "kind": "actual_parent_trim",
        "shed_wheat": 4, "market_inventory": 20,
    }]


def test_ablation_helper_logs_hypothetical_but_returns_original_action():
    values = suffix_namespace("ablation")
    original = action(5)
    result = values["_join_hypothetical_r95"](observation(), original)
    assert result is original
    assert values["_JOIN_REPORT"]["join_r95_events"][0]["units"] == 3
    assert values["_JOIN_REPORT"]["join_r95_events"][0]["kind"] == "hypothetical_parent_trim"


def test_r97_wrapper_logs_added_buy_and_preserves_result():
    values = suffix_namespace("parent")
    result = values["_r97_supply"](observation(step=343), action(5))
    assert result == action(8)
    assert values["_JOIN_REPORT"]["join_r97_events"] == [{
        "step": 343, "units": 3, "shed_wheat": 4, "market_inventory": 20,
    }]


def row(lineage, block, seed, r95, r97, opponent="a"):
    return {
        "lineage": lineage, "block": block, "opponent": opponent,
        "seed": seed, "seat": 0, "status": ["DONE", "DONE"],
        "failure": None, "identity_difference_steps": [],
        "base_errors": 0, "attribution_errors": 0,
        "r95_events": [{"step": 252, "units": r95}] if r95 else [],
        "r97_events": [{"step": 343, "units": r97}] if r97 else [],
    }


def test_summary_applies_block_temporal_and_opponent_rule():
    tool = load_tool()
    rows = []
    for index, block in enumerate(("stage_p_train", "stage_p_validation", "stage_s_holdout")):
        for opponent in ("a", "b"):
            rows += [row("parent", block, index, 5, 4, opponent),
                     row("ablation", block, index, 5, 1, opponent)]
    summary, paired = tool.summarize(rows)
    assert len(paired) == 6
    assert summary["hard_failures"] == 0
    assert summary["positive_delta_temporal_failures"] == 0
    assert summary["decision"] == "SUPPORTS_EVENT_LINK"


def test_summary_fails_identity_before_interpretation():
    tool = load_tool()
    rows = [row("parent", "stage_p_train", 1, 5, 4),
            row("ablation", "stage_p_train", 1, 5, 1)]
    rows[0]["identity_difference_steps"] = [10]
    summary, _ = tool.summarize(rows)
    assert summary["hard_failures"] == 1
    assert summary["decision"] == "MIXED_DIAGNOSTIC"
