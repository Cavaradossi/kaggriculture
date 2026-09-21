"""The walk is named for the central ledger, so it has to actually read it.

Each case here is one shape the ledger really uses. The first two used to be invisible to the tool,
which is how a band a decided card already played could come back as a clean candidate. The last case
keeps the channel rule intact: the fix widens which files and keys count as seed usage, not how a bare
number is treated.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.mission_chain_seed_walk import scan  # noqa: E402


def write(path, document):
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def candidate(low, high):
    return set(range(low, high + 1))


def test_do_not_reuse_strings_block_a_band_even_though_the_key_names_no_seed(tmp_path):
    ledger = write(tmp_path / "seed_registry.json",
                   {"do_not_reuse": ["1200000-1200031"], "campaign": "whatever"})
    hits = scan([], candidate(1200000, 1200031), ledger=ledger)
    assert len(hits) == 32
    assert all("do_not_reuse" in source for source in hits.values())


def test_a_ledger_allocation_written_as_lo_and_hi_blocks_its_band(tmp_path):
    ledger = write(tmp_path / "seed_registry.json",
                   {"consumed_allocations": {"some_card": {"train": {"lo": 4400, "hi": 4411}}}})
    hits = scan([], candidate(4400, 4411), ledger=ledger)
    assert len(hits) == 12
    assert all("ledger allocation" in source for source in hits.values())


def test_a_band_written_as_lo_and_hi_under_a_seed_key_blocks_the_band(tmp_path):
    card = write(tmp_path / "card.json", {"prereg": {"seeds": {"lo": 950000, "hi": 950047}}})
    hits = scan([card], candidate(950000, 950005), ledger=str(tmp_path / "absent.json"))
    assert len(hits) == 6
    assert all("(lo-hi band)" in source for source in hits.values())


def test_a_bare_number_under_a_foreign_key_still_does_not_count(tmp_path):
    card = write(tmp_path / "card.json",
                 {"observations": [{"cash": 1200005, "episode_id": 1200031,
                                    "episode_steps": 1200047}]})
    hits = scan([card], candidate(1200000, 1200063), ledger=str(tmp_path / "absent.json"))
    assert hits == {}


def test_a_nine_digit_episode_seed_does_not_register_as_its_own_six_digit_prefix(tmp_path):
    card = write(tmp_path / "card.json", {"seeds": [260906031]})
    hits = scan([card], candidate(260906, 260907), ledger=str(tmp_path / "absent.json"))
    assert hits == {}
