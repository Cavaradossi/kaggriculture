"""Q56 Phase1 signal tests plus default-OFF consumer contract."""
from tools import supply_signal_validation as q56
from src.agent import strategy as _strategy
from src.agent.planner_day import _apply_supply_crop_controller


def test_q56_phase1_foundation():
    for fn in (
        q56.test_classifier_scenarios,
        q56.test_price_history_day_sampled,
        q56.test_recent_net_sell_windowing,
        q56.test_recent_net_sell_update_integration,
    ):
        name, ok, detail = fn()
        assert ok, "%s failed: %s" % (name, detail)


def test_q56_layer_default_off():
    assert _strategy.is_enabled(_strategy.L_SUPPLY_CROP_CONTROLLER) is False


class _FakeState:
    day = 12

    def crop_count(self, _crop):
        return 4


def test_q56_off_is_null_transform():
    caps = {"WHEAT": 50, "STRAWBERRY": 34, "MELON": 15}
    out, st = _apply_supply_crop_controller(_FakeState(), dict(caps))
    assert st is None
    assert out == caps
