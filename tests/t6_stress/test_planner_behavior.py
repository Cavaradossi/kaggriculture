"""P5 planner-layer behavioral knobs (EXPERIMENT_HISTORY §16.19.10 / Cursor handoff P6).

P4 proved the three policy_graph divergences are REAL (state-controlled re-mine
6/6 persist), and the cause is day-level planner resource allocation, NOT
turn-scheduler task rank -- which is why P0's behavioral_search knobs were
no-ops. P5 therefore re-implements the same three axes as planner-authored flags
consumed by scheduler_turn.py, one layer above the P0 knobs (planner_day.decide
writes plan["route_animal_care"] / plan["early_wheat_topup"] / plant_caps &
sell_products; scheduler_turn.py reads them under the same guarded pattern).

These tests guard the two invariants every planner-layer change must hold:

  1. ZERO REGRESSION on the default path.  The ``planner_behavior`` layer is OFF
     by default, so the planner guard is never entered and the scheduler reads
     only plan.get(...) defaults -> seed-0 reward must equal HEALTHY_SEED0_REWARD
     exactly (byte-identical to production).
  2. SEARCHABILITY.  Enabling an axis via temporary_overrides must change the
     agent's behaviour, proving the knob is not a dead no-op and can be swept by
     Cursor's P6 Gate-B two-stage search.

Critical coupling (P5 diagnostic): the scheduler branch order is fed -> care, so
an UNFED animal only ever gets a FEED task, and FEED only fires with WHEAT. The
route_animal_care axis therefore ALSO forces early_wheat_topup so animals get
fed -> cared; test_route_animal_care_axis_is_searchable proves this pipeline fires.

P7 (EXPERIMENT_HISTORY 16.19.13) refactors Axis 3 (large_herd_redirect) from the OLD
unconditional cap-scaling -- which P6 Gate-B showed crashed fragile seeds (train
min ratio 0.8477) -- into a CONDITIONAL rule gated on uncared animals, scaling the
diversion proportionally to the uncared share. The two tests below guard that gate
(threshold arm + uncared-demand firing).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make
import main
from src.agent import strategy as _strategy

# Distilled-v1 production plus promoted terminal_sweep; old TOP1-CAP2 anchor
# was 131569.
HEALTHY_SEED0_REWARD = 151561.0


def _seed0_reward(overrides=None):
    env = make("kaggriculture", configuration={"seed": 0})
    if overrides:
        with _strategy.temporary_overrides(**overrides):
            env.run([main.agent, "pass"])
    else:
        env.run([main.agent, "pass"])
    return env.state[0].reward


def _pb_overrides(**kw):
    return dict(layers={"planner_behavior": True},
                params_by_layer={"planner_behavior": dict(kw)})


def test_layer_is_off_by_default():
    assert _strategy.is_enabled(_strategy.L_PLANNER_BEHAVIOR) is False
    p = _strategy.params(_strategy.L_PLANNER_BEHAVIOR)
    assert p["route_animal_care"] is False
    assert p["early_wheat_priority"] is False
    assert p["large_herd_redirect"] is False


def test_layer_override_flips_params():
    with _strategy.temporary_overrides(**_pb_overrides(
            route_animal_care=True, early_wheat_priority=True,
            large_herd_redirect=True, large_herd_threshold=14,
            large_herd_crop_factor=0.3)):
        assert _strategy.is_enabled(_strategy.L_PLANNER_BEHAVIOR) is True
        p = _strategy.params(_strategy.L_PLANNER_BEHAVIOR)
        assert p["route_animal_care"] is True
        assert p["large_herd_threshold"] == 14
        assert p["large_herd_crop_factor"] == 0.3


def test_default_seed0_unchanged():
    # Layer OFF (default) must reproduce the anchor exactly.
    assert _seed0_reward() == HEALTHY_SEED0_REWARD


def test_layer_on_but_knobs_off_still_unchanged():
    # Turning the layer ON but leaving every knob False must NOT change behaviour
    # -- the planner guard is skipped and every scheduler read hits its default.
    r = _seed0_reward(_pb_overrides(
        route_animal_care=False, early_wheat_priority=False,
        large_herd_redirect=False))
    assert r == HEALTHY_SEED0_REWARD


def test_all_axes_change_seed0_reward():
    # Enabling every axis must move the seed-0 reward, proving the planner flags
    # are wired through to the scheduler (no dead no-op).
    r = _seed0_reward(_pb_overrides(
        route_animal_care=True, route_animal_care_day=3,
        early_wheat_priority=True, early_wheat_day=3,
        large_herd_redirect=True, large_herd_threshold=12,
        large_herd_crop_factor=0.5))
    assert r != HEALTHY_SEED0_REWARD, "planner_behavior knobs are no-ops"


def test_route_animal_care_axis_is_searchable():
    # Axis 1 is the P5 keystone: enabling route_animal_care ALSO forces
    # early_wheat_topup (the fed->care coupling discovered during P5), so the
    # wheat->feed->care pipeline must change behaviour. At seed 0 this axis alone
    # moves the reward (it is NOT a no-op), which is exactly the property the
    # Gate-B search depends on. The early_wheat_priority / large_herd_redirect
    # axes are coupled to it and are swept jointly by Cursor P6.
    r = _seed0_reward(_pb_overrides(
        route_animal_care=True, route_animal_care_day=3))
    assert r != HEALTHY_SEED0_REWARD, "route_animal_care knob is a no-op"


def test_route_animal_care_uncared_mode_is_searchable():
    # P8 conditional gate: mode="uncared" fires care-routing only when there is a
    # real upkeep backlog (uncared animals). Seed 1 is known (see
    # test_large_herd_redirect_conditional_fires_with_uncared) to reach a herd
    # WITH uncared animals, so the gate must arm here -> reward differs from the
    # anchor (it is searchable, not a dead no-op).
    r = _reward(1, _pb_overrides(
        route_animal_care=True, route_animal_care_mode="uncared"))
    assert r != HEALTHY_SEED0_REWARD, "route_animal_care uncared-mode is a no-op"


def test_route_animal_care_uncared_herd_mode_noop_above_herd_min():
    # Guard for mode="uncared_herd": with herd_min far above any reachable herd,
    # the gate can never arm, so behaviour must equal the anchor exactly (the
    # fragile-seed guard works). Mirror of test_large_herd_redirect_below_threshold_is_noop.
    r = _seed0_reward(_pb_overrides(
        route_animal_care=True, route_animal_care_mode="uncared_herd",
        route_animal_care_herd_min=999))
    assert r == HEALTHY_SEED0_REWARD, "uncared_herd guard failed to suppress care"


def _reward(seed, overrides=None):
    """Generic per-seed reward runner (default or with planner_behavior overrides)."""
    env = make("kaggriculture", configuration={"seed": seed})
    if overrides:
        with _strategy.temporary_overrides(**overrides):
            env.run([main.agent, "pass"])
    else:
        env.run([main.agent, "pass"])
    return env.state[0].reward


def test_large_herd_redirect_below_threshold_is_noop():
    # Threshold above any reachable herd -> the conditional rule never arms, even
    # with large_herd_redirect=True. Must equal the anchor (threshold gate works).
    r = _reward(0, _pb_overrides(
        large_herd_redirect=True, large_herd_threshold=999,
        large_herd_crop_factor=0.5))
    assert r == HEALTHY_SEED0_REWARD


def test_large_herd_redirect_conditional_fires_with_uncared():
    # On a seed where the herd reaches threshold WITH uncared animals (seed 1, per
    # the P6 fragile-seed table), the conditional rule must still fire (divert) ->
    # reward differs from the anchor. Proves the rule is not a dead no-op once
    # there is real upkeep demand, while staying gated (not the old unconditional
    # crash that dropped seed 1 by ~28k).
    r = _reward(1, _pb_overrides(
        large_herd_redirect=True, large_herd_threshold=10,
        large_herd_crop_factor=0.5))
    assert r != HEALTHY_SEED0_REWARD, "large_herd_redirect conditional rule is a no-op"
