"""P0 behavioral-search knobs (EXPERIMENT_HISTORY §16.19 / Cursor handoff).

These tests guard the two invariants the P0 refactor must hold:

  1. ZERO REGRESSION on the default path.  The ``behavioral_search`` layer is OFF
     by default, so enabling it with all knobs disabled must remain identical to
     the same production baseline.
  2. SEARCHABILITY.  Enabling an axis via temporary_overrides must change the
     agent's behaviour (different seed-0 reward), proving the knob is not a no-op
     and can be swept by Cursor's P1 search.

The three axes mirror policy_graph_self.json divergences:
  open_care            -> winner CAREs animals on day 0..1 (we PASS)
  early_wheat_procure  -> winner buys/plants WHEAT early (we COLLECT_FERTILIZER)
  large_herd_rebalance -> at herd>=threshold the winner HARVESTs/WATERs/keeps
                          WHEAT instead of STRAWBERRY/MELON expansion
"""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

pytestmark = pytest.mark.archive

from src.agent import strategy as _strategy
from tests.helpers_episode import seed0_reward as _seed0_reward

def _bs_overrides(**kw):
    return dict(layers={"behavioral_search": True},
                params_by_layer={"behavioral_search": dict(kw)})


def test_layer_is_off_by_default():
    assert _strategy.is_enabled(_strategy.L_BEHAVIORAL_SEARCH) is False
    p = _strategy.params(_strategy.L_BEHAVIORAL_SEARCH)
    assert p["open_care"] is False
    assert p["early_wheat_procure"] is False
    assert p["large_herd_rebalance"] is False


def test_layer_override_flips_params():
    with _strategy.temporary_overrides(**_bs_overrides(open_care=True,
                                                      early_wheat_procure=True,
                                                      large_herd_rebalance=True,
                                                      large_herd_threshold=14)):
        assert _strategy.is_enabled(_strategy.L_BEHAVIORAL_SEARCH) is True
        p = _strategy.params(_strategy.L_BEHAVIORAL_SEARCH)
        assert p["open_care"] is True
        assert p["large_herd_threshold"] == 14


def test_enabling_layer_with_all_knobs_off_is_still_unchanged():
    # Turning the layer ON but leaving every knob False must NOT change behaviour
    # -- the override branches are guarded by the per-knob booleans.
    r = _seed0_reward(_bs_overrides(open_care=False, early_wheat_procure=False,
                                   large_herd_rebalance=False))
    assert r == _seed0_reward()


def test_herd_rebalance_axis_is_searchable():
    # The herd-rebalance axis must move the seed-0 reward when enabled.
    r = _seed0_reward(_bs_overrides(large_herd_rebalance=True,
                                   large_herd_threshold=12))
    assert r != _seed0_reward(), "large_herd_rebalance knob is a no-op"
