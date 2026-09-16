import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_joint_terminal_assignment.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json"


def _module():
    spec = importlib.util.spec_from_file_location("pipe7_joint_terminal_assignment", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_builder_keeps_exact_canonical_parent_prefix(tmp_path):
    tool = _module()
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = card["controls"]["mechanism_control"]
    output = tmp_path / "candidate.py"
    result = tool.build_candidate(ROOT / parent["source"], output, parent["source_sha256"])
    source = output.read_text(encoding="utf-8")
    marker = source.index(tool.MARKER)
    prefix = source[:marker].rstrip("\n") + "\n"
    assert tool.sha256_bytes(prefix.encode()) == parent["source_sha256"]
    assert result["candidate_sha256"] == tool.file_sha256(output)


def test_summary_clusters_seats_by_seed():
    tool = _module()
    rows = [
        {"seed": 1, "outcome": 1.0}, {"seed": 1, "outcome": 0.0},
        {"seed": 2, "outcome": 1.0}, {"seed": 2, "outcome": 1.0},
    ]
    summary = tool.cluster_summary(rows)
    assert summary["n"] == 2
    assert summary["wins"] == 1
    assert summary["draws"] == 1
    assert summary["paired_score"] == 0.75
