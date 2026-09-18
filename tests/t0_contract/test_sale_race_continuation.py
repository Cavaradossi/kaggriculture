from pathlib import Path

from tools.isolated_file_agent import IsolatedFileAgent
from tools.sale_race_continuation import action_delta


def test_action_delta_counts_only_real_changes_and_window_leaks():
    base = [{"market": []} for _ in range(700)]
    candidate = [{"market": []} for _ in range(700)]
    candidate[300] = {"market": [["SELL", "MILK", 1]]}
    candidate[699] = {"market": [["SELL", "WOOL", 1]]}
    result = action_delta(candidate, base)
    assert result == {
        "changed_actions": 2,
        "first_changed_step": 300,
        "last_changed_step": 699,
        "changed_market_actions": 2,
        "changed_outside_exp283_window": 1,
    }


def test_isolated_agent_exposes_copy_of_optional_telemetry(tmp_path):
    source = tmp_path / "main.py"
    source.write_text(
        "def agent(obs, config=None):\n"
        "    agent.telemetry['calls'] += 1\n"
        "    return {'farmer':['PASS'],'hands':[],'market':[]}\n"
        "agent.telemetry = {'calls': 0}\n",
        encoding="utf-8",
    )
    with IsolatedFileAgent(Path(source)) as agent:
        agent({"step": 0}, {})
        first = agent.telemetry()
        first["calls"] = 99
        assert agent.telemetry() == {"calls": 1}


def test_isolated_agent_loads_dataclass_slots_module(tmp_path):
    source = tmp_path / "main.py"
    source.write_text(
        "from dataclasses import dataclass\n"
        "@dataclass(slots=True)\n"
        "class Memory:\n"
        "    calls: int = 0\n"
        "memory = Memory()\n"
        "def agent(obs, config=None):\n"
        "    memory.calls += 1\n"
        "    return {'farmer':['PASS'],'hands':[],'market':[]}\n",
        encoding="utf-8",
    )
    with IsolatedFileAgent(Path(source)) as agent:
        assert agent({"step": 0}, {}) == {
            "farmer": ["PASS"],
            "hands": [],
            "market": [],
        }
