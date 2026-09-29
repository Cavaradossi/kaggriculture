"""Contract tests for the order-slot-position bound (SALES-ALLOC-01 decision side).

Read `tools/sell_slot_order_bound.py` for the mechanism. The short version, pinned here against
the shape of real recorded rows: inside one turn the engine quotes ONE price per iteration and
both players commit at that same inventory, so two players selling the same good in overlapping
slots are paid identical falling prices, and a player whose same-good order sits behind the
opponent's pays the tail of that fall. The bounds are tested against those three facts, and the
go/no-go rule that refuses to close an axis while the brackets disagree is tested too.

A bound is only a lever if some legal action reaches it. The queue is drained by position, and no
position is earlier than slot 0, so a step where the opponent parked that good at slot 0 cannot be
got ahead of at all however we reorder our own array. Those steps are partitioned out and the
funding line is tested against what is left.
"""
import pytest

from kaggle_environments.envs.kaggriculture.kaggriculture import market_price
from tools.sell_slot_order_bound import (
    base_inventory_for_quote,
    decide,
    ideal_sell_revenue,
    order_array_alignment,
    queue_geometry,
    reachable_partition,
    season_summary,
    sells_by_step_from_rows,
    sell_order_slots,
    slot_order_gain,
)


def price_walk(start, units, item="MILK", step=1):
    return sum(market_price(item, start + step * offset) for offset in range(units))


def make_row(prices):
    return {"units": len(prices), "coins": float(sum(prices)),
            "prices": [float(price) for price in prices]}


def inventories(mapping):
    return {(int(step), str(item)): int(value) for (step, item), value in mapping.items()}


def test_ideal_revenue_walks_the_inventory_up_one_unit_per_committed_sale():
    assert ideal_sell_revenue("MILK", 10_000, 3) == pytest.approx(price_walk(10_000, 3), abs=0.001)


def test_ideal_revenue_of_zero_units_is_zero():
    assert ideal_sell_revenue("MILK", 10_000, 0) == 0.0


def test_rows_keep_the_per_unit_prices_in_the_order_the_engine_paid_them():
    rows = [
        (5, 0, "SELL", "MILK", 90.0, True),
        (5, 0, "SELL", "MILK", 89.0, True),
        (5, 1, "SELL", "MILK", 88.0, True),
        (6, 0, "SELL", "WHEAT", 40.0, True),
        (6, 0, "SELL", "WHEAT", 0.0, False),
    ]
    assert sells_by_step_from_rows(rows, 0) == {
        (5, "MILK"): make_row([90.0, 89.0]), (6, "WHEAT"): make_row([40.0])}
    assert sells_by_step_from_rows(rows)[(5, "MILK")]["units"] == 3


def test_base_is_read_off_the_price_the_engine_actually_quoted_not_the_observed_inventory():
    quote = market_price("WOOL", 10_033)
    assert base_inventory_for_quote("WOOL", quote, 10_033)["base"] == 10_033
    shifted = base_inventory_for_quote("WOOL", quote, 10_040)
    assert abs(shifted["base"] - 10_033) <= 20 and shifted["offset"] != 0


def test_an_uncontested_step_gains_nothing_under_any_bound():
    start = 10_000
    ours = {(5, "MILK"): make_row([market_price("MILK", start + k) for k in range(3)])}
    out = slot_order_gain(ours, {}, ours, inventories({(5, "MILK"): start}))
    assert out["position_swap_gain"] == pytest.approx(0.0, abs=0.001)
    assert out["union_top_gain"] == pytest.approx(0.0, abs=0.001)
    assert out["solo_walk_gain"] == pytest.approx(0.0, abs=0.001)
    assert out["contested_steps"] == 0 and out["unresolved_steps"] == 0


def test_a_paired_step_wins_us_nothing_by_position_swap_because_both_seats_were_quoted_alike():
    start = 10_000
    ours = make_row([market_price("MILK", start + 2 * k) for k in range(3)])
    theirs = make_row([market_price("MILK", start + 2 * k) for k in range(4)])
    out = slot_order_gain({(5, "MILK"): ours}, {(5, "MILK"): theirs},
                          {(5, "MILK"): make_row(ours["prices"] + theirs["prices"])},
                          inventories({(5, "MILK"): start}))
    assert out["contested_steps"] == 1
    assert out["position_swap_gain"] == pytest.approx(0.0, abs=0.001)
    assert out["walk_model_refusals"] == 0
    assert out["solo_walk_gain"] > 0.0


def test_the_position_swap_bound_pays_us_the_price_the_opponent_actually_collected_ahead_of_us():
    start = 10_000
    theirs = make_row([market_price("MILK", start + k) for k in range(4)])
    ours = make_row([market_price("MILK", start + 4 + k) for k in range(2)])
    out = slot_order_gain({(5, "MILK"): ours}, {(5, "MILK"): theirs},
                          {(5, "MILK"): make_row(ours["prices"] + theirs["prices"])},
                          inventories({(5, "MILK"): start}))
    assert out["position_swap_gain"] == pytest.approx(
        sum(theirs["prices"][:2]) - sum(ours["prices"]), abs=0.001)
    assert out["position_swap_gain"] > 0.0


def test_the_union_bound_is_looser_than_the_swap_bound_and_says_so_in_its_own_number():
    start = 10_000
    ours = make_row([market_price("MILK", start + 2 * k) for k in range(3)])
    theirs = make_row([market_price("MILK", start + 2 * k) for k in range(4)])
    out = slot_order_gain({(5, "MILK"): ours}, {(5, "MILK"): theirs},
                          {(5, "MILK"): make_row(ours["prices"] + theirs["prices"])},
                          inventories({(5, "MILK"): start}))
    assert out["union_top_gain"] > out["position_swap_gain"]


def test_a_price_the_two_player_walk_cannot_produce_is_refused_not_banked():
    start = 10_000
    ours = make_row([market_price("MILK", start), 1.0])
    out = slot_order_gain({(5, "MILK"): ours}, {(5, "MILK"): make_row([market_price("MILK", start)])},
                          {(5, "MILK"): ours}, inventories({(5, "MILK"): start}))
    assert out["walk_model_refusals"] == 1
    assert out["solo_walk_gain"] == pytest.approx(0.0, abs=0.001)


def test_a_step_where_only_the_opponent_sold_contributes_nothing():
    out = slot_order_gain({}, {(7, "WOOL"): make_row([100.0, 90.0])}, {},
                          inventories({(7, "WOOL"): 9_500}))
    assert out["position_swap_gain"] == pytest.approx(0.0, abs=0.001)
    assert out["rows"] == []


def test_a_missing_inventory_reading_is_refused_instead_of_priced_at_zero():
    with pytest.raises(KeyError):
        slot_order_gain({(9, "EGG"): make_row([50.0, 50.0])}, {}, {}, {})


def test_the_verdict_brackets_with_the_walk_floor_and_the_union_ceiling():
    bounds = {"solo_walk_gain": {"mean": 10.0}, "reachable_solo_walk_gain": {"mean": 10.0},
              "union_top_gain": {"mean": 900.0}, "position_swap_gain": {"mean": 0.0}}
    controls = {"unresolved_steps_total": 0, "labels_without_our_order": 0,
                "gain_without_opponent_order_rows": 0,
                "gain_without_a_shared_slot_rows": 0}
    assert decide(bounds, controls, 700.0) == "BRACKETS_STRADDLE_THE_LINE_UNRESOLVED"
    tight = {"solo_walk_gain": {"mean": 20.0}, "reachable_solo_walk_gain": {"mean": 20.0},
             "union_top_gain": {"mean": 699.0}, "position_swap_gain": {"mean": 0.0}}
    assert decide(tight, controls, 700.0) == "BOTH_BOUNDS_BELOW_FUNDING_LINE_CLOSE_AXIS"
    funded = {"solo_walk_gain": {"mean": 2_068.0}, "reachable_solo_walk_gain": {"mean": 701.0},
              "union_top_gain": {"mean": 1_900.0}, "position_swap_gain": {"mean": 24.0}}
    assert decide(funded, controls, 700.0) == "AT_OR_ABOVE_FUNDING_LINE_CARD_ALLOWED"
    broken = {"solo_walk_gain": {"mean": 0.0}, "reachable_solo_walk_gain": {"mean": 0.0},
              "union_top_gain": {"mean": 0.0}, "position_swap_gain": {"mean": 0.0}}
    assert decide(broken, {**controls, "unresolved_steps_total": 3}, 700.0) == \
        "CONTROLS_FAILED_INSTRUMENT_NOT_TRUSTWORTHY"


def test_an_unreachable_walk_floor_does_not_fund_a_card_even_when_the_raw_floor_clears():
    """The whole +2,068 measured on the recorded corpus sat at slot 0 would fund nothing."""
    bounds = {"solo_walk_gain": {"mean": 2_068.0}, "reachable_solo_walk_gain": {"mean": 31.0},
              "union_top_gain": {"mean": 3_606.0}, "position_swap_gain": {"mean": 124.0}}
    controls = {"unresolved_steps_total": 0, "labels_without_our_order": 0,
                "gain_without_opponent_order_rows": 0,
                "gain_without_a_shared_slot_rows": 0}
    assert decide(bounds, controls, 700.0) == "BRACKETS_STRADDLE_THE_LINE_UNRESOLVED"


def test_a_gain_we_cannot_explain_by_the_opponent_ordering_is_a_control_failure():
    bounds = {"solo_walk_gain": {"mean": 5_000.0}, "reachable_solo_walk_gain": {"mean": 5_000.0},
              "union_top_gain": {"mean": 9_000.0}, "position_swap_gain": {"mean": 0.0}}
    controls = {"unresolved_steps_total": 0, "labels_without_our_order": 0,
                "gain_without_opponent_order_rows": 4,
                "gain_without_a_shared_slot_rows": 0}
    assert decide(bounds, controls, 700.0) == "CONTROLS_FAILED_INSTRUMENT_NOT_TRUSTWORTHY"
    lagged = {**controls, "labels_without_our_order": 3}
    assert decide(bounds, lagged, 700.0) == "CONTROLS_FAILED_INSTRUMENT_NOT_TRUSTWORTHY"


def paired_step(start=10_000):
    """Our three units and their four units quoted alike at one step: the paired walk."""
    ours = {(5, "MILK"): make_row([market_price("MILK", start + 2 * k) for k in range(3)])}
    theirs = {(5, "MILK"): make_row([market_price("MILK", start + 2 * k) for k in range(4)])}
    pooled = {(5, "MILK"): make_row(ours[(5, "MILK")]["prices"] + theirs[(5, "MILK")]["prices"])}
    out = slot_order_gain(ours, theirs, pooled, inventories({(5, "MILK"): start}))
    assert out["solo_walk_gain"] > 0.0
    return out


def test_the_queue_position_is_the_slot_index_the_engine_iterates_at():
    assert sell_order_slots([]) == {}
    assert sell_order_slots([["HIRE"], ["SELL", "MILK", 3], ["SELL", "WHEAT", 2]]) == \
        {"MILK": [1], "WHEAT": [2]}
    assert sell_order_slots([["SELL", "MILK", 1], ["SELL", "MILK", 4]]) == {"MILK": [0, 1]}


def test_a_dead_slot_still_holds_the_later_orders_where_they_are():
    assert sell_order_slots([["SELL", "MILK", 0], ["SELL", "EGG"], ["SELL", "WOOL", 2]]) == \
        {"WOOL": [2]}


def test_orders_past_the_per_turn_cap_are_never_iterated_so_they_have_no_position():
    padded = [["PASS"] for _ in range(10)] + [["SELL", "MILK", 2]]
    assert sell_order_slots(padded) == {}
    assert sell_order_slots([["SELL", "MILK", 2]] + padded) == {"MILK": [0]}


def test_geometry_reads_the_row_whose_actions_drove_the_phase_not_the_row_before_it():
    """Pinned against the recording: label t is driven by replay row t.

    Measured on three episodes of this corpus (326+252+331 filled step-good labels): every one of
    them had its SELL order on row t, and none had it only on row t-1, so the one-row-early reading
    this instrument originally assumed would have looked one row late for 100% of the orders.
    """
    replay_dict = {"steps": [
        [{"action": {"market": [["SELL", "MILK", 5]]}},
         {"action": {"market": [["HIRE"], ["SELL", "MILK", 2]]}}],
        [{"action": {"market": []}},
         {"action": {"market": [["SELL", "WHEAT", 1]]}}],
        [{"action": {"market": []}}, {"action": {"market": []}}],
    ]}
    out = queue_geometry(replay_dict, 0)
    assert out[(0, "MILK")] == {"ours": [0], "theirs": [1]}
    assert out[(1, "WHEAT")] == {"ours": [], "theirs": [0]}


def test_a_filled_label_with_no_order_on_its_mapped_row_is_a_control_failure():
    """The mapping above is checked on every run instead of being trusted from a probe."""
    fills = {(3, "MILK"): make_row([90.0]), (4, "WOOL"): make_row([80.0, 80.0])}
    geometry = {(3, "MILK"): {"ours": [0], "theirs": [0]}}
    assert order_array_alignment(fills, geometry) == {"labels": 2, "labels_without_our_order": 1}


def test_a_gain_the_opponent_parked_at_slot_zero_is_not_reachable_by_our_queue_order():
    out = reachable_partition(paired_step(), {(5, "MILK"): {"ours": [0], "theirs": [0]}})
    assert out["blocked_no_earlier_slot_gain"] == pytest.approx(
        paired_step()["solo_walk_gain"], abs=0.001)
    assert out["reachable_gain"] == 0.0
    assert out["gain_without_opponent_order_rows"] == 0
    assert out["gain_without_a_shared_slot_rows"] == 0


def test_a_collision_at_slot_two_or_later_has_slots_in_front_of_it_that_we_can_take():
    out = reachable_partition(paired_step(), {(5, "MILK"): {"ours": [2], "theirs": [2]}})
    assert out["reachable_gain"] == pytest.approx(paired_step()["solo_walk_gain"], abs=0.001)
    assert out["blocked_no_earlier_slot_gain"] == 0.0


def test_a_gain_banked_where_the_two_orders_did_not_share_a_slot_is_counted_not_kept():
    """No shared slot means no collision, so those coins are not the reorder's to win."""
    out = reachable_partition(paired_step(), {(5, "MILK"): {"ours": [0], "theirs": [4]}})
    assert out["gain_without_a_shared_slot_rows"] == 1
    assert out["unshared_slot_gain"] == pytest.approx(paired_step()["solo_walk_gain"], abs=0.001)
    assert out["reachable_gain"] == 0.0
    assert out["blocked_no_earlier_slot_gain"] == 0.0


def test_a_gain_banked_with_no_opponent_order_for_that_good_is_counted_as_a_defect():
    out = reachable_partition(paired_step(), {(5, "MILK"): {"ours": 0, "theirs": None}})
    assert out["gain_without_opponent_order_rows"] == 1
    assert out["reachable_gain"] == 0.0
    assert out["blocked_no_earlier_slot_gain"] == 0.0



def test_season_summary_reports_the_shape_around_the_funding_line_not_just_a_mean():
    out = season_summary([0.0, 100.0, 250.0, 4_000.0], funding_line=700.0)
    assert out["episodes"] == 4
    assert out["median"] == pytest.approx(175.0, abs=0.001)
    assert out["mean"] == pytest.approx((0.0 + 100.0 + 250.0 + 4_000.0) / 4, abs=0.001)
    assert out["episodes_over_line"] == 1
    assert out["share_over_line"] == pytest.approx(0.25, abs=0.001)
    assert out["se"] == pytest.approx(out["sd"] / 2.0, abs=0.001)


def test_a_second_order_for_the_same_good_can_hold_the_collision_at_a_later_slot():
    """A seat may list one good twice, so the collision sits at whichever slot both stand in."""
    early = reachable_partition(paired_step(), {(5, "MILK"): {"ours": [0], "theirs": [0, 3]}})
    assert early["blocked_no_earlier_slot_gain"] > 0.0
    assert early["gain_without_a_shared_slot_rows"] == 0
    later = reachable_partition(paired_step(), {(5, "MILK"): {"ours": [3, 6], "theirs": [3]}})
    assert later["reachable_gain"] == pytest.approx(paired_step()["solo_walk_gain"], abs=0.001)
