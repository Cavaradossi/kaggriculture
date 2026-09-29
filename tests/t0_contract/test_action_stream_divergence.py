"""Tests for the action-stream divergence ruler (CARD-ACTION-DIVERGENCE-IN-THIN-LOSSES-20260929).

Stop condition 1 of the brief says the ruler must prove itself before any divergence claim is allowed
out of this repository, so these are the two controls it has to pass: identical streams score a perfect
agreement with no divergence point, and a single changed verb at a known step makes the first
divergence land exactly on that step.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import action_stream_divergence as div


def _seat(farmer, market, hands=(), day=0, hour=0):
    """Recorded shape, read off the replay files, not guessed:

    `farmer` is ONE action as a token list (`["PICKUP", "COW", 1]`), `hands` is one action per worker
    unit, `market` is one order per slot. A verb with no argument is just `["PASS"]`.
    """
    return {"action": {"farmer": list(farmer), "market": [list(order) for order in market],
                       "hands": [list(hand) for hand in hands]},
            "observation": {"day": day, "hour": hour}}


def _episode(seat_streams):
    """seat_streams: two lists of per-step seat records of equal length."""
    left, right = seat_streams
    return {"steps": [[left[index], right[index]] for index in range(len(left))],
            "rewards": [0.0, 0.0], "info": {"TeamNames": ["A", "B"]}}


def test_identical_streams_agree_everywhere_and_report_no_divergence():
    stream = [_seat(["PLANT", "WATER"], [("SELL", "WHEAT", 5)], day=index // 24, hour=index % 24)
              for index in range(48)]
    result = div.measure(_episode([stream, [dict(row) for row in stream]]))
    assert result["agreement_overall"] == 1.0
    assert result["first_divergence_step"] is None
    assert result["steps_compared"] == 48


def test_one_changed_verb_makes_the_first_divergence_land_on_that_step():
    left = [_seat(["PLANT"], [], day=index // 24, hour=index % 24) for index in range(48)]
    right = [row.copy() for row in left]
    right[11] = _seat(["HIRE"], [], day=0, hour=11)
    result = div.measure(_episode([left, right]))
    assert result["first_divergence_step"] == 11
    assert result["agreement_overall"] == round(47 / 48.0, 6)
    assert result["days"] == [{"day": 0, "steps": 24, "agreeing": 23}, {"day": 1, "steps": 24, "agreeing": 24}]


def test_a_different_market_quantity_counts_as_divergence_even_when_the_verbs_match():
    left = [_seat(["PASS"], [("SELL", "MILK", 4)])]
    right = [_seat(["PASS"], [("SELL", "MILK", 5)])]
    result = div.measure(_episode([left, right]))
    assert result["first_divergence_step"] == 0
    assert result["agreement_overall"] == 0.0


def test_the_reported_label_is_the_episode_number_not_the_filename_suffix():
    """The observer writes `episode-<id>-replay.json`; taking the last dash segment printed "replay"."""
    assert div.episode_label("/tmp/episode-115082275-replay.json", {}) == "115082275"
    assert div.episode_label("/tmp/episode-115082275-replay.json", {"id": "8d239d5a-bbc1-11f1"}) == "115082275"
    assert div.episode_label("/tmp/watched-by-hand.json", {"id": 99}) == "99"
    assert div.episode_label("/tmp/no-number-here.json", {}) == "no-number-here.json"


def test_differing_steps_are_attributed_to_the_verb_that_changed():
    """0.7 agreement over 720 steps is ~200 differing steps; which verbs they are is the actionable part."""
    left = [_seat(["PASS"], [("SELL", "WHEAT", 5)])]
    right = [_seat(["PASS"], [("SELL", "WHEAT", 9)])]
    assert div.divergence_classes(_episode([left, right])) == {"same_verb_different_arguments": 1}

    left2 = [_seat(["WATER"], [])]
    right2 = [_seat(["HARVEST"], [])]
    assert div.divergence_classes(_episode([left2, right2])) == {"farm_work": 1}

    left3 = [_seat(["NORTH"], []), _seat(["NORTH"], [])]
    right3 = [_seat(["EAST"], []), _seat(["PASS"], [])]
    classes3 = div.divergence_classes(_episode([left3, right3]))
    # Counting is "differing steps touched by this class", and one step can touch two: NORTH-vs-PASS
    # is simultaneously a step where we moved and a step where they idled.
    assert classes3 == {"movement": 2, "idle_or_pass": 1}


def test_a_worker_unit_acting_differently_is_classified_by_that_units_verb_not_by_the_channel():
    """`hands` is one action per worker unit, so a `hand_play` class would have been a false name.

    One unit WATERed where the other PASSED, so the surplus on each side touches both classes.
    """
    left = [_seat(["PASS"], [], [["WATER"], ["PASS"]])]
    right = [_seat(["PASS"], [], [["PASS"], ["PASS"]])]
    assert div.divergence_classes(_episode([left, right])) == {"farm_work": 1, "idle_or_pass": 1}


def test_a_different_number_of_worker_units_is_itself_a_divergence():
    left = [_seat(["PASS"], [], [["WATER"], ["WATER"]])]
    right = [_seat(["PASS"], [], [["WATER"]])]
    assert div.divergence_classes(_episode([left, right])) == {"farm_work": 1}


def test_a_seat_that_never_chooses_cannot_produce_a_perfect_agreement_claim():
    """Two empty action records agree trivially; the validity column must expose that."""
    empty = [{"action": {}, "observation": {}} for _ in range(24)]
    result = div.measure(_episode([empty, [dict(row) for row in empty]]))
    assert result["agreement_overall"] == 1.0
    assert result["choosing_steps_ours"] == 0 and result["choosing_steps_theirs"] == 0


def test_the_classified_vocabulary_covers_every_verb_seen_in_the_recorded_games():
    """24 distinct verbs across the 22 episodes; `other` must stay empty or the classes are a guess.

    DIG and BUILD_COOP are the two that the first pass of the classifier missed (1,515 and 137 actions).
    """
    assert div.verb_class("DIG") == "farm_work"
    assert div.verb_class("BUILD_COOP") == "farm_work"
    assert div.verb_class("BUILD_PASTURE") == "farm_work"
    assert div.verb_class("BUY_LAND") == "market_purchase"
    assert div.verb_class("ZZZ_UNKNOWN") == "other"


def test_bucket_summary_reports_the_agreement_curve_by_day():
    """The onset claim is about *when* the two streams part, so the curve is the decisive column."""
    def row_with_days(gap, per_day):
        return {"gap_ours_minus_theirs": gap, "agreement_overall": sum(a for _, a in per_day) / len(per_day),
                "divergence_classes": {},
                "days": [{"day": day, "steps": 24, "agreeing": int(24 * agreeing)} for day, agreeing in per_day],
                "classes_by_day": [{"day": day, "steps": 24, "classes": {}} for day, _ in per_day]}

    rows = [row_with_days(+100, [(0, 1.0), (1, 0.5)]), row_with_days(+200, [(0, 0.5), (1, 0.5)])]
    out = div.bucket_summary(rows)
    assert out["win"]["mean_agreement_by_day"] == [0.75, 0.5]
    assert out["win"]["divergent_steps_per_game_days_22_28"] == {}


def test_class_counts_are_also_kept_per_season_day():
    """The thin-loss collapse sits in one window, so pooling the whole season would hide it.

    We WATERed and they NORTHed on one step, and that single step touches both classes: each side's
    surplus verb counts. This is "touched", not "assigned".
    """
    left = [_seat(["WATER"], [], day=index // 24, hour=index % 24) for index in range(48)]
    right = [_seat(["WATER"], [], day=index // 24, hour=index % 24) for index in range(48)]
    right[25] = _seat(["NORTH"], [], day=1, hour=1)
    result = div.measure(_episode([left, right]))
    assert result["classes_by_day"] == [{"day": 0, "steps": 24, "classes": {}},
                                        {"day": 1, "steps": 24,
                                         "classes": {"farm_work": 1, "movement": 1}}]
    assert result["divergence_classes"] == {"farm_work": 1, "movement": 1}


def test_bucket_summary_pools_class_composition_over_a_day_window():
    def row(per_day_classes):
        return {"gap_ours_minus_theirs": -100, "agreement_overall": 0.5, "divergence_classes": {},
                "days": [{"day": day, "steps": 24, "agreeing": 12} for day in range(len(per_day_classes))],
                "classes_by_day": [{"day": day, "classes": classes}
                                   for day, classes in enumerate(per_day_classes)]}

    rows = [row([{}, {"market_sale": 3}]), row([{}, {"market_sale": 5, "movement": 2}])]
    late = div.class_composition(rows, first_season_day=2, last_season_day=3)
    assert late == {"market_sale": 4.0, "movement": 1.0}
    assert div.class_composition(rows, 1, 1) == {}


def test_our_own_action_census_is_kept_separate_from_the_difference():
    """Agreement is symmetric, so it cannot say whether we or they moved. Our own mix can.

    Here we PASS all day while the opponent works, so the divergence classes are two-sided but the
    own-side census sees only idle steps.
    """
    left = [_seat(["PASS"], [], day=index // 24, hour=index % 24) for index in range(48)]
    right = [_seat(["WATER"], [], day=index // 24, hour=index % 24) for index in range(48)]
    result = div.measure(_episode([left, right]))
    assert result["our_actions_per_day_by_class"][0] == {"idle_or_pass": 24}
    assert result["our_actions_per_day_by_class"][1] == {"idle_or_pass": 24}
    assert result["their_actions_per_day_by_class"][0] == {"farm_work": 24}


def test_own_results_join_maps_episode_id_to_the_package_that_played_it():
    """The replay itself carries no submission id, so grouping by package comes from the observer."""
    state = {"own_results": {"56662072": {"115095223": "W", "115106761": "L"},
                             "56646184": {"114000001": "D"}}}
    joined = div.own_results(state)
    assert joined[115095223] == ("56662072", "W")
    assert joined[115106761] == ("56662072", "L")
    assert joined[114000001] == ("56646184", "D")


def test_package_summary_reports_each_package_separately():
    rows = [{"episode_id": 1, "submission_id": "A", "agreement_overall": 0.4, "gap_ours_minus_theirs": 100,
             "divergence_classes": {}, "classes_by_day": [],
             "days": [{"day": 0, "steps": 24, "agreeing": 12}]},
            {"episode_id": 2, "submission_id": "A", "agreement_overall": 0.6, "gap_ours_minus_theirs": -50,
             "divergence_classes": {}, "classes_by_day": [],
             "days": [{"day": 0, "steps": 24, "agreeing": 18}]},
            {"episode_id": 3, "submission_id": "B", "agreement_overall": 1.0, "gap_ours_minus_theirs": 0,
             "divergence_classes": {}, "classes_by_day": [],
             "days": [{"day": 0, "steps": 24, "agreeing": 24}]}]
    out = div.package_summary(rows)
    assert out["A"]["n"] == 2 and out["A"]["mean_agreement"] == 0.5
    assert out["A"]["mean_agreement_by_day"] == [0.625]
    assert out["B"]["n"] == 1 and out["B"]["clone_games_agreement_1"] == 1


def _row(gap, agreement, classes):
    return {"gap_ours_minus_theirs": gap, "agreement_overall": agreement, "divergence_classes": classes}


def test_bucket_summary_groups_by_the_sign_and_size_of_the_coin_gap():
    rows = [_row(+5000, 0.20, {"movement": 300}),
            _row(-300, 0.80, {"market_quantity": 4}),
            _row(-1500, 0.60, {"market_quantity": 8}),
            _row(-9000, 0.10, {"movement": 700}),
            _row(0, 1.00, {})]
    out = div.bucket_summary(rows)
    assert out["win"]["n"] == 1 and out["tie"]["n"] == 1
    assert out["loss_thin_le_2000"]["n"] == 2 and out["loss_wide_gt_2000"]["n"] == 1
    assert out["loss_thin_le_2000"]["mean_agreement"] == 0.7
    assert out["loss_thin_le_2000"]["divergent_steps_touched_per_game_by_class"] == {"market_quantity": 6.0}
    assert out["tie"]["clone_games_agreement_1"] == 1
    assert out["win"]["divergent_steps_touched_per_game_by_class"] == {"movement": 300.0}


def test_bucket_summary_reports_an_empty_group_as_zero_instead_of_crashing():
    assert div.bucket_summary([_row(+10, 0.5, {})])["loss_thin_le_2000"] == {"n": 0}


def _market_only(market):
    return {"action": {"farmer": ["PASS"], "hands": [], "market": [list(o) for o in market]}}


def test_the_same_market_orders_in_a_different_sequence_are_a_real_difference():
    # The engine fills a turn's market block in order and refreshes the price after every fill, so
    # [SELL FERTILIZER 9, SELL WOOL 11] and [SELL WOOL 11, SELL FERTILIZER 9] are different decisions.
    # This instrument compared multisets, which is how a 100-coin loss got reported as "identical play":
    # five of that game's rows differ in exactly this way.
    left = _market_only([["SELL", "FERTILIZER", 9], ["SELL", "WOOL", 11]])
    right = _market_only([["SELL", "WOOL", 11], ["SELL", "FERTILIZER", 9]])
    assert div.choice_signature(left) == div.choice_signature(right)
    assert div.sequence(left) != div.sequence(right)
    assert not div.same_choice(left, right)


def test_measure_reports_a_sequence_only_difference_as_its_own_class():
    left = _market_only([["SELL", "WHEAT", 5], ["HIRE"]])
    right = _market_only([["HIRE"], ["SELL", "WHEAT", 5]])
    same = _market_only([["SELL", "MILK", 2]])
    episode = {"steps": [[same, same], [left, right]], "info": {"TeamNames": ["OnlyFarms", "Other"]},
               "rewards": [10.0, 9.0], "configuration": {"maxMarketOrdersPerTurn": 10}}
    out = div.measure(episode, our_seat=0)
    assert out["order_only_steps"] == 1
    assert out["first_divergence_step"] == 1
    assert out["agreement_overall"] < 1.0
