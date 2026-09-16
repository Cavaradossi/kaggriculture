import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_critical_path_rescue.py"
INSTRUMENTATION = (
    ROOT / "src/agent/experiments/results/pipe7_critical_path_rescue/instrumentation.json"
)


def _module():
    spec = importlib.util.spec_from_file_location("pipe7_critical_path_rescue", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_stage_summary_uses_game_margin_delta_not_own_cash_delta():
    tool = _module()
    candidate = [{
        "opponent": "x", "seed": 1, "seat": 0,
        "own_reward": 110.0, "opponent_reward": 109.0,
        "status": ["DONE", "DONE"], "failure": None, "telemetry": {},
    }]
    parent = [{
        "opponent": "x", "seed": 1, "seat": 0,
        "own_reward": 100.0, "opponent_reward": 90.0,
        "status": ["DONE", "DONE"], "failure": None, "telemetry": {},
    }]
    summary = tool.summarize_stage(candidate, parent)
    # Candidate own cash is higher, but its game margin is 1 instead of 10.
    assert summary["paired_rows"][0]["game_margin_delta"] == -9.0
    assert summary["paired_rows"][0]["outcome"] == 0.0
    assert summary["overall"]["losses"] == 1


def test_instrumentation_passes_preregistered_first_gate():
    result = json.loads(INSTRUMENTATION.read_text(encoding="utf-8"))
    summary = result["summary"]
    assert result["seeds"] == [5600, 5601, 5602, 5603]
    assert summary["rows"] == 24
    assert summary["failures"] == 0
    assert summary["eligible_seed_clusters"] == 4
    assert summary["accepted_seed_clusters"] == 4
    assert summary["cp_shadow_valid"] > 0
    assert summary["cp_errors"] == 0
    assert summary["cp_certificate_errors"] == 0


def test_failed_first_instrumentation_attempt_is_preserved():
    path = (ROOT / "src/agent/experiments/results/pipe7_critical_path_rescue/"
            "instrumentation_attempt1_runtime_failure.json")
    result = json.loads(path.read_text(encoding="utf-8"))
    assert result["summary"]["failures"] == 24
    assert all(row["failure"] for row in result["rows"])


def test_stage_p_failure_closes_later_blocks():
    result_path = (ROOT / "src/agent/experiments/results/pipe7_critical_path_rescue/"
                   "decision.json")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert result["decision"] == "DECIDED_REJECT_INVALID_PARENT_SHADOW_AND_STAGE_P_WORSE"
    assert result["stage_p_train"]["seed_clusters"] == "2W/0D/6L"
    assert result["stage_p_train"]["paired_score"] < 0.5
    registry = json.loads((
        ROOT / "src/agent/experiments/prereg/seed_registry.json"
    ).read_text(encoding="utf-8"))
    allocation = registry["consumed_allocations"]["pipe7_critical_path_rescue"]
    assert allocation["stage_p_validation"]["sealed_unread"] is True
    assert allocation["stage_p_validation"]["closed"] is True
    assert allocation["stage_s_holdout"]["sealed_unread"] is True
    assert allocation["pipe7_promotion_h2h"]["sealed_unread"] is True
