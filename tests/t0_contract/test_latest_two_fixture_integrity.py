"""Pinned latest-two research fixtures must retain their recorded identity."""
from pathlib import Path

from tools.isolated_file_agent import fingerprint_vs_pass
from tools.opponent_shelf import sha256_file


ROOT = Path(__file__).resolve().parents[2]
TWO_COINS = ROOT / "tests/fixtures/opponents/oss-two-coins-lb-2650"


def test_two_coins_fixture_matches_recorded_uploaded_identity():
    assert sha256_file(TWO_COINS / "main.py") == (
        "e61ca270c3b45b8ffdda76d1c9365537095d46e89c799edca7dab30dd7d7d977"
    )
    assert sha256_file(TWO_COINS / "actions.json") == (
        "17d503f2fd20d59f9c0f14024d1e74a8add8bb9b5561d4d908b45deecb5495ef"
    )
    result = fingerprint_vs_pass(str(TWO_COINS / "main.py"))
    assert result == {
        "seed": 0,
        "status": "DONE",
        "error": None,
        "digest": "1c5e277a2f169fdae02cb33d64b9b85dee8a72c2a7ad627635392bc04d8f3e7c",
        "steps": 720,
        "reward": 195817.0,
    }
