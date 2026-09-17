import hashlib
from pathlib import Path

import pytest

from tools.pipe7_commitment_finance_scan import OPTIONS, build_candidate, compiled_suffix


ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / "src/agent/experiments/results/oss_late_v45_screen/pipe7_repaired_main.py"
PARENT_SHA = "5f558cd39f30a4ef3425a7bc0baf97e4787e1a26248edc554cbafb2fde8b95d0"


def test_options_match_preregistered_finite_menu():
    assert OPTIONS == (
        "parent_continuation",
        "parent_due_order",
        "current_marginal_quote_order",
        "overflow_then_parent_due_order",
    )


def test_unknown_option_is_rejected():
    with pytest.raises(ValueError):
        compiled_suffix("posthoc")


def test_suffix_has_no_assertions_or_external_io():
    suffix = compiled_suffix("parent_due_order")
    for forbidden in ("assert ", "open(", "requests", "subprocess", "socket"):
        assert forbidden not in suffix
    assert "_PCF_OPTION = 'parent_due_order'" in suffix
    assert "# SELF-DEVELOPED PIPE7 COMMITMENT-FINANCE SCAN" in suffix


@pytest.mark.skipif(not PARENT.exists(), reason="local repaired Pipe7 source is optional")
def test_builder_preserves_exact_parent_prefix(tmp_path):
    assert hashlib.sha256(PARENT.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == PARENT_SHA
    output = tmp_path / "main.py"
    result = build_candidate(PARENT, output, "parent_continuation")
    source = output.read_bytes()
    marker = source.index(b"# SELF-DEVELOPED PIPE7 COMMITMENT-FINANCE SCAN")

    assert source[:marker].endswith(b"\n")
    assert hashlib.sha256(source[:marker][:-1]).hexdigest() == PARENT_SHA
    assert result["parent_sha256"] == PARENT_SHA
    decoded = source.decode("utf-8")
    assert "_PCF_OPTION = 'parent_continuation'" in decoded
    compile(decoded, str(output), "exec")
