import hashlib
from pathlib import Path

import pytest

from tools.v45_commitment_finance import OPTIONS, build_candidate, compiled_suffix


ROOT = Path(__file__).resolve().parents[2]
PARENT = (
    ROOT
    / ".research/open_source/extracted_agents"
    / "ahmedberatozer__kaggriculture-v45-first-turn-wheat-round-trip"
    / "capture-005md3jm/main.py"
)
PARENT_SHA = "2536d41ed5a00c75204b6350f1c76c54259c774cb065ba2a3a0072eedf210d94"


def test_options_are_exactly_the_preregistered_finite_menu():
    assert OPTIONS == (
        "parent_continuation",
        "cash_only_exact_seed_prefund",
        "financed_prefund_parent_sale_due_order",
        "financed_prefund_current_marginal_quote_order",
        "financed_prefund_overflow_then_parent_due_order",
    )


def test_unknown_option_is_rejected():
    with pytest.raises(ValueError):
        compiled_suffix("posthoc_option")


@pytest.mark.skipif(not PARENT.exists(), reason="local audited V45 capture is optional")
def test_builder_preserves_exact_parent_prefix(tmp_path):
    assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == PARENT_SHA
    output = tmp_path / "main.py"
    result = build_candidate(PARENT, output, "parent_continuation")
    source = output.read_bytes()
    marker = source.index(b"# SELF-DEVELOPED COMMITMENT-FINANCE MACRO")

    assert source[:marker].endswith(b"\n")
    assert hashlib.sha256(source[:marker][:-1]).hexdigest() == PARENT_SHA
    assert result["parent_sha256"] == PARENT_SHA
    decoded = source.decode("utf-8")
    assert "_CF_OPTION = 'parent_continuation'" in decoded
    compile(decoded, str(output), "exec")


def test_online_suffix_has_no_assertions_or_external_io():
    suffix = compiled_suffix("parent_continuation")
    assert "assert " not in suffix
    assert "open(" not in suffix
    assert "requests" not in suffix
    assert "subprocess" not in suffix
    assert "socket" not in suffix
