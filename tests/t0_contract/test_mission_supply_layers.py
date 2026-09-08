from src.agent.scheduler_turn import _apply_mission_stick, _record_missions
from src.agent.planner_day import _apply_day_cash_dp
from src.agent.market_planner import _supply_interval_sell_n
from src.agent import strategy as _strategy


def test_mission_stick_keeps_valid_target():
    units = [(0, 0), (1, 0)]
    tasks = [
        {"target": (5, 5), "kind": "water", "rank": 2},
        {"target": (2, 2), "kind": "harvest", "rank": 1},
    ]
    hung = [None, 1]
    prev = [{"target": (5, 5), "kind": "water", "rank": 2}, None]
    with _strategy.temporary_overrides(layers={"mission_stick": True}):
        out = _apply_mission_stick(units, tasks, hung, prev)
    assert out[0] == 0


def test_mission_stick_drops_invalid_target():
    units = [(0, 0)]
    tasks = [{"target": (2, 2), "kind": "harvest", "rank": 1}]
    hung = [0]
    prev = [{"target": (9, 9), "kind": "water", "rank": 2}]
    with _strategy.temporary_overrides(layers={"mission_stick": True}):
        out = _apply_mission_stick(units, tasks, hung, prev)
    assert out == [0]


def test_mission_stick_preempts_for_more_urgent_rank():
    units = [(0, 0)]
    tasks = [
        {"target": (5, 5), "kind": "water", "rank": 2},
        {"target": (1, 1), "kind": "harvest", "rank": 0},
    ]
    hung = [1]
    prev = [{"target": (5, 5), "kind": "water", "rank": 2}]
    with _strategy.temporary_overrides(layers={"mission_stick": True}):
        out = _apply_mission_stick(units, tasks, hung, prev)
    assert out == [1]


def test_record_missions_roundtrip():
    tasks = [{"target": (3, 4), "kind": "feed", "rank": 0}]
    assert _record_missions(tasks, [0])[0]["target"] == (3, 4)


class _Farm:
    def __init__(self, money, hungry):
        self._money = money
        self._hungry = hungry
        self.farm = {"unlocked_quadrants": ["NW"]}

    def money(self):
        return self._money

    def price(self, _item):
        return 10

    def animal_structures(self):
        tiles = []
        for i in range(self._hungry):
            tiles.append((0, i, {"animal": "GOOSE", "fed_today": False}))
        return tiles


def test_day_cash_dp_off_is_noop():
    state = _Farm(10, 5)
    land, animals, hold = _apply_day_cash_dp(state, 2, 12)
    assert (land, animals, hold) == (2, 12, False)


def test_day_cash_dp_holds_when_cash_short():
    state = _Farm(10, 5)
    with _strategy.temporary_overrides(
        layers={"day_cash_dp": True},
        params_by_layer={"day_cash_dp": {"min_reserve": 400}},
    ):
        land, animals, hold = _apply_day_cash_dp(state, 2, 12)
    assert hold is True
    assert land == 0
    assert animals == 5


def test_supply_interval_holds_on_dump():
    plan = {"supply_interval": True, "opp_recent_net": {"MELON": 20}}
    with _strategy.temporary_overrides(
        layers={"supply_interval": True},
        params_by_layer={"supply_interval": {
            "dump_threshold": 6, "hold_cap": 0, "products": ["MELON"],
        }},
    ):
        assert _supply_interval_sell_n(None, "MELON", 8, False, plan) == 0
        assert _supply_interval_sell_n(None, "MELON", 8, False,
                                       {"supply_interval": True,
                                        "opp_recent_net": {"MELON": 0}}) == 8
