"""Contract tests for the replay action-fixedness instrument.

The question it must answer, from the operator on 2026-09-29: across a player's own games, which
steps carry the same action every single time, and which *runs* of consecutive steps never change.
That separates a scripted opening from adaptive play, which is the difference between copying a
sequence and understanding a mechanism.

Fixtures are real replay shapes, not invented ones: `steps[t]` is a list of two seat records and a
seat record carries `farmer` / `hands` / `market`, exactly like the files under `.research/`.
"""
from tools.replay_action_fixedness import (
    action_cache_row,
    fixed_steps,
    fixedness_by_day,
    invariant_runs,
    opening_invariant_steps,
    player_step_streams,
)


def seat(farmer=(), hands=(), market=()):
    """A seat record as the replay files really write it: the choices live under `action`."""
    return {"action": {"farmer": list(farmer),
                       "hands": [list(h) for h in hands],
                       "market": [list(m) for m in market]}}


def replay(episode_id, names, stream_a, stream_b=None):
    """One replay: two seats, one action channel per step, `steps[t] = [seat0, seat1]`."""
    length = len(stream_a)
    stream_b = stream_b or [seat() for _ in range(length)]
    return {"id": episode_id, "info": {"TeamNames": list(names)},
            "steps": [[stream_a[index], stream_b[index]] for index in range(length)]}


def test_player_step_streams_tallies_every_seat_labelled_by_the_replay_identity():
    episodes = [replay(1, ["Ada", "Bob"], [seat(["CULTIVATE", "WHEAT"]), seat(["WATER"])]),
                replay(2, ["Ada", "Cy"], [seat(["CULTIVATE", "WHEAT"]), seat(["PASS"])])]
    tallies = player_step_streams(episodes)
    assert sorted(tallies) == ["Ada", "Bob", "Cy"]
    assert tallies["Ada"]["episodes"] == 2 and tallies["Bob"]["episodes"] == 1
    assert tallies["Ada"]["width"] == 2, "the compared width is the shortest game"
    assert dict(tallies["Ada"]["counts"][0]) == {"farmer:CULTIVATE|WHEAT": 2},         "canonical rendering comes from the divergence tool, counted per step"


def test_a_single_game_is_not_evidence_of_fixedness_and_says_so():
    tallies = player_step_streams([replay(1, ["Ada", "Bob"], [seat(["WATER"]), seat(["WATER"])])])
    assert fixed_steps(tallies["Ada"]) is None, "one episode cannot show anything never changes"


def test_fixed_steps_mark_only_the_steps_every_game_agrees_on():
    episodes = [replay(i, ["Ada", "Opp%d" % i],
                       [seat(["WATER"]), seat(["WATER"]),
                        seat(["SOUTH" if i == 2 else "NORTH"]), seat(["WATER"])])
                for i in (1, 2)]
    episodes[1]["steps"][2][0] = seat(["SOUTH"])
    assert fixed_steps(player_step_streams(episodes)["Ada"]) == [True, True, False, True]


def test_invariant_runs_are_reported_as_consecutive_blocks_with_their_actions():
    def stream(step3):
        return [seat(["WATER"]), seat(["WATER"]), seat([step3]), seat(["WATER"]), seat(["WATER"])]
    episodes = [replay(1, ["Ada", "Opp1"], stream("NORTH")),
                replay(2, ["Ada", "Opp2"], stream("NORTH")),
                replay(3, ["Ada", "Opp3"], stream("SOUTH"))]
    tallies = player_step_streams(episodes)
    runs = invariant_runs(tallies["Ada"], min_length=2)
    assert [(run["start_step"], run["length"]) for run in runs] == [(1, 2), (4, 2)]
    assert runs[0]["actions"] == ["farmer:WATER", "farmer:WATER"],         "a fixed step has exactly one token, so no game text has to be kept"
    assert runs[0]["day_start"] == 1
def test_opening_invariant_length_stops_at_the_first_step_that_changes():
    def base():
        return [seat(["WATER"]), seat(["WATER"]), seat(["WATER"]), seat(["NORTH"])]
    episodes = [replay(i, ["Ada", "Opp%d" % i], base()) for i in (1, 2)]
    episodes[1]["steps"][3][0] = seat(["SOUTH"])
    assert opening_invariant_steps(player_step_streams(episodes)["Ada"]) == 3


def test_fixedness_by_day_reports_each_day_over_its_own_steps():
    def stream(day_two_differs):
        rows = [seat(["WATER"]) for _ in range(30)]
        if day_two_differs:
            rows[25] = seat(["NORTH"])  # step 26, the second step of day 2
        return rows
    episodes = [replay(1, ["Ada", "Opp1"], stream(False)), replay(2, ["Ada", "Opp2"], stream(True))]
    curve = fixedness_by_day(player_step_streams(episodes)["Ada"], days=2)
    assert curve[0] == {"day": 1, "steps": 24, "fixed_fraction": 1.0}
    assert curve[1] == {"day": 2, "steps": 6, "fixed_fraction": round(5 / 6, 4)}


def test_an_action_cache_row_records_identity_outcome_and_the_full_action_stream():
    episode = replay(7, ["Ada", "Bob"], [seat(["WATER"]), seat(), seat(["HIRE"])])
    episode["rewards"] = [120, 100]
    row = action_cache_row(episode, seat=0)
    assert row["episode"] == 7 and row["player"] == "Ada" and row["opponent"] == "Bob"
    assert row["margin_coins"] == 20 and row["won"] is True
    assert row["actions"] == ["farmer:WATER", "idle", "farmer:HIRE"]


def test_a_reward_tie_is_recorded_as_a_tie_not_as_a_win():
    episode = replay(8, ["Ada", "Bob"], [seat(["WATER"]), seat(["PASS"])])
    episode["rewards"] = [99, 99]
    row = action_cache_row(episode, seat=0)
    assert row["margin_coins"] == 0 and row["won"] is None
