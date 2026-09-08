"""Legacy Hungarian configuration; King does not consume these keys.

Optional layers remain off unless previously promoted. New behavior requires
paired Wilson/CVaR10 evidence and release verification, not replay correlation.
The cached loader validates inputs and returns conservative defaults online.
"""
import json
import os
import math
from contextlib import contextmanager

from src.agent.contracts import RunMode, get_run_mode

# Layer keys. Keep in sync with params/strategy.json.
L_MARKET_IMPACT = "market_impact"   # L2: shared-price coordination / sell cadence
L_OPPONENT_FLOW_CONSUMER = "opponent_flow_consumer"       # L3: opponent-flow-driven production + sell hold
L_META_CONTROL = "meta_control"     # L4: in-game lead/lag risk calibration
# planner derives the land target from a day/cash/crew precondition schedule
# (LAND_2 ~day6, LAND_3 ~day10, mirroring live Top-10) instead of the frozen
# ledger `want` (which pins us at 1 extra quadrant forever). The scheduler also
# reads plan["plant_priority"] so the expanded board diversifies into
# STRAWBERRY rather than being swallowed by MELON/WHEAT. Defaults OFF per the
# BLUEPRINT promotion discipline: must pass the strict paired gate before ON.
L_STAGED_LAND_EXPANSION = "staged_land_expansion"
L_SPATIAL_CLUSTER = "spatial_cluster"  # P1: crop-layout bias, independent of land
L_TERMINAL_CREW = "terminal_crew"      # P1: cheap day-29 liquidation labour
L_TERMINAL_SWEEP = "terminal_sweep"    # dynamic day-29 crew from visible work
L_OPENING_BOOK = "opening_book"        # verified replay prefix; offline ablation
L_SHARED_PICKUP_BUDGET = "shared_pickup_budget"  # SCH-005 resource repair
L_PHASE_POLICY = "phase_policy"        # phase-aware sell cadence / liquidation pacing
L_MACRO_MIX = "macro_mix"              # phase-aware crop-mix bundle on expanded boards
L_DEADLINE_SCHED = "deadline_sched"    # scheduler: defer expansion for urgent maintenance
L_MARKET_PRIORITY = "market_priority"  # market: rank SELL slots by immediate value
L_OPPONENT_SUPPLY_PRESSURE = "opponent_supply_pressure"  # market: front-run visible near-term opponent supply
L_MARKET_COMMITMENT_GUARD = "market_commitment_guard"  # macro: freeze shallow crop commitments under current market glut
L_SUPPLY_AWARE_MACRO = "supply_aware_macro"  # macro: day9-11 visible MELON pressure response
L_PRESSURE_EXEC_MACRO = "pressure_exec_macro"  # macro: visible pressure plus self executable harvest/sell chain
L_FIXED_EXPANSION_TARGETS = "fixed_expansion_targets"  # macro: P2 day-boundary coupled option consumer
L_RESERVE_GUARDED_EXPANSION = "reserve_guarded_expansion"  # macro: P2 repair lane -- v1 push + mechanistic joint-risk fallback to maintain
L_SUPPLY_CONDITIONED_EXPANSION = "supply_conditioned_expansion"  # legacy supply-conditioned crop targets
L_SUPPLY_CROP_CONTROLLER = "supply_crop_controller"  # Q56 distilled crop-cap arm (pause/base/v1_push/table). Default OFF. Does not revive Q55 dump->expand.
L_HERD_FEED_BUDGET = "herd_feed_budget"  # macro: joint feed reserve and herd retention oracle
L_FIXED_RESOURCE_TARGETS = "fixed_resource_targets"  # legacy Q48 static coarse-posture surrogate; rejected/default OFF
L_BACKLOG_CREW = "backlog_crew"        # macro: raise crew target when same-day maintenance backlog exceeds capacity
L_CAPITAL_PAYBACK = "capital_payback"  # macro: stop late animal capex with too little payback runway
L_ANIMAL_ROI_GUARD = "animal_roi_guard"  # macro: species-specific remaining-runway ROI gate
# graph-mined behavioral axes (policy_graph_self.json divergences). Each axis is
# temporary_overrides, and they promote ONLY through the BLUEPRINT double gate.
# The DEFAULT (layer OFF) must remain byte-identical to production -- every
# override in scheduler_turn.py is guarded by `if behavior[...]`.
L_BEHAVIORAL_SEARCH = "behavioral_search"
L_PLANNER_BEHAVIOR = "planner_behavior"
# C1: cache the day-level plan across turns instead of rebuilding every turn.
# The plan (crop caps, land target, hire count, animal targets) is a daily
# quantity; rebuilding it 24x/day wastes budget and churns assignment. When
# ON, decide() is called only at hour==0, on quadrant growth, or when no plan
# exists yet. market_planner stays reactive (rebuilds SELL orders every turn).
L_PLAN_CACHE = "plan_cache"
L_INVENTORY_CONTROL = "inventory_control"  # E2.A default-OFF MR sell/hold
L_MISSION_STICK = "mission_stick"          # E2.B cross-turn task continuity
L_DAY_CASH_DP = "day_cash_dp"              # E2.C 1-day cash feasibility hold
L_SUPPLY_INTERVAL = "supply_interval"      # E3 hold sells when opp dumps
# Architecture refactor: replace per-turn Hungarian with cross-turn assignment
# maintenance. Hungarian runs ONCE per day (or on quadrant growth); each turn
# validates existing assignments, releases invalid targets, greedily reassigns
# released units, and preempts for rank-0 (dying) tasks. This eliminates the
# because it patched Hungarian post-hoc; this replaces the re-run entirely.
L_ASSIGNMENT_CACHE = "assignment_cache"

ALL_LAYERS = (L_MARKET_IMPACT, L_OPPONENT_FLOW_CONSUMER, L_META_CONTROL, L_STAGED_LAND_EXPANSION,
              L_SPATIAL_CLUSTER, L_TERMINAL_CREW, L_TERMINAL_SWEEP, L_OPENING_BOOK,
              L_SHARED_PICKUP_BUDGET, L_PHASE_POLICY, L_MACRO_MIX,
              L_DEADLINE_SCHED, L_MARKET_PRIORITY, L_OPPONENT_SUPPLY_PRESSURE,
              L_MARKET_COMMITMENT_GUARD, L_SUPPLY_AWARE_MACRO,
              L_PRESSURE_EXEC_MACRO,               L_FIXED_EXPANSION_TARGETS, L_RESERVE_GUARDED_EXPANSION,
              L_SUPPLY_CONDITIONED_EXPANSION, L_SUPPLY_CROP_CONTROLLER,
              L_HERD_FEED_BUDGET, L_FIXED_RESOURCE_TARGETS,
              L_BACKLOG_CREW, L_CAPITAL_PAYBACK, L_ANIMAL_ROI_GUARD,
              L_BEHAVIORAL_SEARCH, L_PLANNER_BEHAVIOR, L_PLAN_CACHE,
              L_INVENTORY_CONTROL, L_MISSION_STICK, L_DAY_CASH_DP,
              L_SUPPLY_INTERVAL, L_ASSIGNMENT_CACHE)

DEFAULTS = {
    L_MARKET_IMPACT: False,
    L_OPPONENT_FLOW_CONSUMER: False,
    L_META_CONTROL: False,
    L_STAGED_LAND_EXPANSION: False,
    L_SPATIAL_CLUSTER: False,
    L_TERMINAL_CREW: False,
    L_TERMINAL_SWEEP: False,
    L_OPENING_BOOK: False,
    L_SHARED_PICKUP_BUDGET: False,
    L_PHASE_POLICY: False,
    L_MACRO_MIX: False,
    L_DEADLINE_SCHED: False,
    L_MARKET_PRIORITY: False,
    L_OPPONENT_SUPPLY_PRESSURE: False,
    L_MARKET_COMMITMENT_GUARD: False,
    L_SUPPLY_AWARE_MACRO: False,
    L_PRESSURE_EXEC_MACRO: False,
    L_FIXED_EXPANSION_TARGETS: False,
    L_RESERVE_GUARDED_EXPANSION: False,
    L_SUPPLY_CONDITIONED_EXPANSION: False,
    L_SUPPLY_CROP_CONTROLLER: False,
    L_HERD_FEED_BUDGET: False,
    L_FIXED_RESOURCE_TARGETS: False,
    L_BACKLOG_CREW: False,
    L_CAPITAL_PAYBACK: False,
    L_ANIMAL_ROI_GUARD: False,
    L_BEHAVIORAL_SEARCH: False,
    L_PLANNER_BEHAVIOR: False,
    L_PLAN_CACHE: False,
    L_INVENTORY_CONTROL: False,
    L_MISSION_STICK: False,
    L_DAY_CASH_DP: False,
    L_SUPPLY_INTERVAL: False,
    L_ASSIGNMENT_CACHE: False,
}

DEFAULT_ROUTING_MODE = "hungarian"
ROUTING_MODES = ("legacy", "greedy", "hungarian", "zone")

# Per-layer tunables. These are the conservative starting points used by the
# promotion gates; they are NOT the final promoted values (those land in
# experiments/results and, if promoted, in this file with a recorded reason).
PARAM_DEFAULTS = {
    L_MARKET_IMPACT: {
        # Fraction of a product's shared-market inventory (relative to its I0)
        # above which we throttle our own selling of that product.
        "inventory_throttle_frac": 0.5,
        # Hard cap on units of any product we push into the market per turn when
        # the shared book is already glutted (in addition to SELL_CAP_PER_TURN).
        "glut_sell_cap": 3,
    },
    L_OPPONENT_FLOW_CONSUMER: {
        "enabled": False,
        # Signed midpoint (buy - sell) of opponent WHEAT flow above which we
        # shift tiles from shallow MELON into WHEAT to defend feed/cash supply.
        "wheat_pressure_threshold": 12,
        "wheat_tile_shift": 5,
        # If opponent net WHEAT *sell* midpoint exceeds this, hold our own WHEAT
        # sales this turn (don't compound the price crash they are causing).
        "wheat_sell_hold_threshold": 12,
        # Minimum opponent-read confidence (OpponentTracker.confidence, 0..1)
        # required before L3 acts at all. Acting on an uninformed bound is what
        # regressed the paired gate, so a weak/absent read is a no-op.
        "confidence_threshold": 0.5,
    },
    L_META_CONTROL: {
        "enabled": False,
        # Money lead (self - opp) as a fraction of max(self, opp, 1) above which
        # we de-risk: lock the proven plan, stop aggressive land/later crops.
        "lead_frac_safe": 0.25,
        # Money lag below which we take more risk: push a higher-value crop mix
        # and one extra land when affordable.
        "lag_frac_risk": -0.10,
    },
    L_STAGED_LAND_EXPANSION: {
        "first_land_day": 6,
        "second_land_day": 11,
        "third_land_day": 12,
        "first_land_min_herd": 5,
        "second_land_min_herd": 12,
        "third_land_min_herd": 14,
        "third_land_min_crops": 50,
        "max_paid_land": 2,
        "third_land_requires_yarn": True,
        "expansion_hands": 12,
        "shop_animal_mix": True,
        "cow_branch_animals": 14,
        "yarn_branch_animals": 18,
        "strawberry_pre_cap": 34,
        "strawberry_open_cap": 34,
        "strawberry_full_cap": 34,
        "wheat_full_cap": 50,
        "melon_early_cap": 15,
        "spatial_cluster": False,
        "cohort_control": False,
        "feed_pickup_batch": 2,
        "cohort_sell_absorption_mult": 1.0,
        "cohort_commitment_absorption_mult": 1.0,
        "cohort_opponent_dump_threshold": 8,
        "cohort_price_floor": 0.65,
        "maintenance_fallback": False,
        "maintenance_fallback_min_day": 8,
        "maintenance_fallback_backlog_ratio": 1.5,
        "maintenance_fallback_cash_floor": 1000,
    },
    L_SPATIAL_CLUSTER: {},
    L_TERMINAL_CREW: {"hands": 4},
    L_TERMINAL_SWEEP: {
        "max_hands": 4,
        "mature_tasks_per_hand": 2,
        "min_value_per_hand": 100,
    },
    L_OPENING_BOOK: {"max_step": 49},
    L_PHASE_POLICY: {
        "opening_sell_slots": 1,
        "opening_sell_cap": 4,
        "expansion_sell_slots": 2,
        "expansion_sell_cap": 8,
        "production_sell_slots": 4,
        "production_sell_cap": 12,
        "liquidation_sell_slots": 10,
        "liquidation_sell_cap": 999,
    },
    L_MACRO_MIX: {
        "phase_priority": ["STRAWBERRY", "CARROT", "TOMATO", "WHEAT", "MELON"],
        "phase_seed_priority": ["STRAWBERRY", "CARROT", "TOMATO", "WHEAT", "MELON"],
        "expansion_melon_cap": 12,
        "production_melon_cap": 8,
    },
    L_DEADLINE_SCHED: {},
    L_MARKET_PRIORITY: {},
    L_OPPONENT_SUPPLY_PRESSURE: {
        "lookahead_days": 1,
        "supply_threshold": 12,
        "healthy_price_ratio": 0.85,
        "sell_cap": 32,
        "products": ["MELON", "STRAWBERRY", "WOOL", "MILK"],
    },
    L_MARKET_COMMITMENT_GUARD: {
        "price_floor": 0.65,
        "products": ["MELON", "STRAWBERRY"],
    },
    L_SUPPLY_AWARE_MACRO: {
        "product": "MELON",
        "min_day": 9,
        "max_day": 11,
        "lookahead_days": 1,
        "supply_threshold": 24,
        "healthy_price_ratio": 0.70,
        "sell_cap": 48,
    },
    L_PRESSURE_EXEC_MACRO: {
        "product": "MELON",
        "min_day": 9,
        "max_day": 11,
        "window_turns": 24,
        "opponent_reachable_threshold": 24,
        "self_executable_threshold": 1,
        "healthy_price_ratio": 0.70,
        "sell_cap": 48,
    },
    L_FIXED_EXPANSION_TARGETS: {
        "min_day": 9,
        "max_day": 18,
        "min_cash_after_land": 900,
        "min_herd": 8,
        "min_crop_units": 32,
        "max_paid_land": 2,
        "target_hands": 10,
        "target_wheat": 56,
        "target_strawberry": 40,
        "target_melon": 10,
        "target_carrot": 8,
        "target_tomato": 0,
    },
    L_RESERVE_GUARDED_EXPANSION: {
        # v2 reuses v1's push vocabulary; the repair is the joint-risk fallback
        # (see planner_day._reserve_guarded_expansion_state), not new option targets.
        "min_day": 9,
        "max_day": 18,
        "min_cash_after_land": 900,
        "min_herd": 8,
        "min_crop_units": 32,
        "max_paid_land": 2,
        "target_hands": 10,
        "target_wheat": 56,
        "target_strawberry": 40,
        "target_melon": 10,
        "target_carrot": 8,
        "target_tomato": 0,
        # --- joint-risk fallback thresholds (the repair) ---
        # Shed units that must stay free after the push's projected extra harvest
        # so the end-game book remains liquidable.
        "shed_liquidation_headroom": 10,
        # Minimum remaining days required to liquidate the larger book.
        "min_liquidation_days": 8,
        # Multiplier on the reserved COW-line capital (cow_floor * COW cost).
        # The push must leave WORKING_CAPITAL + this reserve free after seeds/land.
        "cow_capital_reserve_mult": 1.0,
        # Extra crop-cap units the push may add beyond the baseline before the
        # animal economy's share of the action budget is judged crowded.
        # Defaults to 16 (the observed v1 push magnitude) so the fallback's
        # safety comes from the cash/shed/cow checks, not a blind cap.
        "crop_push_headroom": 16,
    },
    L_SUPPLY_CONDITIONED_EXPANSION: {
        # v3 REPLACES v1's fixed crop-cap push with a dynamic, opponent-conditioned
        # cap. It keeps v1's land/hands push (when triggered) but computes each
        # crop's cap at decision time from opponent flow + shared-market signals.
        "min_day": 9,
        "max_day": 18,
        "min_cash_after_land": 900,
        "min_herd": 8,
        "min_crop_units": 32,
        "max_paid_land": 2,
        "target_hands": 10,
        # base (production) caps -- floor
        "base_wheat": 50, "base_strawberry": 34, "base_melon": 15,
        "base_carrot": 8, "base_tomato": 0,
        # v1 push upper bounds -- ceiling when expanding
        "v1_wheat": 56, "v1_strawberry": 40, "v1_melon": 10,
        "v1_carrot": 8, "v1_tomato": 0,
        # signal thresholds (FROZEN -- not tuned on results)
        "opp_dump_threshold": 6,     # opponent net SELL midpoint/crop above which competition is exploitable
        "inv_glut_frac": 1.5,        # shared-market inventory > 1.5*I0 => glutted (I0=10000)
        "price_fall_frac": 0.05,     # trailing price drop > 5% => price falling
        "min_mature_days": 6,        # crop needs >=6 days to mature+sell before season end
        "price_slope_window": 6,     # trailing days for price slope
        "min_liquidation_days": 8,   # liquidation guard (mirror v2)
        "recent_net_window_days": 1,  # Q56 BUG2: dump/withhold uses near-window, not _acc
    },
    L_SUPPLY_CROP_CONTROLLER: {
        "min_day": 9,
        "max_day": 18,
        "arm": "base",
        "recent_net_window_days": 1,
        "primary_crop": "MELON",
        "base_wheat": 50, "base_strawberry": 34, "base_melon": 15,
        "base_carrot": 8, "base_tomato": 0,
        "v1_wheat": 56, "v1_strawberry": 40, "v1_melon": 10,
        "v1_carrot": 8, "v1_tomato": 0,
        "opp_dump_threshold": 6,
        "inv_glut_frac": 1.5,
        "price_fall_frac": 0.05,
        "min_mature_days": 6,
        "price_slope_window": 6,
        "distilled_table": {},
    },
    L_HERD_FEED_BUDGET: {
        "min_day": 10,
        "max_day": 24,
        "min_herd": 10,
        "feed_days": 3,
        "wheat_tiles_per_feed_unit": 1,
        "min_wheat_cap": 50,
        "freeze_crops": ["STRAWBERRY", "MELON", "CARROT", "TOMATO"],
    },
    L_FIXED_RESOURCE_TARGETS: {
        # ONLY when this layer is enabled. When OFF the consumer is a no-op and
        # production is byte-identical to the staged_land_expansion baseline. The posture
        # values below are the surrogate's current output and are NOT promoted
        # until the closed-loop paired gate (tools/winrate_gate.py --mode file)
        # shows STRICTLY_BETTER with no crash/regression.
        "buy_land": 3,
        "hands": 4,
        "crops": {"WHEAT": 60, "STRAWBERRY": 25, "MELON": 15},
    },
    L_BACKLOG_CREW: {
        "min_day": 5,
        "max_day": 24,
        "trigger_ratio": 1.25,
        "tasks_per_actor": 2,
        "max_hands": 14,
    },
    L_CAPITAL_PAYBACK: {
        "animal_cutoff_day": 18,
    },
    L_ANIMAL_ROI_GUARD: {
        "min_roi": 1.0,
        "sellable_until_day": 28,
    },
    L_BEHAVIORAL_SEARCH: {
        # Axis 1 -- opening CARE: winner CAREs animals on day 0..open_care_day;
        # we PASS (policy_graph divergence #1). Elevates the CARE task rank so a
        # farmer tends the animal before finishing bootstrap planting.
        "open_care": False,
        "open_care_day": 1,
        # Axis 2 -- early WHEAT procurement: winner BUY_PRODUCT/PLANT WHEAT on
        # day 0..early_wheat_day; we COLLECT_FERTILIZER / PASS (divergences #2,#3).
        # Swaps a COLLECT_FERTILIZER action for BUY_PRODUCT WHEAT when early.
        "early_wheat_procure": False,
        "early_wheat_day": 3,
        # Axis 3 -- large-herd midgame rebalance: at herd >= threshold the winner
        # HARVESTs / BUYs_SEED WHEAT / WATERs; we SELL FERTILIZER / PLANT
        # STRAWBERRY / PLANT MELON (divergences #4,#5,#6). Demotes STRAWBERRY/
        # MELON expansion and fertilizer-selling in favour of HARVEST + WHEAT
        # upkeep + WATER when the herd is large.
        "large_herd_rebalance": False,
        "large_herd_threshold": 12,
    },
    # (state-controlled re-mine 6/6 persist), but the cause is day-level planner
    # behavioral_search knobs were no-ops). These planner-authored flags are
    # consumed by scheduler_turn.py under the same guard pattern. ALL OFF; the
    # DEFAULT (layer OFF) must stay byte-identical to production.
    L_PLANNER_BEHAVIOR: {
        # Axis 1 -- early tend existing animals: route idle/available units to
        # day window (route_animal_care_day) forced care onto every seed during
        # is real upkeep backlog (uncared animals) -- the same observable-state
        # window (default, zero-regression); "uncared" / "uncared_herd" are the
        # cap (max day the gate may still fire) in every mode.
        "route_animal_care": False,
        "route_animal_care_day": 3,
        "route_animal_care_mode": "day",
        "route_animal_care_herd_min": 8,
        # Axis 2 -- early WHEAT procurement: raise WHEAT in seed/plant priority
        # and let a hungry in-place animal top up the shed via BUY_PRODUCT WHEAT.
        "early_wheat_priority": False,
        "early_wheat_day": 3,
        # cash-crop expansion / stop selling FERTILIZER when uncared animals exist
        # (real upkeep to redirect to), scaling the diversion proportionally to the
        # uncared share, capped at large_herd_crop_factor (max diversion fraction).
        # seeds (train min ratio 0.8477). Large-herd but already-tended -> no-op.
        "large_herd_redirect": False,
        "large_herd_threshold": 12,
        "large_herd_crop_factor": 0.5,
    },
    # ROUTE-ZONE-001: cross-turn quadrant zones + shed-entry affinity. OFF by
    # default; promoted only after the pool gate shows reward + work_share
    # improvement WITHOUT a move_share regression (Manhattan drop alone is not
    # sufficient evidence per EXPERIMENT_HISTORY §16.6).
    "route_zone": {
        # Extra assignment cost for a task outside the unit's home quadrant.
        # ~ one quadrant crossing; large enough to keep hands in-zone, small
        # enough to overflow when a quadrant has no work.
        "zone_penalty": 6,
        # Discount for the unit homed in a shed corner's quadrant on shed
        # pickup tasks (each quadrant ferries its own load).
        "shed_penalty": 4,
    },
    L_INVENTORY_CONTROL: {
        "min_marginal_frac": 0.90,
        "products": ["MELON", "STRAWBERRY", "WOOL", "MILK"],
    },
    L_MISSION_STICK: {},
    L_DAY_CASH_DP: {
        "min_reserve": 400,
    },
    L_SUPPLY_INTERVAL: {
        "dump_threshold": 6,
        "hold_cap": 0,
        "products": ["MELON", "STRAWBERRY"],
    },
}

_CACHE = None
_LAST_ERROR = None


def default_path():
    base = globals().get("__file__") or os.path.join(
        os.getcwd(), "src", "agent", "strategy.py"
    )
    return os.path.join(os.path.dirname(base), "params", "strategy.json")


def reset_cache():
    global _CACHE, _LAST_ERROR
    _CACHE = None
    _LAST_ERROR = None


def last_error():
    return _LAST_ERROR


def _validate(data, path):
    if not isinstance(data, dict):
        return "strategy.json must contain a JSON object, got %s" % type(data).__name__
    layers = data.get("layers")
    if not isinstance(layers, dict):
        return "strategy.json %s missing 'layers' object" % path
    for key in ALL_LAYERS:
        if key not in layers:
            return "strategy.json %s missing layer flag %r" % (path, key)
        if type(layers[key]) is not bool:
            return "strategy.json %s layer %r must be a boolean" % (path, key)
    if data.get("routing_mode") not in ROUTING_MODES:
        return "strategy.json %s has invalid routing_mode %r" % (
            path, data.get("routing_mode"))
    params = data.get("params", {})
    if not isinstance(params, dict):
        return "strategy.json %s 'params' must be an object" % path
    def check(value, where):
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)) and not math.isfinite(float(value)):
            return "strategy.json %s %s must be finite" % (path, where)
        if isinstance(value, dict):
            for key, item in value.items():
                err = check(item, "%s.%s" % (where, key))
                if err:
                    return err
        elif isinstance(value, list):
            for index, item in enumerate(value):
                err = check(item, "%s[%d]" % (where, index))
                if err:
                    return err
        return None
    err = check(params, "params")
    if err:
        return err
    for layer, defaults in PARAM_DEFAULTS.items():
        supplied = params.get(layer)
        if supplied is None:
            continue
        if not isinstance(supplied, dict):
            return "strategy.json %s params.%s must be an object" % (path, layer)
        for key, default in defaults.items():
            if key not in supplied:
                continue
            value = supplied[key]
            if isinstance(default, bool) and type(value) is not bool:
                return "strategy.json %s params.%s.%s must be boolean" % (path, layer, key)
            if isinstance(default, (int, float)) and not isinstance(default, bool):
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    return "strategy.json %s params.%s.%s must be numeric" % (path, layer, key)
            if isinstance(default, list) and not isinstance(value, list):
                return "strategy.json %s params.%s.%s must be a list" % (path, layer, key)
            # The executable fallback is the handoff contract.  Keep any
            # overlapping on-disk value byte-for-byte equivalent so a damaged
            # or partially edited strategy cannot silently run a second policy.
            if key in supplied and value != default:
                return (
                    "strategy.json %s params.%s.%s must match code default %r"
                    % (path, layer, key, default)
                )
    return None


def load(path=None, force=False):
    global _CACHE, _LAST_ERROR
    if _CACHE is not None and not force and path is None:
        return _CACHE

    target = path or default_path()
    err = None
    data = None
    try:
        with open(target) as f:
            data = json.load(f)
    except FileNotFoundError:
        err = "strategy.json not found at %s" % target
    except (ValueError, OSError) as exc:
        err = "strategy.json at %s is unreadable: %s" % (target, exc)

    if err is None:
        err = _validate(data, target)

    if err is not None:
        mode = get_run_mode()
        if mode in (RunMode.BUILD, RunMode.LOCAL_DEV, RunMode.SIM_EVAL):
            raise ValueError(err)
        _LAST_ERROR = err
        merged = {
            "routing_mode": DEFAULT_ROUTING_MODE,
            "layers": dict(DEFAULTS),
            "params": {k: dict(v) for k, v in PARAM_DEFAULTS.items()},
        }
    else:
        _LAST_ERROR = None
        layers = dict(DEFAULTS)
        layers.update({k: data["layers"].get(k, DEFAULTS[k]) for k in ALL_LAYERS})
        params = {k: dict(v) for k, v in PARAM_DEFAULTS.items()}
        for k in params:
            if isinstance(data.get("params", {}).get(k), dict):
                params[k].update(data["params"][k])
        merged = {
            "routing_mode": data.get("routing_mode", DEFAULT_ROUTING_MODE),
            "layers": layers,
            "params": params,
        }

    if path is None:
        _CACHE = merged
    return merged


def is_enabled(layer, path=None):
    return bool(load(path).get("layers", {}).get(layer, False))


def params(layer, path=None):
    return dict(load(path).get("params", {}).get(layer, {}))


def routing_mode(path=None):
    return load(path).get("routing_mode", DEFAULT_ROUTING_MODE)


def route_zone_params(path=None):
    """Tunables for the ``zone`` routing mode (ROUTE-ZONE-001)."""
    return dict(load(path).get("params", {}).get("route_zone", {}))


@contextmanager
def temporary_overrides(routing=None, layers=None, params_by_layer=None):
    """Temporarily override strategy inputs for an offline experiment."""
    global _CACHE
    previous = _CACHE
    base = load()
    overridden = {
        "routing_mode": base["routing_mode"],
        "layers": dict(base["layers"]),
        "params": {key: dict(value) for key, value in base["params"].items()},
    }
    if routing is not None:
        if routing not in ROUTING_MODES:
            raise ValueError("invalid routing mode %r" % routing)
        overridden["routing_mode"] = routing
    overridden["layers"].update(layers or {})
    for key, values in (params_by_layer or {}).items():
        overridden["params"].setdefault(key, {}).update(values)
    _CACHE = overridden
    try:
        yield
    finally:
        _CACHE = previous


def reset_for_test():
    """Force a reload on next access (test hook)."""
    reset_cache()
