import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/tape_fork_trigger_census.py"
PREREG = ROOT / "src/agent/experiments/prereg/tape_fork_trigger_census.json"
RESULT = ROOT / "src/agent/experiments/results/tape_fork_trigger_census/survey.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("tape_fork_trigger_census", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_resolve_opponents_checks_hashes():
    tool = load_tool()
    data = json.loads(PREREG.read_text(encoding="utf-8"))
    opponents = tool.resolve_opponents(data)
    assert set(opponents) == {"tschinkel_router", "king_buy30", "two_coins"}


def test_summarize_rows_groups_forks():
    tool = load_tool()
    rows = [
        {"status": ["DONE", "DONE"], "failure": None, "n_actions": 719, "seed": 1,
         "margin": 5, "forks": {"f1_pair": ["A", "B"], "f2_yarn": False,
                                  "f3_final_plan": True, "f4_count": 1},
         "route": {"plan_id": 0, "route_kind": "default_plan_0"}},
        {"status": ["DONE", "DONE"], "failure": None, "n_actions": 719, "seed": 2,
         "margin": -3, "forks": {"f1_pair": ["A", "B"], "f2_yarn": False,
                                   "f3_final_plan": True, "f4_count": 2},
         "route": {"plan_id": 0, "route_kind": "default_plan_0"}},
    ]
    summary = tool.summarize_rows(rows)
    assert summary["games"] == 2
    assert summary["done_done"] == 2
    assert summary["forks"]["F1:A|B"]["n"] == 2
    assert summary["forks"]["F1:A|B"]["margin_min"] == -3


def test_survey_result_is_clean_but_no_exact_f1_family_ready():
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    summary = result["summary"]
    assert summary["games"] == 24
    assert summary["done_done"] == 24
    assert summary["hard_failures"] == 0
    assert summary["unknown_plan0"] == 0
    exact_f1 = [value for key, value in summary["forks"].items() if key.startswith("F1:")]
    assert exact_f1
    assert max(item["seed_clusters"] for item in exact_f1) == 1
