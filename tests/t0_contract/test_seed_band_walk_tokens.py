"""Check the seed-band walk's token reading.

The walk is what stands between two cards spending the same seeds, so both directions matter: a
nine-digit Kaggle episode seed that merely starts with a candidate number must not block
registration, and a real reference to a candidate seed must still block it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.mission_chain_seed_walk import scan  # noqa: E402

CANDIDATE = set(range(1651000, 1651052))


def _document(tmp_path, name, payload):
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def test_a_longer_seed_value_does_not_register_its_own_prefix(tmp_path):
    path = _document(tmp_path, "replay.json", {"episodes": [{"seed": 165102120},
                                                            {"seed": 165102199}]})
    assert scan([path], CANDIDATE) == {}


def test_a_real_seed_reference_still_registers(tmp_path):
    numeric = _document(tmp_path, "a.json", {"seed": 1651021})
    textual = _document(tmp_path, "b.json", {"seed_band": "1651008-1651010"})
    hits = scan([numeric, textual], CANDIDATE)
    assert "a.json" in hits[1651021]
    assert {1651008, 1651009, 1651010} <= set(hits)


def test_six_digit_data_values_outside_seed_keys_are_not_usage(tmp_path):
    path = _document(tmp_path, "c.json", {"episodes": [{"reward": 1651021,
                                                        "episode_id": 165100710}]})
    assert scan([path], CANDIDATE) == {}
