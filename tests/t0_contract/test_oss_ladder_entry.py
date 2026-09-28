"""Contract tests for the ladder's entry resolution.

Kaggle runs the LAST callable defined in a submission file, which is why SUB-001 was a crash on
upload and why counting layers by `def agent` produced false defects twice. `oss_ladder.one()` used to
take `module.agent`. Measured 2026-09-28: `arsgorynich/order-book-v3-response-improvement`
(`8045c8872406`) defines `agent` but its real entry is `orderbook_response_agent`, so the panel played
a function that would never have been uploaded.
"""
from __future__ import annotations

from pathlib import Path

from tools import oss_ladder as L

SOURCE = '''
def agent(obs):
    return {"move": "PASS"}


def orderbook_response_agent(obs):
    return {"move": "DONE"}
'''


def test_the_ladder_takes_the_last_callable_not_the_name_agent(tmp_path: Path):
    payload = tmp_path / "main.py"
    payload.write_text(SOURCE, encoding="utf-8")
    entry = L.kaggle_entry(str(payload))
    assert getattr(entry, "__name__") == "orderbook_response_agent"
    module_agent = L.load(str(payload), "attr_entry_test").agent
    assert getattr(module_agent, "__name__") == "agent"
    assert entry is not module_agent, "the panel must not measure the function Kaggle would not run"


def test_a_directory_payload_resolves_its_main_file(tmp_path: Path):
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "main.py").write_text(SOURCE, encoding="utf-8")
    entry = L.kaggle_entry(str(package))
    assert getattr(entry, "__name__") == "orderbook_response_agent"
