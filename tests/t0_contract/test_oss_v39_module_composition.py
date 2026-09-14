from pathlib import Path
import ast

import pytest

from tools.oss_v39_module_composition import build_candidates, replace_opening
from tools import oss_v39_module_composition as composition


ROOT = Path(__file__).resolve().parents[2]
V39 = (
    ROOT / ".research" / "open_source" / "extracted_agents" / "v39" / "main.py"
)
V41 = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "ahmedberatozer__kaggriculture-v41-review-candidate" / "main.py"
)


def _require_extracted_sources():
    if not V39.exists() or not V41.exists():
        pytest.skip("gitignored OSS extraction is unavailable")


def test_composition_has_five_ablation_arms_and_named_boundaries():
    _require_extracted_sources()
    candidates = build_candidates(
        V39.read_text(encoding="utf-8"),
        V41.read_text(encoding="utf-8"),
    )
    assert set(candidates) == {
        "A_v39_parent",
        "B_funded_atomic_opening",
        "C_grain_priority",
        "D_service_credit",
        "E_opening_grain_service_credit",
    }
    assert candidates["A_v39_parent"][1] == []
    assert candidates["B_funded_atomic_opening"][1] == ["opening_v41", "r124"]
    assert candidates["C_grain_priority"][1] == ["r127"]
    assert candidates["D_service_credit"][1] == ["r127", "r128"]
    assert candidates["E_opening_grain_service_credit"][1] == [
        "opening_v41",
        "r124",
        "r127",
        "r128",
    ]


def test_composition_does_not_copy_v41_wholesale_or_actions_payload():
    _require_extracted_sources()
    candidates = build_candidates(
        V39.read_text(encoding="utf-8"),
        V41.read_text(encoding="utf-8"),
    )
    v41 = V41.read_text(encoding="utf-8")
    for source, _modules in candidates.values():
        assert source != v41
        assert "open('actions.json'" not in source
        assert 'open("actions.json"' not in source


def test_real_candidates_compile_without_duplicating_parent_functions():
    _require_extracted_sources()
    from collections import Counter
    candidates = build_candidates(V39.read_text(encoding="utf-8"), V41.read_text(encoding="utf-8"))
    definitions = {}
    for name, (source, _modules) in candidates.items():
        compile(source, name, "exec")
        definitions[name] = Counter(node.name for node in ast.parse(source).body if isinstance(node, ast.FunctionDef))
    parent = definitions["A_v39_parent"]
    for name in ("B_funded_atomic_opening", "E_opening_grain_service_credit"):
        assert definitions[name]["_r124_atomic"] == 1
        assert all(definitions[name][function] == count for function, count in parent.items() if function != "agent")


def test_cli_refuses_to_overwrite_observed_candidates(tmp_path, monkeypatch):
    monkeypatch.setattr(composition, "ROOT", tmp_path)
    output = tmp_path / ".research" / "observed"
    output.mkdir(parents=True)
    evidence = output / "manifest.json"
    evidence.write_text("original evidence", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["assembler", "--out", str(output)])
    with pytest.raises(FileExistsError, match="prior evidence"):
        composition.main()
    assert evidence.read_text(encoding="utf-8") == "original evidence"


def test_opening_replacement_is_bounded_before_r124_wrapper():
    parent = (
        "header\n"
        "_R42_OPENING=[['BUY_PRODUCT', 'WHEAT', 13], ['SELL', 'WHEAT', 30]]\n"
        "for _r42_tape in _ROUTES.values():\n"
        "    _r42_tape[0]=dict(_r42_tape[0],market=[list(o) for o in _R42_OPENING])\n"
        "del _r42_tape\n"
        "tail\n"
    )
    source = (
        "prefix\n"
        "_R42_OPENING=[['BUY_PRODUCT', 'WHEAT', 5], ['SELL', 'WHEAT', 60]]\n"
        "for _r42_tape in _ROUTES.values():\n"
        "    _r42_tape[0]=dict(_r42_tape[0],market=[list(o) for o in _R42_OPENING])\n"
        "del _r42_tape\n"
        "intervening V39 wrappers must not be copied\n"
        '"""Original funded planting and first-dawn labor contract.\n'
        "r124 wrapper body\n"
    )
    result = replace_opening(parent, source)
    assert result.count("_R42_OPENING=[") == 1
    assert "intervening V39 wrappers" not in result
    assert '"""Original funded planting' not in result
    assert "r124 wrapper body" not in result
    assert "WHEAT', 5" in result


def test_opening_replacement_rejects_missing_or_malformed_source():
    valid = (
        "_R42_OPENING=[['BUY_PRODUCT', 'WHEAT', 5]]\n"
        "for _r42_tape in _ROUTES.values():\n"
        "    _r42_tape[0]=dict(_r42_tape[0],market=[list(o) for o in _R42_OPENING])\n"
        "del _r42_tape\n"
    )
    with pytest.raises(ValueError, match="V41 opening block"):
        replace_opening(valid, "_R42_OPENING=[]\n")
    with pytest.raises(ValueError, match="V39 opening block"):
        replace_opening("parent without opening\n", valid)


def test_synthetic_composition_keeps_r124_wrapper_once():
    opening = (
        "_R42_OPENING=[['BUY_PRODUCT', 'WHEAT', 13]]\n"
        "for _r42_tape in _ROUTES.values():\n"
        "    _r42_tape[0]=dict(_r42_tape[0],market=[list(o) for o in _R42_OPENING])\n"
        "del _r42_tape\n"
    )
    parent = "prefix\n" + opening + "suffix\n"
    source = (
        "prefix\n"
        "_R42_OPENING=[['BUY_PRODUCT', 'WHEAT', 5]]\n"
        "for _r42_tape in _ROUTES.values():\n"
        "    _r42_tape[0]=dict(_r42_tape[0],market=[list(o) for o in _R42_OPENING])\n"
        "del _r42_tape\n"
        '"""Original funded planting.\n'
        "_R124_PARENT=agent\n"
        "def agent(observation,configuration=None):\n    return _R124_PARENT(observation,configuration)\n"
        "agent=globals().pop('agent')\n"
        '"""Fund urgent grain.\n'
        "r127 body\n"
        '"""Observed-input service.\n'
        "r128 body\n"
    )
    candidates = build_candidates(parent, source)
    candidate = candidates["B_funded_atomic_opening"][0]
    assert candidate.count("_R42_OPENING=[") == 1
    assert candidate.count("_R124_PARENT=agent") == 1
    assert "r127 body" not in candidate
