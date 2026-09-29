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
    make_cache(tmp_path)
    code = main(["--band", "5000-5060", "--strict", "--no-refs", "--no-worktrees",
                 "--root", str(tmp_path)])
    assert code == 3
    assert "CLAIMED_HERE_ONLY" in capsys.readouterr().out


LADDER = ".research/oss_reproduce_20260921/ladder"


def make_cache(root, rows=()):
    """Create the ladder cache under a fixture root, optionally with played rows.

    Without this the fixture has no cache at all, which is exactly the state strict mode now refuses.
    """
    cache = root / LADDER
    cache.mkdir(parents=True, exist_ok=True)
    for seed, seat in rows:
        (cache / f"aaa111222333__bbb444555666__{seed}__{seat}.json").write_text("{}", encoding="utf-8")
    return cache


def empty_registry(root):
    registry = root / "src/agent/experiments/prereg"
    registry.mkdir(parents=True)
    (registry / "seed_registry.json").write_text('{"do_not_reuse": []}', encoding="utf-8")


def test_strict_mode_refuses_a_band_that_already_has_played_rows(tmp_path, capsys):
    """The row count used to be printed and then ignored, so a band with 3,078 games read FREE with exit 0."""
    empty_registry(tmp_path)
    make_cache(tmp_path, rows=[(5000, 0), (5000, 1), (5001, 0)])
    code = main(["--band", "5000-5060", "--strict", "--no-refs", "--no-worktrees",
                 "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1
    assert "SEEDS_ALREADY_PLAYED" in out
    assert "rows already in the ladder cache: 3" in out


def test_strict_mode_refuses_when_it_cannot_see_the_cache_at_all(tmp_path, capsys):
    """Unknown is not free: an unreachable cache cannot prove the band is unused."""
    empty_registry(tmp_path)
    code = main(["--band", "5000-5060", "--strict", "--no-refs", "--no-worktrees",
                 "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1
    assert "CACHE_UNREADABLE" in out
    assert "unknown (set KAG_OSS_LADDER_ROOT)" in out


def test_without_strict_the_row_count_stays_informational(tmp_path, capsys):
    """The loose reading is what older prose records used; this change must not retroactively red them."""
    empty_registry(tmp_path)
    make_cache(tmp_path, rows=[(5000, 0)])
    code = main(["--band", "5000-5060", "--no-refs", "--no-worktrees", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "FREE" in out and "rows already in the ladder cache: 1" in out


def test_rows_outside_the_band_do_not_make_it_taken(tmp_path, capsys):
    empty_registry(tmp_path)
    make_cache(tmp_path, rows=[(6000, 0), (6001, 1)])
    code = main(["--band", "5000-5060", "--strict", "--no-refs", "--no-worktrees",
                 "--root", str(tmp_path)])
    capsys.readouterr()
    assert code == 0
