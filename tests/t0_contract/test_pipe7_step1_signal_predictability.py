import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_step1_signal_predictability.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("signal_tool", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_audit_stops_at_first_compile_failure(tmp_path):
    tool = load_tool()
    good = tmp_path / "good.py"
    bad = tmp_path / "bad.py"
    good.write_text("def agent(o, c=None): return {}\n", encoding="utf-8")
    bad.write_text("def agent(:\n", encoding="utf-8")
    prereg = {"card_id": "X", "data": {"source_manifest": []}}
    for path in (good, bad):
        prereg["data"]["source_manifest"].append({
            "path": path.name,
            "split": "train",
            "source_sha256": tool.hashlib.sha256(tool.canonical_bytes(path)).hexdigest(),
        })
    result = tool.audit(prereg, tmp_path)
    assert result["all_sources_ready"] is False
    assert len(result["rows"]) == 2
    assert result["rows"][0]["compile_ok"] is True
    assert result["rows"][1]["compile_ok"] is False
    assert result["seeds_read"] == []


def test_source_audit_hashes_canonical_bytes_but_compiles_raw_text(tmp_path):
    tool = load_tool()
    source = tmp_path / "continuation.py"
    source.write_bytes(b"if True and \\\r\n\r\n    False:\r\n    pass\r\n")
    prereg = {"card_id": "X", "data": {"source_manifest": [{
        "path": source.name, "split": "train",
        "source_sha256": tool.hashlib.sha256(tool.canonical_bytes(source)).hexdigest(),
    }]}}
    result = tool.audit(prereg, tmp_path)
    assert result["rows"][0]["hash_match"] is True
    assert result["rows"][0]["compile_ok"] is False


def test_real_prereg_keeps_seed_blocks_sealed_before_source_gate():
    card = json.loads((ROOT / "src/agent/experiments/prereg/pipe7_step1_signal_predictability.json")
                      .read_text(encoding="utf-8"))
    assert card["data"]["train_seeds"] == [5732, 5733, 5734, 5735]
    assert card["gates"]["instrumentation"].startswith("All 21 source hashes match")
