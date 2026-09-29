"""Tests for the filled (actually committed) sell-volume read.

Why this exists: `tools/holding_and_lot_size.py` counts *posted* order units, which counts the same batch
of goods again every time it is re-posted after failing to fill. A claim about what a season "liquidates"
has to be checked on units the engine actually committed, and it has to be checked in the right unit:
comparing total coins per game for one item confuses "sold more" with "sold dearer". These three numbers
(units per game, realized coins per unit, share of all units sold) are what decides such a claim, so the
instrument emits all three instead of one.
"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import filled_sell_volumes as filled


def test_per_item_divides_by_games_and_reports_the_realized_unit_price():
    units = Counter({"WHEAT": 200, "FERTILIZER": 40})
    coins = Counter({"WHEAT": 1000.0, "FERTILIZER": 200.0})
    rows = filled.per_item(units, coins, games=4)
    assert rows["WHEAT"]["units_per_game"] == 50.0
    assert rows["WHEAT"]["coins_per_game"] == 250.0
    # 1000 coins for 200 units is five coins a unit, whatever the per-game numbers look like.
    assert rows["WHEAT"]["unit_price"] == 5.0
    assert rows["FERTILIZER"]["unit_price"] == 5.0


def test_per_item_reports_each_items_share_of_all_units_sold():
    # A "we end the season dumping fertiliser" claim lives or dies on the SHARE, not the absolute count.
    units = Counter({"WHEAT": 300, "FERTILIZER": 100})
    coins = Counter({"WHEAT": 900.0, "FERTILIZER": 100.0})
    rows = filled.per_item(units, coins, games=1)
    assert rows["FERTILIZER"]["units_share"] == 0.25
    assert rows["WHEAT"]["units_share"] == 0.75


def test_an_item_one_side_never_sold_gets_no_unit_price_instead_of_a_crash():
    rows = filled.per_item(Counter({"WHEAT": 4}), Counter({"WHEAT": 20.0}), games=2,
                           other=Counter({"TOMATO": 3}))
    assert rows["TOMATO"]["units_per_game"] == 0.0
    assert rows["TOMATO"]["unit_price"] is None
    assert rows["WHEAT"]["units_per_game"] == 2.0


def test_total_row_sums_every_item_so_shares_can_be_checked_against_it():
    units = Counter({"WHEAT": 300, "FERTILIZER": 100})
    coins = Counter({"WHEAT": 900.0, "FERTILIZER": 100.0})
    row = filled.total(units, coins, games=2)
    assert row == {"units_per_game": 200.0, "coins_per_game": 500.0,
                   "unit_price": 2.5, "units_share": 1.0}


def test_document_separates_the_two_outcome_seats_and_keeps_the_refused_games():
    document = filled.document(pool="own", games=2,
                               winner_units=Counter({"WHEAT": 4}),
                               winner_coins=Counter({"WHEAT": 40.0}),
                               loser_units=Counter({"WHEAT": 2}),
                               loser_coins=Counter({"WHEAT": 24.0}),
                               refused=[{"file": "x", "error": "boom"}])
    assert document["pool"] == "own"
    assert document["games_used"] == 2
    assert document["games_refused"] == [{"file": "x", "error": "boom"}]
    # Winner sells more (2 units a game versus 1) but the loser sells DEARER (12 versus 10 a unit):
    # a coin-total alone cannot tell those two apart, which is the whole reason this instrument exists.
    assert document["winner"]["WHEAT"] == {"units_per_game": 2.0, "coins_per_game": 20.0,
                                           "unit_price": 10.0, "units_share": 1.0}
    assert document["loser"]["WHEAT"]["unit_price"] == 12.0
    assert document["winner_total"]["units_per_game"] == 2.0


def test_net_flow_closes_the_recorder_identity_on_the_per_game_means():
    # 3000 start + 40 sold - 10 bought = 3030 terminal. Reporting the implied start is what proves the
    # ledger and the recorded rewards are talking about the same money, so a reader can see it is 3000.
    flow = filled.net_flow(sold_coins=40.0, bought_coins=10.0, terminal_cash=3030.0, games=1)
    assert flow == {"sales_coins_per_game": 40.0, "buy_coins_per_game": 10.0,
                    "net_market_coins_per_game": 30.0, "terminal_cash_per_game": 3030.0,
                    "implied_start_cash_per_game": 3000.0}


def test_document_keeps_purchases_and_the_market_flow_for_both_seats():
    document = filled.document(pool="own", games=1,
                               winner_units=Counter({"WHEAT": 4}),
                               winner_coins=Counter({"WHEAT": 40.0}),
                               loser_units=Counter({"WHEAT": 2}),
                               loser_coins=Counter({"WHEAT": 24.0}),
                               refused=[],
                               winner_bought=Counter({"BUY_SEED:WHEAT": 3}),
                               winner_bought_coins=Counter({"BUY_SEED:WHEAT": 9.0}),
                               loser_bought=Counter({"BUY_SEED:WHEAT": 5}),
                               loser_bought_coins=Counter({"BUY_SEED:WHEAT": 15.0}),
                               winner_cash=3031.0, loser_cash=3009.0)
    assert document["winner_bought"]["BUY_SEED:WHEAT"]["units_per_game"] == 3.0
    assert document["winner_flow"] == filled.net_flow(40.0, 9.0, 3031.0, 1)
    assert document["loser_flow"]["buy_coins_per_game"] == 15.0
    # Buys are an optional input: a caller that did not measure them gets an empty row and a zero
    # buy_coins_per_game, never a missing key a reader has to guess the meaning of.
    plain = filled.document(pool="own", games=2, winner_units=Counter({"WHEAT": 4}),
                            winner_coins=Counter({"WHEAT": 40.0}), loser_units=Counter(),
                            loser_coins=Counter(), refused=[])
    assert plain["loser_bought"] == {}
    assert plain["winner_flow"]["buy_coins_per_game"] == 0.0
    assert plain["winner_flow"]["terminal_cash_per_game"] is None


def test_bucketize_counts_only_committed_rows_and_labels_by_the_recorded_season_day():
    # The window a purchase lands in is what decides whether "spend the cash early" is even a different
    # plan, so the day must come from the replay's own recorded day field, not from step arithmetic.
    rows = [(0, 0, "SELL", "WHEAT", 10.0, True),
            (0, 0, "SELL", "WHEAT", 10.0, False),
            (24, 0, "BUY_SEED", "WHEAT", -4.0, True),
            (24, 1, "BUY_SEED", "COW", -99.0, True)]
    buckets = filled.bucketize(rows, {0: 1, 24: 2}, seat=0, windows=[(1, 2), (2, 30)])
    assert buckets["day1->day2"]["sold_units"]["WHEAT"] == 1
    assert buckets["day1->day2"]["sold_coins"]["WHEAT"] == 10.0
    assert buckets["day2->day30"]["bought_units"]["BUY_SEED:WHEAT"] == 1
    # The recorder signs a purchase as money leaving the seat (-4.0); the census reports it as spend,
    # because that is the form a budget question needs. Without the flip the identity control in the smoke
    # run read -61,200 instead of the engine's 3,000 opening cash, which is how it was caught.
    assert buckets["day2->day30"]["bought_coins"]["BUY_SEED:WHEAT"] == 4.0
    # The other seat's order must not leak into this seat's census.
    assert "BUY_SEED:COW" not in buckets["day2->day30"]["bought_units"]


def test_windows_cover_the_last_day_so_no_commitment_lands_in_unassigned():
    # WINDOWS in the cash tool stops at the day-30 boundary, which leaves day 30's own orders unmatched.
    # The census appends a closing window; with it, a day-30 row is counted, not dropped.
    rows = [(700, 0, "SELL", "WHEAT", 5.0, True)]
    buckets = filled.bucketize(rows, {700: 30}, seat=0, windows=filled.CLOSING_WINDOWS)
    assert buckets["day30->day31"]["sold_units"]["WHEAT"] == 1
    assert not buckets["unassigned"]["sold_units"]
    # A day no window covers still has to stay visible rather than vanish from the season total.
    stray = filled.bucketize(rows, {700: 30}, seat=0, windows=[(1, 9)])
    assert stray["unassigned"]["sold_units"]["WHEAT"] == 1
    assert not stray["day1->day9"]["sold_units"]


def test_seat_choice_labels_by_outcome_unless_the_team_split_is_asked_for():
    episode = {"rewards": [900.0, 1000.0], "info": {"TeamNames": ["OnlyFarms", "Somebody"]}}
    outcome = filled.seat_choice(episode, by_team=False, is_ours=lambda name: name == "OnlyFarms")
    assert outcome == ("winner", "loser", 1, 0)
    teams = filled.seat_choice(episode, by_team=True, is_ours=lambda name: name == "OnlyFarms")
    assert teams == ("ours", "theirs", 0, 1)


def test_seat_choice_refuses_the_team_split_when_we_are_not_in_the_game():
    # A third-party game has no "ours". Returning None is what keeps a pool of top-team games from being
    # silently labelled as if one of the two seats were ours.
    episode = {"rewards": [1.0, 2.0], "info": {"TeamNames": ["Team A", "Team B"]}}
    assert filled.seat_choice(episode, by_team=True, is_ours=lambda name: name == "OnlyFarms") is None
