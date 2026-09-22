"""Gate G1 contract tests for tools/production_volume_constructor.py.

Cheap by construction: no engine episode is played here. The claim under test is that copy mode
is the production parent's own behaviour, so every test compares the constructor against
``main.Policy`` on an observation this file builds, or asserts the named repair it must produce.
The one-seed digest comparison that closes G1 lives in the tool's ``--identity-check``.
"""
import inspect
import json
from copy import deepcopy
from pathlib import Path

import pytest

import main as parent
import tools.production_volume_ceiling as ceiling
import tools.production_volume_constructor as pc

ROOT = Path(__file__).resolve().parents[2]
BOARD = 10


# ------------------------------------------------------------------ fabricated state


def make_tiles(weeds=(), locked_quadrants=("NE", "SW", "SE"), plants=()):
    tiles = [[None for _ in range(BOARD)] for _ in range(BOARD)]
    for quadrant in locked_quadrants:
        for y in range(BOARD):
            for x in range(BOARD):
                if pc.quadrant_of(x, y, BOARD) == quadrant:
                    tiles[y][x] = "LOCKED"
    for x, y in weeds:
        tiles[y][x] = {"kind": "WEED"}
    for x, y, crop in plants:
        tiles[y][x] = {"kind": "PLANT", "crop": crop, "planted_day": 0, "watered_today": False,
                       "consecutive_unwatered": 1, "yield_units": 1, "max_lifespan_step": 4,
                       "fertilized_until_day": 0}
    return tiles


def make_observation(step=0, units=((4, 4),), tiles=None, shed=None, inventories=None,
                     prices=None, shops=("SMOOTHIE_SHOP", "YARN_STORE"), money=3000,
                     unlocked=("NW",), seeds=None):
    tiles = make_tiles() if tiles is None else tiles
    farmer, hands = list(units[0]), [list(u) for u in units[1:]]
    farm = {
        "money": money,
        "tiles": tiles,
        "farmer": farmer,
        "hands": hands,
        "unlocked_quadrants": list(unlocked),
        "hires_today": len(hands),
    }
    return {
        "step": step,
        "player": 0,
        "day": step // parent.TURNS_PER_DAY,
        "hour": step % parent.TURNS_PER_DAY,
        "farms": [farm, dict(farm)],
        "private": {
            "shed": dict(shed or {}),
            "seeds": dict(seeds or {"WHEAT": 4}),
            "inventories": deepcopy(inventories if inventories is not None else [{} for _ in units]),
        },
        "market": {"prices": dict(prices or {"WHEAT": 5}), "inventory": {"WHEAT": 400}},
        "town": {"unlocked_shops": list(shops)},
    }


def scripted_rows(by_step):
    """A 719-row stream that is PASS everywhere except at the scripted steps."""
    blank = {"farmer": ["PASS"], "hands": [], "market": []}
    rows = []
    for step in range(pc.N_ACTIONS):
        row = by_step.get(step)
        rows.append(deepcopy(row) if row is not None else deepcopy(blank))
    return rows


def scripted_tapes(by_step):
    return [deepcopy(scripted_rows(by_step)) for _ in range(13)]


def write_tape_folder(folder, tapes):
    (Path(folder) / "actions.json").write_text(json.dumps(tapes), encoding="utf-8")
    return str(folder)


def pair_for(tmp_path, by_step):
    """The parent pipeline and the constructor, both reading one scripted tape."""
    folder = write_tape_folder(tmp_path, scripted_tapes(by_step))
    return parent.Policy(folder), pc.ProductionVolumeConstructor(folder=folder, plan=None)


# --------------------------------------------------------------- the callable's shape


def test_agent_takes_two_positional_arguments():
    """RecordingAgent calls agent(observation, configuration); a one-parameter callable cannot
    fail loudly, so this is the first thing that has to hold."""
    signature = inspect.signature(pc.agent)
    positional = [p for p in signature.parameters.values()
                  if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    assert len(positional) >= 2, signature
    action = pc.agent(make_observation(step=5), None)
    assert set(action) == {"farmer", "hands", "market"}


def test_recorder_turns_a_one_argument_callable_into_a_false_pass():
    """The hazard, stated as an executable fact: TypeError is swallowed into a PASS stream.

    So the guard cannot be "the run finished"; it has to be the crash field, which is why
    pc.agent does not catch anything the way main.agent does.
    """
    from tools.tape_factory import RecordingAgent

    def one_parameter(observation):
        return {"farmer": ["HARVEST"], "hands": [], "market": []}

    swallowed = RecordingAgent(one_parameter)
    swallowed(make_observation(step=3), None)
    assert swallowed.failure.startswith("TypeError("), swallowed.failure
    assert swallowed.actions[0] == {"farmer": ["PASS"], "hands": [], "market": []}

    pc.reset_sessions()
    honest = RecordingAgent(pc.agent)
    honest(make_observation(step=3), None)
    assert honest.failure is None, honest.failure
    assert honest.actions[0] != {"farmer": ["PASS"], "hands": [], "market": []}


def test_agent_does_not_swallow_a_plan_mode_failure():
    """A constructor that hides its own error behind a PASS row would make G1 a false pass."""
    from tools.tape_factory import RecordingAgent

    pc.reset_sessions()
    recorder = RecordingAgent(pc.agent)
    recorder(make_observation(step=3), {pc.MODE_KEY: pc.MODE_PLAN})
    assert recorder.failure and "PlanModeNotImplemented" in recorder.failure
    assert recorder.actions[0]["farmer"] == ["PASS"]
    pc.reset_sessions()


# ------------------------------------------------------ copy mode against the parent


@pytest.mark.parametrize("step", [0, 1, 7, 143, 144, 145, 300, 647, 648, 649, 717, 718])
def test_copy_row_equals_the_parent_pipeline_at_a_fixed_step(step):
    """Same observation, real 13-tape parent, row for row."""
    observation = make_observation(
        step=step,
        units=((4, 4), (3, 4), (4, 3), (5, 5), (2, 2), (6, 1)),
        tiles=make_tiles(weeds=((4, 4), (2, 2))),
        shed={"WHEAT": 6, "EGG": 3, "WOOL": 2, "MILK": 1},
        inventories=[{"WHEAT": 4}, {"EGG": 2}, {}, {"MILK": 3}, {}, {"WOOL": 1}],
        prices={"WHEAT": 5, "EGG": 4, "WOOL": 6, "MILK": 7, "CARROT": 3, "TOMATO": 8,
                "STRAWBERRY": 9, "MELON": 2, "FERTILIZER": 2},
    )
    reference = parent.Policy(ROOT)
    candidate = pc.ProductionVolumeConstructor(folder=ROOT)
    assert candidate.act(deepcopy(observation)) == reference.act(deepcopy(observation))


def test_copy_mode_reproduces_every_parent_row_on_a_scripted_season(tmp_path):
    """All 719 steps of one fabricated season: routing, queues, sales and the final turn.

    The season is scripted inside this test's capability so the four repairs are each forced on
    a known step, and the assertions at the bottom count how many times each fired. A stream that
    never triggered them would make the equality below worthless.
    """
    weed_day = [step for step in range(pc.N_ACTIONS) if step % 13 == 4]
    by_step = {}
    for step in range(20):
        by_step[step] = {"farmer": ["PASS"], "hands": [], "market": []}
    by_step[6] = {"farmer": ["PLANT", "WHEAT"], "hands": [["WATER"]], "market": []}
    by_step[7] = {"farmer": ["PASS"], "hands": [], "market": [["BUY_SEED", "WHEAT", 2]]}
    by_step[8] = {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WOOL", 2]]}
    by_step[9] = {"farmer": ["PICKUP", "WHEAT", 3], "hands": [], "market": []}
    by_step[11] = {"farmer": ["BUILD_PASTURE"], "hands": [["DROP"]], "market": []}
    # a placement verb on every weed step, so the DIG substitution is really reached
    for step in weed_day:
        by_step[step] = {"farmer": ["PLANT", "WHEAT"], "hands": [["BUILD_COOP"]], "market": []}
    for step in range(140, 152):
        by_step[step] = {"farmer": ["PASS"], "hands": [], "market": [["SELL", "MILK", 1]]}
    for step in range(646, 660):
        by_step[step] = {"farmer": ["WATER"], "hands": [], "market": []}

    reference, candidate = pair_for(tmp_path, by_step)
    blocked = dig_rows = advanced = 0
    # A DIG count below the blocked count is the parent's own behaviour, not a shortfall here:
    # once a turn is diverted to DIG the queue keeps one extra item, so from then on that worker's
    # stream runs a turn behind and a later weed can meet a non-placement verb at the head.
    for step in range(pc.N_ACTIONS):
        units = ((4, 4), (3, 4), (4, 3)) if step < 24 else ((4, 4), (5, 4), (4, 5), (5, 5), (2, 2))
        tiles = make_tiles(weeds=((4, 4), (2, 2)) if step in weed_day else ())
        blocked += 1 if step in weed_day else 0
        observation = make_observation(
            step=step,
            units=units,
            tiles=tiles,
            shed={"WHEAT": step % 11, "EGG": step % 4, "WOOL": 2, "MILK": step % 7,
                  "STRAWBERRY": 1, "CARROT": 3},
            inventories=[{"WHEAT": step % 5}, {"MILK": 2}, {}, {"WHEAT": 3}, {"EGG": 1}],
            prices={"WHEAT": 5, "EGG": 1, "WOOL": 6, "MILK": 4, "CARROT": 3, "TOMATO": 8,
                    "STRAWBERRY": 2, "MELON": 1, "FERTILIZER": 2},
        )
        want = reference.act(deepcopy(observation))
        got = candidate.act(deepcopy(observation))
        assert got == want, "step %s: %r != %r" % (step, got, want)
        verbs = [got["farmer"][0]] + [row[0] for row in got["hands"]]
        if "DIG" in verbs:
            dig_rows += 1
        raw_sells = {}
        for order in scripted_rows(by_step)[step]["market"]:
            if order and order[0] == "SELL":
                raw_sells[order[1]] = raw_sells.get(order[1], 0) + order[2]
        for order in got["market"]:
            if order and order[0] == "SELL" and order[2] > raw_sells.get(order[1], 0):
                advanced += 1
    assert blocked and dig_rows >= 10, (
        "the script never blocked a placement often enough to test the substitution: "
        "%s blocked steps, %s DIG rows" % (blocked, dig_rows)
    )
    assert advanced, "the script never produced an advance sale, so the debt path went untested"


# ------------------------------------------------------------- each repair, named


def test_weed_blocked_work_becomes_dig_and_the_queued_work_waits(tmp_path):
    """PLANT on a weed turns into DIG this turn and replays next turn for that worker only."""
    by_step = {
        0: {"farmer": ["PLANT", "WHEAT"], "hands": [["WATER"], ["PLANT", "CARROT"]], "market": []},
        1: {"farmer": ["PASS"], "hands": [["PASS"], ["PASS"]], "market": []},
    }
    reference, candidate = pair_for(tmp_path, by_step)
    blocked = make_observation(step=0, units=((4, 4), (3, 4), (2, 2)),
                               tiles=make_tiles(weeds=((4, 4), (2, 2))))
    free = make_observation(step=1, units=((4, 4), (3, 4), (2, 2)), tiles=make_tiles())

    assert candidate.act(deepcopy(blocked)) == reference.act(deepcopy(blocked))
    first = candidate.act(deepcopy(blocked))
    assert first["farmer"] == ["DIG"] and first["hands"][1] == ["DIG"]
    assert first["hands"][0] == ["WATER"], "an unblocked worker must not shift"

    second = candidate.act(deepcopy(free))
    assert second == reference.act(deepcopy(free))
    assert second["farmer"] == ["PLANT", "WHEAT"], "the blocked work has to come back next turn"
    assert second["hands"][1] == ["PLANT", "CARROT"]


def test_queue_expires_at_dawn_so_yesterday_work_never_spills(tmp_path):
    by_step = {
        23: {"farmer": ["PLANT", "WHEAT"], "hands": [], "market": []},
        24: {"farmer": ["PASS"], "hands": [], "market": []},
    }
    reference, candidate = pair_for(tmp_path, by_step)
    weed = make_observation(step=23, tiles=make_tiles(weeds=((4, 4),)))
    assert candidate.act(weed)["farmer"] == ["DIG"]
    after = candidate.act(make_observation(step=24, tiles=make_tiles()))
    assert after == reference.act(make_observation(step=24, tiles=make_tiles()))
    assert after["farmer"] == ["PASS"], "a queue that survives dawn is a different policy"


def test_advance_sale_bring_forward_one_turn(tmp_path):
    """A sale planned for next turn fires now when the projected shed can cover it.

    Step 1, not step 0: the parent skips the bring-forward on every fourth turn, so a test at step
    0 would pass for the wrong reason.
    """
    by_step = {
        2: {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WOOL", 2]]},
        3: {"farmer": ["PASS"], "hands": [], "market": []},
    }
    reference, candidate = pair_for(tmp_path, by_step)
    observation = make_observation(step=1, units=((4, 4),), shed={"WOOL": 5},
                                  prices={"WOOL": 6, "WHEAT": 5})
    got = candidate.act(deepcopy(observation))
    assert got == reference.act(deepcopy(observation))
    assert ["SELL", "WOOL", 2] in got["market"], "the bring-forward did not fire"


def test_debt_subtraction_removes_the_early_quantity_next_turn(tmp_path):
    """The turn that planned the sale must not sell it twice, and the ledger clears after one turn.

    Both agents see the same three steps, because the debt lives in per-player memory.
    """
    by_step = {
        2: {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WOOL", 2]]},
        3: {"farmer": ["PASS"], "hands": [], "market": []},
    }
    reference, candidate = pair_for(tmp_path, by_step)
    seen = {}
    for step in (1, 2, 3):
        observation = make_observation(step=step, units=((4, 4),), shed={"WOOL": 5},
                                      prices={"WOOL": 6, "WHEAT": 5})
        got = candidate.act(deepcopy(observation))
        assert got == reference.act(deepcopy(observation))
        seen[step] = got["market"]
    assert ["SELL", "WOOL", 2] in seen[1], "the bring-forward never fired"
    assert ["SELL", "WOOL", 0] in seen[2], "the slot is kept and the quantity emptied"
    assert seen[3] == [], "the debt ledger must clear after one turn"


def test_market_orders_are_truncated_to_ten(tmp_path):
    by_step = {0: {"farmer": ["PASS"], "hands": [],
                   "market": [["SELL", "WHEAT", 1] for _ in range(14)]}}
    reference, candidate = pair_for(tmp_path, by_step)
    observation = make_observation(step=0)
    got = candidate.act(deepcopy(observation))
    assert len(got["market"]) == parent.MAX_ORDERS
    assert got == reference.act(deepcopy(observation))


def test_step_718_liquidation_replaces_the_row(tmp_path):
    """On the last turn the whole row is rebuilt: shed-adjacent units DROP, everything sells."""
    planned = {"farmer": ["NORTH"], "hands": [["PASS"]], "market": [["BUY_SEED", "WHEAT", 3]]}
    by_step = {pc.LAST_STEP: planned, pc.LAST_STEP - 1: planned}
    reference, candidate = pair_for(tmp_path, by_step)
    observation = make_observation(
        step=pc.LAST_STEP,
        units=((4, 4), (2, 2)),
        shed={"WOOL": 3, "MILK": 2, "WHEAT": 1},
        inventories=[{"WHEAT": 2}, {"EGG": 1}],
        prices={"WHEAT": 5, "WOOL": 6, "MILK": 7},
    )
    got = candidate.act(deepcopy(observation))
    assert got == reference.act(deepcopy(observation))
    assert got["farmer"] == ["DROP"], "the shed-adjacent unit empties its inventory first"
    assert got["hands"] == [["PASS"]]
    assert got["market"] and all(order[0] == "SELL" for order in got["market"])
    assert got["market"] != planned["market"], "the planned buy must not survive liquidation"
    values = [-order[2] * observation["market"]["prices"][order[1]] for order in got["market"]]
    assert values == sorted(values), "liquidation sells the most valuable stock first"


# ------------------------------------------------------------------ the plan stub


def test_plan_mode_refuses_without_a_plan_instead_of_imitating_the_tape():
    """G2 filled ``plan_row`` in, and this keeps the invariant that made G1 worth running.

    The hazard is unchanged: a tape wearing plan clothing would let the ceiling measure the parent
    and call it a construction. So plan mode has to refuse when it has nothing to emit, and it has
    to refuse by name when it is handed an arm that is not in the registered family.
    """
    with pytest.raises(NotImplementedError) as info:
        pc.ProductionVolumeConstructor(mode=pc.MODE_PLAN)
    assert "tape" in str(info.value), "the refusal must name the hazard it is refusing"

    with pytest.raises(KeyError) as unknown:
        pc.plan_for_arm("se_everything_better")
    assert "unknown arm" in str(unknown.value)
    assert pc.ARM_PROBE in str(unknown.value), "the refusal has to name the family it does know"

    pc.reset_sessions()
    try:
        pc.DEFAULT_MODE = pc.MODE_PLAN
        with pytest.raises(pc.PlanModeNotImplemented):
            pc.agent(make_observation(step=0), None)
    finally:
        pc.DEFAULT_MODE = pc.MODE_COPY
        pc.reset_sessions()


def test_plan_mode_with_a_plan_emits_and_never_reads_a_tape_row():
    """The other half of the same claim: with a plan, plan mode answers, and it answers from it."""
    candidate = pc.ProductionVolumeConstructor(mode=pc.MODE_PLAN, plan=pc.plan_for_arm(pc.ARM_PROBE),
                                               tapes=[], costs=pc.Costs(),
                                               base_rows=scripted_rows({}))
    action = candidate.plan_row(make_observation(step=0), parent.DayState(), 0)
    assert set(action) == {"farmer", "hands", "market"}
    assert candidate.tapes == [], "plan mode must not reach a tape row behind the plan's back"


def test_copy_mode_does_not_reach_plan_row():
    candidate = pc.ProductionVolumeConstructor(folder=ROOT)
    with pytest.raises(NotImplementedError):
        candidate.plan_row(make_observation(step=0), parent.DayState(), 0)
    assert candidate.act(make_observation(step=0))["market"] is not None


def test_unknown_mode_is_refused_by_name():
    with pytest.raises(ValueError) as info:
        pc.ProductionVolumeConstructor(folder=ROOT, mode="beam")
    assert "unknown mode" in str(info.value)


# ------------------------------------------------------------------ plan validation


def test_parent_plan_is_valid_against_opening_facts():
    plan = pc.parent_plan(0)
    result = plan.require_valid()
    assert result.ok and result.reasons == ()
    summary = plan.summary()
    assert summary["n_plant"] == 239 and summary["n_build_coop"] == 5
    assert summary["n_build_pasture"] == 14
    assert summary["land_buy_steps"] == [150, 265]
    assert summary["n_parent_backed_placements"] == summary["n_placements"]
    assert all(placement.at is None for placement in plan.placements), (
        "a parent placement cannot carry a coordinate: the tape records none"
    )


def test_validation_refuses_a_placement_on_a_locked_quadrant():
    """SE is never bought by the parent, so nothing can be established there."""
    plan = pc.parent_plan(0).with_placement(
        pc.Placement(step=400, worker=1, verb="BUILD_COOP", at=(8, 8))
    )
    result = plan.validate()
    assert not result.ok
    assert any(reason.startswith("placement_locked_quadrant") for reason in result.reasons), (
        result.reasons
    )


def test_validation_refuses_a_placement_before_the_land_is_bought():
    """SW is the parent's second buy, so a plot there at step 200 sits on locked ground."""
    plan = pc.parent_plan(0).with_placement(
        pc.Placement(step=200, worker=1, verb="PLANT", crop="WHEAT", at=(7, 6))
    )
    result = plan.validate()
    assert any(reason.startswith("placement_locked_quadrant") for reason in result.reasons), (
        result.reasons
    )
    later = pc.parent_plan(0).with_placement(
        pc.Placement(step=300, worker=1, verb="PLANT", crop="WHEAT", at=(7, 6),
                     )
    ).with_purchase(pc.Purchase(step=290, order=("BUY_LAND",)))
    assert not any(r.startswith("placement_locked_quadrant")
                   for r in later.validate().reasons), later.validate().reasons


def test_validation_refuses_a_purchase_the_plan_cannot_pay_for():
    """60 melon seeds cost 4800 against 3000 in hand: the engine would just swallow the order."""
    plan = pc.parent_plan(0).with_purchase(
        pc.Purchase(step=10, order=("BUY_SEED", "MELON", 60))
    )
    result = plan.validate()
    assert not result.ok
    assert any(reason.startswith("unfunded_order") for reason in result.reasons), result.reasons
    assert "needs=4800" in "".join(result.reasons)


def test_a_declared_receipt_funds_the_same_purchase():
    """The funding check is arithmetic, not a blanket refusal of anything new."""
    plan = (
        pc.parent_plan(0)
        .with_purchase(pc.Purchase(step=10, order=("BUY_SEED", "MELON", 60)))
        .with_funding(pc.Funding(opening_money=3000, receipts=((5, 5000),)))
    )
    result = plan.validate()
    assert not any(reason.startswith("unfunded_order") for reason in result.reasons), (
        result.reasons
    )


def test_validation_refuses_plants_without_seeds():
    """The pinned engine drops every same-crop PLANT of a turn when demand passes supply."""
    plan = pc.parent_plan(0).with_purchase(
        pc.Purchase(step=700, order=("BUY_SEED", "MELON", 1))
    )
    for worker in (0, 1, 2):
        plan = plan.with_placement(
            pc.Placement(step=701, worker=worker, verb="PLANT", crop="MELON")
        )
    result = plan.validate()
    assert any(reason.startswith("seed_shortfall:MELON step=701")
               for reason in result.reasons), result.reasons


def test_validation_refuses_a_placement_the_plan_cannot_pricewise_reach():
    """A BUY_PRODUCT has a dynamic price, so an added one cannot be bounded here: fail closed."""
    plan = pc.parent_plan(0).with_purchase(
        pc.Purchase(step=50, order=("BUY_PRODUCT", "WHEAT", 4))
    )
    result = plan.validate()
    assert any(reason.startswith("unpriced_order") for reason in result.reasons), result.reasons


def test_require_valid_raises_every_reason_it_found():
    plan = (
        pc.parent_plan(0)
        # the parent already builds on unit 0 at step 7, so this second verb cannot happen
        .with_placement(pc.Placement(step=7, worker=0, verb="BUILD_PASTURE", crop="WHEAT",
                                    at=(11, 1)))
        .with_purchase(pc.Purchase(step=10, order=("BUY_SEED", "MELON", 600)))
    )
    with pytest.raises(pc.PlanRejected) as info:
        plan.require_valid()
    text = "; ".join(info.value.reasons)
    assert "placement_off_board" in text
    assert "placement_crop_on_build" in text
    assert "placement_unit_busy" in text
    assert "unfunded_order" in text
    assert info.value.result.checked["n_new_placements"] == 1


def test_one_unfunded_plant_names_itself_and_not_the_whole_season():
    """Anti-cascade: a parent plant is never charged a deficit of its own.

    Without this the reason list describes the parent's tape rather than the plan being refused,
    and a G2 candidate cannot tell its own mistake from an inherited one.
    """
    plan = pc.parent_plan(0).with_placement(
        pc.Placement(step=310, worker=0, verb="PLANT", crop="WHEAT")
    )
    result = plan.validate()
    shortfalls = [reason for reason in result.reasons if reason.startswith("seed_shortfall")]
    assert shortfalls == ["seed_shortfall:WHEAT step=310 new_plants=1 seeds=0"], shortfalls


def test_a_quadrant_already_open_in_the_observation_needs_no_declared_buy():
    """Validation reads decision-time state: what is open now is reachable now.

    A bare plan, not parent_plan: the parent's tape buys NE at step 150, which would let the same
    placement through on its declared buys alone and hide the observation-driven path.
    """
    plan = pc.LayoutPlan(
        placements=(pc.Placement(step=310, worker=0, verb="PLANT", crop="WHEAT", at=(7, 1)),),
        purchases=(pc.Purchase(step=300, order=("BUY_SEED", "WHEAT", 1)),),
        origin="one plot on ground the observation says is open",
    )
    observation = make_observation(step=300, unlocked=("NW", "NE"))
    result = plan.validate(pc.PlanFacts.from_observation(observation))
    assert not any(reason.startswith("placement_locked_quadrant")
                   for reason in result.reasons), result.reasons
    assert result.checked["unlocked_quadrants"] == ["NW", "NE"]
    assert result.checked["money_at_adoption"] == 3000
    assert result.checked["plan_quotes_parent_rows"] is False
    still_locked = plan.validate(pc.PlanFacts.opening())
    assert any(reason.startswith("placement_locked_quadrant") and "quadrant=NE" in reason
               for reason in still_locked.reasons), still_locked.reasons


def test_validation_names_an_occupied_tile():
    observation = make_observation(step=0, tiles=make_tiles(plants=((7, 1, "WHEAT"),)))
    facts = pc.PlanFacts.from_observation(observation)
    plan = pc.parent_plan(0).with_placement(
        pc.Placement(step=5, worker=1, verb="BUILD_COOP", at=(7, 1))
    )
    result = plan.validate(facts)
    assert any(reason.startswith("placement_tile_occupied") and "PLANT" in reason
               for reason in result.reasons), result.reasons


def test_parent_plan_duties_name_the_unit_binding():
    plan = pc.parent_plan(0)
    by_worker = {duty.worker: duty for duty in plan.duties}
    assert set(plan.summary()["crops"]) == {"WHEAT", "CARROT", "MELON", "STRAWBERRY"}
    assert all(duty.jobs > 0 for duty in plan.duties)
    assert "PLANT" in by_worker[0].work and by_worker[0].walking > 0
    assert max(by_worker) >= 5, "the parent runs more than one hired unit; a one-slot binding is wrong"


def test_validation_uses_the_engine_prices_not_a_stale_literal():
    """The literals in the tool are a fallback; the source actually used is named in the result."""
    costs = pc.engine_costs()
    assert costs.seed == pc.PINNED_SEED_COSTS
    assert costs.animal == pc.PINNED_ANIMAL_COSTS
    assert costs.land_prices == pc.PINNED_LAND_PRICES
    assert costs.land_order == pc.PINNED_LAND_ORDER
    assert "installed engine module" in costs.source


def test_hire_price_follows_the_fibonacci_the_engine_uses():
    costs = pc.Costs()
    assert [costs.order_cost(("HIRE",), hires_today=n) for n in range(6)] == [1, 1, 2, 3, 5, 8]
    assert costs.order_cost(("BUY_LAND",), land_buys_done=1) == 2000


# ------------------------------------------------------------------- offline contract


def test_module_is_offline_only_and_prints_nothing_per_step():
    """Only the standard library plus the parent, and the only stdout is the CLI's one report."""
    source = Path(pc.__file__).read_text(encoding="utf-8")
    imported = set()
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("import "):
            token = stripped[len("import "):].split(" ")[0].split(" as ")[0]
        elif stripped.startswith("from "):
            token = stripped[len("from "):].split(" ")[0]
        else:
            continue
        imported.add(token.split(".")[0])
    allowed = {"argparse", "json", "sys", "copy", "dataclasses", "pathlib", "__future__",
               "main", "tools", "kaggle_environments"}
    assert imported <= allowed, sorted(imported - allowed)
    assert "subprocess" not in imported and "socket" not in imported
    main_at = source.index("def main(")
    printed = [i for i, _ in enumerate(source) if source.startswith("print(", i)]
    assert printed, "the CLI must print its one report"
    for where in printed:
        assert where > main_at, "printing outside main() means printing per step"


def test_identity_reference_matches_this_cards_evidence():
    """The constants the tool falls back on must not drift from the recorded reference.

    The recorded file wraps the report under an ``identity`` key, so a reader that took the top
    level would find no ``digest`` there, fall back to the module constant and still name the file
    as its source. Both shapes are asserted below.
    """
    text = Path(pc.REFERENCE_FILE).read_text(encoding="utf-8")
    assert text.lstrip().startswith("{"), (
        "the reference is expected to parse as JSON; the file's own note says it was written from "
        "the first brace of the command's output, because the engine prints an unrelated import "
        "warning ahead of it"
    )
    payload = json.loads(text)["identity"]
    assert payload["digest"] == pc.EXPECTED_DIGEST
    assert payload["reward"] == pc.EXPECTED_REWARD
    assert payload["n_actions"] == pc.N_ACTIONS == 719
    assert payload["ok"] is True and payload["crash"] is None
    assert payload["route"]["pair"] == ["SMOOTHIE_SHOP", "YARN_STORE"]
    assert payload["route"]["plan_id"] == 8


def test_load_reference_names_the_source_it_used(tmp_path):
    """A reference with no stated source is not usable as evidence."""
    reference = pc.load_reference()
    assert reference["source"].startswith("evidence file "), reference["source"]
    assert reference["digest"] == pc.EXPECTED_DIGEST
    assert reference["reward"] == pc.EXPECTED_REWARD
    assert set(reference["source_fields"]) == {"digest", "reward", "n_actions"}
    assert reference["source_fields"]["digest"].startswith("evidence file "), (
        "the digest must come from the file, not from the constant that happens to equal it")

    clean = tmp_path / "reference.json"
    clean.write_text(json.dumps({"digest": "abc", "reward": 12.0, "n_actions": 719}),
                     encoding="utf-8")
    read = pc.load_reference(clean)
    assert read["digest"] == "abc" and read["reward"] == 12.0
    assert read["source"].startswith("evidence file ")
    assert str(tmp_path.name) in read["source"]

    wrapped = tmp_path / "wrapped.json"
    wrapped.write_text(json.dumps({"identity": {"digest": "def", "reward": 4.0}}),
                       encoding="utf-8")
    nested = pc.load_reference(wrapped)
    assert nested["digest"] == "def" and nested["reward"] == 4.0
    assert nested["source_fields"]["n_actions"].startswith("module constant"), (
        nested["source_fields"])

    missing = pc.load_reference(tmp_path / "does-not-exist.json")
    assert "not parseable JSON" in missing["source_fields"]["digest"], missing["source"]
    assert missing["digest"] == pc.EXPECTED_DIGEST

    noisy = tmp_path / "stderr-prefixed.json"
    noisy.write_text("Loading environment open_spiel_env failed: no pyspiel\nnot json at all",
                     encoding="utf-8")
    unread = pc.load_reference(noisy)
    assert "not parseable JSON" in unread["source"], unread["source"]


def test_help_answers_without_touching_the_engine():
    parser = pc._build_parser()
    assert parser.get_default("mode") == pc.MODE_COPY
    with pytest.raises(SystemExit):
        parser.parse_args(["--mode", "beam"])


# --------------------------------------------------------------------- the G2 emitter
#
# Everything below is about plan mode: the tile-verb refusals, the one-call-one-answer property and
# the seed rule that makes a whole batch of plants vanish. No engine episode and no simulator run is
# needed for any of it; the observations are fabricated here.


SE_PLOT = (5, 5)
OPEN_SE = ("NW", "NE", "SW", "SE")
BOUGHT = ("NW", "NE", "SW")


def posted_plan(worker=1, crop="WHEAT", at=SE_PLOT, mode="all", step=312):
    """The smallest plan that exercises the emitter: one unit, one plot, one land buy before it."""
    return (pc.parent_plan(0)
            .with_purchase(pc.Purchase(step=300, order=("BUY_LAND",)))
            .with_purchase(pc.Purchase(step=301, order=("BUY_SEED", crop, 1)))
            .with_shift(pc.Shift(worker=worker, from_step=300, to_step=pc.LAST_STEP, mode=mode))
            .with_placement(pc.Placement(step=step, worker=worker, verb="PLANT", crop=crop, at=at)))


def plan_candidate(plan, by_step, facts=None):
    return pc.ProductionVolumeConstructor(
        mode=pc.MODE_PLAN, plan=plan, tapes=[], costs=pc.Costs(), base_rows=scripted_rows(by_step),
        facts=facts or pc.PlanFacts(step=300, money=20000, unlocked_quadrants=BOUGHT))


def posted_observation(step, units=((4, 4), (5, 4)), tiles=None, seeds=None, money=20000,
                       unlocked=BOUGHT):
    return make_observation(step=step, units=units, tiles=tiles, seeds=seeds, money=money,
                            unlocked=unlocked)


def planted(crop="WHEAT", watered=False, yield_units=1, planted_day=14):
    return {"kind": "PLANT", "crop": crop, "planted_day": planted_day, "watered_today": watered,
            "consecutive_unwatered": 0, "yield_units": yield_units, "max_lifespan_step": 480,
            "fertilized_until_day": -1}


def tiles_with(*entries, unlocked=OPEN_SE):
    locked = tuple(q for q in ("NE", "SW", "SE") if q not in unlocked)
    tiles = make_tiles(locked_quadrants=locked)
    for (x, y), tile in entries:
        tiles[y][x] = tile
    return tiles


def test_plan_mode_refuses_to_plant_on_a_locked_tile():
    """SE is locked in this observation, so the plan may walk toward it but never verb on it."""
    candidate = plan_candidate(posted_plan(), {312: {"farmer": ["PASS"], "hands": [["PASS"]],
                                                     "market": []}})
    locked = posted_observation(312, tiles=tiles_with(), unlocked=BOUGHT, seeds={"WHEAT": 4})
    verbs = [candidate.plan_row(locked, parent.DayState(), step)["hands"][0]
             for step in range(312, 330)]
    assert all(verb[0] in pc.MOVE_VERBS + ("PASS",) for verb in verbs), verbs
    assert "PLANT" not in [verb[0] for verb in verbs]
    assert any(verb[0] in pc.MOVE_VERBS for verb in verbs), \
        "a plan that cannot act on the tile must still be trying to reach it"


def test_plan_mode_refuses_to_plant_or_build_on_an_occupied_tile():
    """The pinned engine swallows a PLANT on a non-empty tile and the turn is gone: refuse it."""
    standing = posted_observation(312, units=((4, 4), SE_PLOT), seeds={"WHEAT": 4},
                                  tiles=tiles_with((SE_PLOT, planted())))
    action = plan_candidate(posted_plan(), {312: {"farmer": ["PASS"], "hands": [["PASS"]],
                                                  "market": []}}).plan_row(
        standing, parent.DayState(), 312)
    assert action["hands"][0][0] != "PLANT", action

    build_plan = posted_plan().with_placement(
        pc.Placement(step=313, worker=1, verb="BUILD_PASTURE", at=(6, 5)))
    occupied = posted_observation(312, units=((4, 4), (6, 5)), seeds={"WHEAT": 4},
                                  tiles=tiles_with(((6, 5), planted(crop="CARROT"))))
    built = plan_candidate(build_plan, {312: {"farmer": ["PASS"], "hands": [["PASS"]],
                                              "market": []}})
    standing = posted_observation(313, units=((4, 4), (6, 5)), seeds={"WHEAT": 4},
                                  tiles=tiles_with(((6, 5), planted(crop="CARROT"))))
    assert built.plan_row(standing, parent.DayState(), 313)["hands"][0] != ["BUILD_PASTURE"]
    empty = posted_observation(313, units=((4, 4), (6, 5)), seeds={"WHEAT": 4},
                               tiles=tiles_with())
    assert built.plan_row(empty, parent.DayState(), 313)["hands"][0] == ["BUILD_PASTURE"]


def test_plan_mode_waters_a_still_growing_plant_before_harvesting_a_finished_one():
    """Harvesting at first_yield_day banks one unit; the same tile watered twice banks three."""
    candidate = plan_candidate(posted_plan(), {360: {"farmer": ["PASS"], "hands": [["PASS"]],
                                                     "market": []}})
    growing = posted_observation(360, units=((4, 4), SE_PLOT), seeds={"WHEAT": 4},
                                 tiles=tiles_with((SE_PLOT, planted())))
    assert candidate.plan_row(growing, parent.DayState(), 360)["hands"][0] == ["WATER"]
    spent = posted_observation(360, units=((4, 4), SE_PLOT), seeds={"WHEAT": 4},
                               tiles=tiles_with((SE_PLOT, planted(watered=True, yield_units=4,
                                                                  planted_day=2))))
    assert candidate.plan_row(spent, parent.DayState(), 360)["hands"][0] == ["HARVEST"]


def test_plan_row_is_the_same_row_when_asked_twice():
    """Determinism: no set or dict iteration order may reach a decision."""
    plan = posted_plan()
    by_step = {312: {"farmer": ["PASS"], "hands": [["PASS"], ["PASS"]],
                     "market": [["SELL", "WHEAT", 2]]}}
    observation = posted_observation(312, units=((4, 4), (5, 4), (4, 5)),
                                     tiles=tiles_with(), seeds={"WHEAT": 3})
    first = None
    for _ in range(5):
        action = plan_candidate(plan, by_step).plan_row(
            json.loads(json.dumps(observation)), parent.DayState(), 312, plan_stock={"WHEAT": 2})
        first = first if first is not None else action
        assert action == first, action
    keeper = plan_candidate(plan, by_step)
    keeper.plan_row(json.loads(json.dumps(observation)), parent.DayState(), 400)
    keeper.plan_row(json.loads(json.dumps(observation)), parent.DayState(), 401)
    again = keeper.plan_row(json.loads(json.dumps(observation)), parent.DayState(), 312,
                            plan_stock={"WHEAT": 2})
    assert again == first, "a later call changed an earlier step's answer"


def test_plan_mode_does_not_add_a_plant_that_would_drop_the_turns_whole_crop_batch():
    """Demand above seeds turns every same-crop PLANT of the turn into PASS, so a plan that pushes
    the turn over that line destroys the parent's own plants with it."""
    by_step = {312: {"farmer": ["PLANT", "WHEAT"], "hands": [["PASS"], ["PLANT", "WHEAT"]],
                     "market": []}}
    tight = posted_observation(312, units=((4, 4), SE_PLOT, (6, 5)), tiles=tiles_with(),
                              seeds={"WHEAT": 2})
    action = plan_candidate(posted_plan(), by_step).plan_row(tight, parent.DayState(), 312)
    assert action["hands"][0] == ["PASS"], action
    assert action["farmer"] == ["PLANT", "WHEAT"] and action["hands"][1] == ["PLANT", "WHEAT"]

    room = posted_observation(312, units=((4, 4), SE_PLOT, (6, 5)), tiles=tiles_with(),
                              seeds={"WHEAT": 3})
    with_room = plan_candidate(posted_plan(), by_step).plan_row(room, parent.DayState(), 312)
    assert with_room["hands"][0] == ["PLANT", "WHEAT"], with_room


def test_probe_arm_returns_the_base_row_on_every_step():
    """The representation's own zero: with no shift and no order of its own, plan mode is identity.

    This is the property the fastsim probe cluster rests on, checked on rows rather than on a
    simulator final, so it holds in a fresh clone with no binaries and no recorded traces.
    """
    by_step = {7: {"farmer": ["PLANT", "MELON"], "hands": [["WATER"]],
                   "market": [["BUY_SEED", "MELON", 2]]},
               24: {"farmer": ["NORTH"], "hands": [], "market": [["SELL", "WHEAT", 3]]}}
    rows = scripted_rows(by_step)
    candidate = plan_candidate(pc.parent_plan(0), by_step)
    for step in range(pc.N_ACTIONS):
        observation = posted_observation(step, units=((4, 4), (5, 4), (4, 5)))
        assert candidate.plan_row(observation, parent.DayState(), step) == rows[step], step


def test_idle_shift_never_displaces_a_planned_verb():
    """``mode="idle"`` may only consume turns the base row leaves as PASS, never a verb."""
    by_step = {312: {"farmer": ["PASS"], "hands": [["WATER"]], "market": []}}
    standing = posted_observation(312, units=((4, 4), SE_PLOT), tiles=tiles_with(),
                                  seeds={"WHEAT": 1})
    kept = plan_candidate(posted_plan(mode="idle"), by_step).plan_row(standing,
                                                                      parent.DayState(), 312)
    assert kept["hands"][0] == ["WATER"], kept

    idle_only = {312: {"farmer": ["PASS"], "hands": [["PASS"]], "market": []}}
    empty_at_hand = tiles_with((SE_PLOT, None))
    free = posted_observation(312, units=((4, 4), SE_PLOT), tiles=empty_at_hand,
                              seeds={"WHEAT": 1})
    turned = plan_candidate(posted_plan(mode="idle"), idle_only).plan_row(
        free, parent.DayState(), 312)["hands"][0]
    assert turned[0] != "PASS", "an idle turn standing on a plantable tile should be used"


def test_validation_refuses_a_placement_outside_any_duty_shift():
    plan = (pc.parent_plan(0)
            .with_shift(pc.Shift(worker=1, from_step=400, to_step=500))
            .with_placement(pc.Placement(step=312, worker=1, verb="PLANT", crop="WHEAT",
                                         at=SE_PLOT)))
    reasons = plan.validate().reasons
    assert any(reason.startswith("placement_outside_shift") for reason in reasons), reasons


def test_validation_refuses_two_windows_that_overlap_on_one_unit():
    """``shift_for`` would otherwise pick between them by list order, which is what this rule
    exists to make impossible. Different units may of course work the same window."""
    plan = (pc.parent_plan(0)
            .with_shift(pc.Shift(worker=1, from_step=300, to_step=400))
            .with_shift(pc.Shift(worker=1, from_step=390, to_step=500)))
    reasons = plan.validate().reasons
    assert any(reason.startswith("shift_collision:unit=1") for reason in reasons), reasons
    second = plan.with_shift(pc.Shift(worker=2, from_step=300, to_step=400))
    assert not any(reason.startswith("shift_collision:unit=2")
                   for reason in second.validate().reasons), second.validate().reasons


def test_every_registered_arm_is_a_valid_layout_on_recorded_cash():
    """The family is small, named, and each member survives validation at the cash the parent had.

    A frozen family that cannot be drawn is not a ceiling measurement, it is a bug report.
    """
    family = pc.arm_family()
    strategy = sorted(name for name in family if name != pc.ARM_PROBE)
    assert 3 <= len(strategy) <= 6, strategy
    assert pc.ARM_PROBE in family, "the probe is the ceiling's own zero"
    facts = pc.PlanFacts(step=pc.LAND_STEP, money=14000, unlocked_quadrants=BOUGHT)
    for name, plan in sorted(family.items()):
        result = plan.validate(facts, costs=pc.Costs())
        assert result.ok, "%s: %s" % (name, result.reasons[:4])
    assert pc.plan_for_arm("se_melon_tour_one_unit").shifts, "a touring arm needs its windows"
    assert not pc.plan_for_arm(pc.ARM_PROBE).shifts, "the probe must post nobody"
    for name, plan in sorted(family.items()):
        if name == pc.ARM_PROBE:
            continue
        assert plan.summary()["n_plant"] >= 1 or name == "se_land_only", name


def test_pinned_growth_tables_are_the_engines_own():
    """The emitter's harvest and watering decisions read these, so a stale literal is a wrong plan."""
    module = pytest.importorskip("kaggle_environments.envs.kaggriculture.kaggriculture")
    assert pc.PINNED_CROPS == {crop: dict(spec) for crop, spec in module.CROPS.items()}
    assert pc.PINNED_ANIMALS == {name: dict(spec) for name, spec in module.ANIMALS.items()}


# ------------------------------------------------------------- the G2 driver's fail-closed rules


class _point_at:
    """Point the ceiling driver's substrate constants at a temporary directory."""

    def __init__(self, root):
        self.root = Path(root)

    def __enter__(self):
        self.saved = (ceiling.REFS, ceiling.ROLLOUT)
        ceiling.REFS = self.root / "refs"
        ceiling.ROLLOUT = self.root / "rollout.exe"
        return self

    def __exit__(self, *exc):
        ceiling.REFS, ceiling.ROLLOUT = self.saved


def _fake_refs(refs, seeds):
    refs.mkdir(parents=True, exist_ok=True)
    rows = {}
    for seed in seeds:
        path = refs / ("ref_%d.txt" % seed)
        path.write_text(
            "%d 1\nCONFIG 720 10 3000 10 24 100 0.005 3 4 24 1\n1 0 0 0 1\n1 0 0 0 1\nTRUTH\n"
            "3000 3000 1 1 1 1 1 1 1 1 1 1\n" % seed, encoding="utf-8", newline="\n")
        rows[str(seed)] = {"sha256": ceiling.sha256_file(path), "final": [3000.0, 3000.0],
                           "statuses": ["DONE", "DONE"]}
    (refs / "refs_manifest.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


def test_the_driver_refuses_a_seed_it_has_no_reference_trace_for(tmp_path):
    """Fail closed: an arm measured against nothing would still print a paired number."""
    with _point_at(tmp_path):
        _fake_refs(ceiling.REFS, [1900000])
        problems = ceiling.missing_reference_traces([1900000, 1900007])
    text = "\n".join(problems)
    assert len(problems) == 2, problems          # rollout.exe is absent too in a fresh clone
    assert "ref_1900007.txt" in text
    assert "tools/fastsim_record_refs.py --band 1900007 1900007" in text
    with _point_at(tmp_path):
        (tmp_path / "rollout.exe").write_text("", encoding="utf-8")
        with pytest.raises(SystemExit) as refused:
            ceiling.require_traces([1900000, 1900007])
    assert "G2 ceiling cannot run" in str(refused.value)
    assert "1900007" in str(refused.value)


def test_the_driver_refuses_a_trace_whose_hash_left_the_manifest(tmp_path):
    """The trace *is* the parent arm of the pair, so a drifted file is a drifted baseline."""
    with _point_at(tmp_path):
        _fake_refs(ceiling.REFS, [1900000])
        (ceiling.REFS / "ref_1900000.txt").write_text("tampered\n", encoding="utf-8")
        problems = ceiling.missing_reference_traces([1900000])
    assert any("does not match the audited manifest" in problem for problem in problems), problems


def test_roundtrip_of_a_recorded_trace_is_exact_or_the_run_stops(tmp_path):
    """decode -> encode must return the identical triples, both seats, before any arm is trusted."""
    with _point_at(tmp_path):
        _fake_refs(ceiling.REFS, [1900000])
        trace = ceiling.fs.load_trace(str(ceiling.REFS / "ref_1900000.txt"))
        assert ceiling.roundtrip_is_exact(trace) is None
    broken = {"turns": [[([(99, 0, 1)], ()), ([(0, 0, 1)], ())]]}
    assert ceiling.roundtrip_is_exact(broken) is not None


def test_paired_statistics_are_a_hand_checkable_number():
    """One-sided 95% lower bound with Student t at n-1 degrees of freedom, not a normal z."""
    stats = ceiling.paired_statistics([100.0, 300.0, -100.0, 200.0, 0.0])
    assert stats["n_clusters"] == 5
    assert stats["mean_gain"] == pytest.approx(100.0)
    assert stats["positive_clusters"] == 3 and stats["zero_clusters"] == 1
    assert stats["t_one_sided_95"] == ceiling.T_ONE_SIDED_95[4]
    expected = 100.0 - stats["t_one_sided_95"] * stats["sd"] / (5 ** 0.5)
    assert stats["lower_bound_95_one_sided"] == pytest.approx(round(expected, 1))
    with pytest.raises(ValueError):
        ceiling.paired_statistics([100.0])


def test_a_probe_that_moves_the_number_is_a_tooling_failure_not_a_result():
    """The verdict function must refuse to call a non-zero identity probe anything at all."""
    arms = {pc.ARM_PROBE: {"mean_gain": 0.0, "passes_frozen_line": False},
            "se_melon_tour_one_unit": {"mean_gain": -25000.0, "passes_frozen_line": False}}
    assert ceiling.verdict(arms)["status"] == "DECIDED_CONSTRUCTION_NO_HEADROOM"
    broken = {pc.ARM_PROBE: {"mean_gain": 12.0, "passes_frozen_line": False},
              "se_melon_tour_one_unit": {"mean_gain": 9000.0, "passes_frozen_line": True}}
    assert ceiling.verdict(broken)["status"] == "TOOLING_FAILURE"


def test_the_ceiling_driver_never_touches_the_engine():
    """Gate G2 spends zero Python-engine games, and the import list is the checkable form of that."""
    imported = set()
    for line in Path(ceiling.__file__).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("import "):
            imported.add(stripped[len("import "):].split(" ")[0].split(" as ")[0].split(".")[0])
        elif stripped.startswith("from "):
            imported.add(stripped[len("from "):].split(" ")[0].split(".")[0])
    assert "kaggle_environments" not in imported, sorted(imported)
    assert "env.run" not in Path(ceiling.__file__).read_text(encoding="utf-8")
    assert imported <= {"__future__", "argparse", "hashlib", "json", "math", "os", "statistics",
                        "subprocess", "sys", "time", "copy", "pathlib", "path", "export_trace",
                        "fastsim_search", "production_volume_constructor", "production_volume_ceiling",
                        "scan_parent_stream"}, sorted(imported)
