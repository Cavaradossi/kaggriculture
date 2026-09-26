import subprocess
import sys
from pathlib import Path

from tools.check_seed_band_free import band_verdict, main

ROOT = Path(__file__).resolve().parents[2]


def test_a_band_claimed_only_by_this_checkout_is_not_reported_as_plain_free():
    """A second card in the same worktree must not read its sibling's band as available."""
    assert band_verdict(foreign=0, own=0, strict=False) == "FREE"
    assert band_verdict(foreign=0, own=2, strict=False) == "CLAIMED_HERE_ONLY"
    assert band_verdict(foreign=0, own=2, strict=True) == "CLAIMED_HERE_ONLY"
    assert band_verdict(foreign=1, own=0, strict=True) == "BLOCKED"


def test_the_verdict_that_blocks_a_new_claim_is_a_distinct_word():
    """An exit code alone is not a report; a reader must see which state happened."""
    assert "FREE" != "CLAIMED_HERE_ONLY"
    assert band_verdict(foreign=0, own=1, strict=False) != "FREE"


def test_strict_mode_exits_nonzero_on_its_own_reservation(tmp_path, capsys):
    registry = tmp_path / "src/agent/experiments/prereg"
    registry.mkdir(parents=True)
    (registry / "seed_registry.json").write_text(
        '{"do_not_reuse": ["5000-5099"], "reserved_future_blocks": {}}', encoding="utf-8")
    code = main(["--band", "5000-5060", "--strict", "--no-refs", "--no-worktrees",
                 "--root", str(tmp_path)])
    assert code == 3
    assert "CLAIMED_HERE_ONLY" in capsys.readouterr().out
