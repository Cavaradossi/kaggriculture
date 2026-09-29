import subprocess
import sys
from pathlib import Path

from tools.check_seed_band_free import band_verdict, load_pending, main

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


def test_rows_on_disk_or_a_pending_claim_refuse_with_or_without_the_strict_flag():
    """Consumed seeds are a fact about the world, not a policy the caller has to opt into.

    `--strict` gates on `CACHE_UNREADABLE`, which is a missing instrument. A band that already holds
    rows, or that the pending list says holds rows, is burned either way: reporting FREE over 168
    played games is how a "second independent band replication" becomes the same seeds twice.
    """
    for strict in (False, True):
        assert band_verdict(foreign=0, own=0, strict=strict, played=2656) == "SEEDS_ALREADY_PLAYED"
        assert band_verdict(foreign=0, own=0, strict=strict,
                            played=0, pending_rows=64) == "PENDING_CONSUMED"
    assert band_verdict(foreign=1, own=0, strict=False, played=4) == "BLOCKED"
    # None means the cache was unreachable, which is not the same observation as zero rows.
    assert band_verdict(foreign=0, own=0, strict=False, played=None) == "FREE"


def _bare_checkout(tmp_path):
    registry = tmp_path / "src/agent/experiments/prereg"
    registry.mkdir(parents=True)
    (registry / "seed_registry.json").write_text('{"do_not_reuse": []}', encoding="utf-8")
    return registry


def test_a_band_with_rows_in_the_cache_is_not_offered_as_free_without_strict(tmp_path, capsys):
    _bare_checkout(tmp_path)
    cache = tmp_path / ".research/oss_reproduce_20260921/ladder"
    cache.mkdir(parents=True)
    (cache / "aaaaaaaaaaaa__bbbbbbbbbbbb__7103__0.json").write_text("{}", encoding="utf-8")

    code = main(["--band", "7100-7115", "--no-refs", "--no-worktrees", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1
    assert "SEEDS_ALREADY_PLAYED" in out and "FREE" not in out


def test_a_band_listed_as_consumed_but_unregistered_is_not_offered_as_free(tmp_path, capsys):
    """The pending list exists for bands a probe burned without writing ladder rows."""
    _bare_checkout(tmp_path)
    pending = tmp_path / "replay_catalog/references"
    pending.mkdir(parents=True)
    (pending / "seed-bands-consumed-pending.json").write_text(
        '{"bands": [{"band": "7100-7115", "runs": "the probe that already used it",'
        ' "games": 64}]}', encoding="utf-8")

    code = main(["--band", "7100-7115", "--no-refs", "--no-worktrees", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1
    assert "PENDING_CONSUMED" in out and "FREE" not in out


def test_the_tracked_pending_list_is_readable_bands():
    """Free text in that file must not become a claim, and a real band must not be silently dropped."""
    bands = load_pending(ROOT / "replay_catalog/references/seed-bands-consumed-pending.json")
    assert (9300, 9427) in bands
    assert all(isinstance(lo, int) and isinstance(hi, int) and hi >= lo for lo, hi in bands)

