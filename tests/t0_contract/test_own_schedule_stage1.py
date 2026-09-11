"""Stage 1 last-day suffix: flip overlay losses, not extra cash on still-L."""
import importlib.util
from pathlib import Path

from tools.own_schedule_panel import stage1_decision


def _loss(opponent_id, seed, candidate_first=True, our=100.0, opp=105.0):
    return {
        "opponent_id": opponent_id,
        "seed": seed,
        "candidate_first": candidate_first,
        "wdl": "L",
        "status": "DONE",
        "our_reward": our,
        "opp_reward": opp,
    }


def test_stage1_flip_to_win_continues_stage2():
    control = [_loss("oss-seven-turn-rescue", 4604)]
    candidate = [{
        "opponent_id": "oss-seven-turn-rescue",
        "seed": 4604,
        "candidate_first": True,
        "wdl": "W",
        "status": "DONE",
        "our_reward": 110.0,
        "opp_reward": 105.0,
    }]
    decision = stage1_decision(control, candidate)
    assert decision["verdict"] == "CONTINUE_STAGE2"
    assert decision["flips"] == 1
    assert decision["continue_midgame"] is False


def test_stage1_extra_cash_on_still_loss_is_not_a_flip():
    control = [_loss("oss-seven-turn-rescue", 4604, our=100.0, opp=105.0)]
    candidate = [_loss("oss-seven-turn-rescue", 4604, our=104.0, opp=105.0)]
    decision = stage1_decision(control, candidate)
    assert decision["verdict"] == "DECIDED_REJECT_TERMINAL"
    assert decision["flips"] == 0
    assert decision["continue_midgame"] is True
    assert decision["extra_cash_still_loss"] == 1


def test_stage1_crash_blocks():
    control = [_loss("oss-seven-turn-rescue", 4604)]
    candidate = [{
        "opponent_id": "oss-seven-turn-rescue",
        "seed": 4604,
        "candidate_first": True,
        "status": "CRASH",
        "wdl": None,
    }]
    decision = stage1_decision(control, candidate)
    assert decision["verdict"] == "BLOCKED"


def test_stage1_fixture_is_harvest_haul_not_overlay_search():
    text = Path("tests/fixtures/opponents/own-terminal-0909/main.py").read_text(
        encoding="utf-8")
    assert "LAST_DAY_START = 696" in text
    assert "harvest_haul" in text
    assert "last_day_sell" in text
    assert "max_simulations" not in text
    assert "terminal_planner" not in text


def test_midgame_fixture_is_shed_pressure_not_factory():
    text = Path("tests/fixtures/opponents/own-midgame-0909/main.py").read_text(
        encoding="utf-8")
    assert "SHED_PRESSURE = 90" in text
    assert "pressure_sell" in text
    assert "max_simulations" not in text
    assert "terminal_planner" not in text


def test_harvest_haul_harvests_when_standing_on_yield():
    path = Path("tests/fixtures/opponents/own-terminal-0909/main.py")
    spec = importlib.util.spec_from_file_location("own_terminal_0909", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    class View:
        def __init__(self):
            self.tiles = [[{"yield_units": 0}] * 4 for _ in range(4)]
            self.tiles[1][2] = {"yield_units": 3}
            self.positions = [(2, 1)]

        def inventory(self, worker):
            return {}

        def beside_shed(self, pos):
            return False

    action = {"farmer": ["PASS"], "hands": [], "market": []}
    got = mod.harvest_haul(action, View(), step=696)
    assert got["farmer"] == ["HARVEST"]
