"""Pinned latest-two research fixtures must retain their recorded identity."""
import json
import hashlib
from pathlib import Path

from tools.isolated_file_agent import fingerprint_vs_pass
from tools.opponent_shelf import sha256_file


ROOT = Path(__file__).resolve().parents[2]
TWO_COINS = ROOT / "tests/fixtures/opponents/oss-two-coins-lb-2650"
HERD_SAFE = ROOT / "tests/fixtures/submissions/herd-safe-2700"


def test_two_coins_fixture_matches_recorded_uploaded_identity():
    assert sha256_file(TWO_COINS / "main.py") == (
        "e61ca270c3b45b8ffdda76d1c9365537095d46e89c799edca7dab30dd7d7d977"
    )
    # Git's Windows checkout may convert this JSON's CRLF, but the uploaded
    # package hash is for LF bytes.  Verify that stable normalized payload,
    # then separately verify parsed actions below.
    payload = (TWO_COINS / "actions.json").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(payload).hexdigest() == (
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


def test_latest_two_code_delta_is_only_sale_horizon():
    for name in ("main.py", "policy.py", "router.py"):
        ours = (TWO_COINS / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        herd_safe = (HERD_SAFE / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        assert ours == herd_safe
    assert json.loads((TWO_COINS / "actions.json").read_text(encoding="utf-8")) == (
        json.loads((HERD_SAFE / "actions.json").read_text(encoding="utf-8"))
    )
    assert json.loads((TWO_COINS / "settings.json").read_text(encoding="utf-8")) == {
        "sale_horizon": 2,
    }
    assert json.loads((HERD_SAFE / "settings.json").read_text(encoding="utf-8")) == {
        "sale_horizon": 3,
    }
