import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_critical_bundle_swap.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_critical_bundle_swap.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_critical_bundle_swap", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_candidate_build_preserves_parent_prefix_and_compiles(tmp_path):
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
    assert tool.joint.sha256_bytes(parent_text.encode()) == built["parent_sha256"]
    assert "# SELF-DEVELOPED PIPE7 CRITICAL BUNDLE SWAP" in source
    compile(source, str(output), "exec")


def test_generated_code_bounds_before_simulation():
    tool = load_tool()
    suffix = tool._CRITICAL_SWAP_SUFFIX
    assert "for first in range(n)" in suffix
    assert "for second in range(first + 1, n)" in suffix
    assert "bound = n * (n - 1) // 2" in suffix
    assert "if len(candidates) > bound" in suffix
    assert "for _, first, second, left, right, trial in candidates" in suffix
    assert "pending[:96]" not in suffix


def test_certificate_marks_shared_prices_out_of_scope():
    suffix = load_tool()._CRITICAL_SWAP_SUFFIX
    assert "'shared_prices_simulated': False" in suffix
    assert "_jt_certify(base, evaluated, {first, second})" in suffix
    assert "joint_parent_actions=parent_actions" in suffix
