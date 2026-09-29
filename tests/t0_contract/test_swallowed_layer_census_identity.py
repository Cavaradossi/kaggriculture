"""Identity contract for the swallowed-layer census.

The recorded public replays in `replay/submissions/<id>/episodes/` store `step` only on seat 0's
observation, so feeding seat 1 through the shipped byte raises `KeyError: 'step'` on every turn and
the byte's own top-level shell lets it escape. The census must repair the row number, must pick our
seat from `info.TeamNames` rather than from whichever seat happens to agree, and must not silently
drop a season it could not reproduce.
"""
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools import swallowed_layer_census as census

# Reads observation['step'], so a missing step raises exactly like the shipping byte does.
SOURCE = "def fake_agent(observation, configuration=None):\n" \
         "    return ['WATER'] if observation['step'] % 2 else ['PASS']\n"
FOLLOWING = [['WATER'] if i % 2 else ['PASS'] for i in range(16)]
CROSSWISE = [['PASS'] if i % 2 else ['WATER'] for i in range(16)]
ROWS = 8


def _cell(index, seat, recorded):
    observation = {'day': 1, 'hour': 0, 'player': seat, 'farms': [], 'market': [], 'private': {}}
    if seat == 0:  # the recorder writes the row number only for the first seat
        observation['step'] = index
    return {'observation': observation, 'action': recorded, 'info': None, 'reward': 0,
            'status': 'ACTIVE'}


def _episode(seat_actions, team_names):
    steps = []
    for index in range(ROWS):
        steps.append([_cell(index, seat, None if index == 0 else
                             (seat_actions[seat][index - 1])) for seat in (0, 1)])
    return {'info': {'TeamNames': team_names}, 'statuses': ['DONE'] * 2, 'steps': steps}


def test_a_seat_without_a_recorded_step_is_replayed_at_its_row_number():
    episode = _episode({0: CROSSWISE, 1: FOLLOWING}, ['Opponent', 'OnlyFarms'])
    observations = census.season_observations(episode, 1)
    assert [o['step'] for o in observations] == list(range(ROWS))
    row = census.census_episode(SOURCE, episode, 'episode-second-seat.json')
    assert [r['seat'] for r in row['accepted']] == [1]
    assert row['accepted'][0]['seat_agreement'] == 1.0
    assert row['refused'] == []


def test_an_episode_whose_recorded_step_disagrees_with_its_row_is_refused():
    episode = _episode({0: FOLLOWING, 1: CROSSWISE}, ['OnlyFarms', 'Opponent'])
    episode['steps'][3][0]['observation']['step'] = 99
    with pytest.raises(SystemExit, match='not the row number'):
        census.season_observations(episode, 0)


def test_our_seat_comes_from_the_team_names_not_from_the_better_agreement():
    # Seat 0 would reproduce the byte; the team names say seat 0 is the opponent, so refuse.
    episode = _episode({0: FOLLOWING, 1: CROSSWISE}, ['Opponent', 'OnlyFarms'])
    row = census.census_episode(SOURCE, episode, 'episode-name-says-ours-is-crosswise.json')
    assert row['accepted'] == []
    assert len(row['refused']) == 1
    assert row['refused'][0]['seat'] == 1
    assert row['refused'][0]['seat_agreement'] < census.MIN_SEAT_AGREEMENT


def test_a_self_play_episode_censuses_both_of_our_seasons():
    episode = _episode({0: FOLLOWING, 1: FOLLOWING}, ['OnlyFarms', 'OnlyFarms'])
    row = census.census_episode(SOURCE, episode, 'episode-self-play.json')
    assert sorted(r['seat'] for r in row['accepted']) == [0, 1]


# A layer that fails only when the market block is absent, so a reader can be proved to see a fire.
CONTROL_SOURCE = (
    "_REPORT = {'errors': 0}\n"
    "def agent(observation, configuration=None):\n"
    "    try:\n"
    "        observation['market']\n"
    "    except Exception:\n"
    "        _REPORT['errors'] += 1\n"
    "        return {'farmer': ['PASS'], 'hands': [], 'market': []}\n"
    "    return {'farmer': ['WATER'], 'hands': [], 'market': []}\n")
INTACT = {'step': 5, 'player': 0, 'market': [], 'private': {}, 'farms': []}


def test_a_freshly_imported_module_reports_no_fire_before_any_turn_is_fed():
    assert census.pristine_counters(CONTROL_SOURCE) == {'_REPORT.errors': 0}


def test_the_reader_sees_a_fire_when_the_observation_is_broken_on_purpose():
    configuration = {'actTimeout': 1, 'agents': [2]}
    assert census.forced_fire_control(CONTROL_SOURCE, INTACT, configuration) == {'_REPORT.errors': 0}
    broken = {key: value for key, value in INTACT.items() if key != 'market'}
    assert census.forced_fire_control(CONTROL_SOURCE, broken, configuration) == {'_REPORT.errors': 1}


ZEROED = {'farmer': ['PASS'], 'hands': [], 'market': []}


def test_the_counted_zero_output_skips_the_init_row_where_the_recorder_stores_a_placeholder():
    # Row 0 of every recorded episode is the pre-first-turn placeholder, not a turn the byte played.
    assert census.count_zero_output([None, ['WATER'], ['WATER']]) == 0
    assert census.count_zero_output([ZEROED, ['WATER'], ['WATER']]) == 0
    assert census.count_zero_output([None, ZEROED, ['WATER']]) == 1
    # _episode shifts by one row (action i answers observation i-1), so stream[0] lands on row 1.
    episode = _episode({0: FOLLOWING, 1: [ZEROED] + FOLLOWING[1:]}, ['Opponent', 'OnlyFarms'])
    row = census.census_episode(SOURCE, episode, 'episode-one-zeroed-turn.json')
    assert row['refused'][0]['recorded_zero_output_turns'] == 1


# A guard that hands back a whole-turn PASS, bumping one module dict and one nested diagnostic.
GUARD_SOURCE = (
    "_REPORT = {'errors': 0}\n"
    "class _Chassis:\n"
    "    def __init__(self):\n"
    "        self.diagnostics = {'v28_entry_errors': 0}\n"
    "_CHASSIS = _Chassis()\n"
    "def agent(observation, configuration=None):\n"
    "    try:\n"
    "        raise ValueError('layer failed')\n"
    "    except Exception:\n"
    "        _REPORT['errors'] += 1\n"
    "        _CHASSIS.diagnostics['v28_entry_errors'] += 1\n"
    "        return {'farmer': ['PASS'], 'hands': [], 'market': []}\n")


def test_a_zeroing_guard_is_attributed_to_every_counter_it_bumps():
    rows = census.handler_layers(GUARD_SOURCE)
    zeroing = [row for row in rows if row['class'] == 'whole_turn_pass']
    assert len(zeroing) == 1
    assert sorted(zeroing[0]['counters']) == ['_CHASSIS.diagnostics.v28_entry_errors', '_REPORT.errors']
    assert census.counters_of_class(rows, 'whole_turn_pass') == set(zeroing[0]['counters'])


def test_a_counter_nested_inside_a_module_object_is_still_read():
    zeroed = {'farmer': ['PASS'], 'hands': [], 'market': []}
    episode = _episode({0: [zeroed] * ROWS, 1: [zeroed] * ROWS}, ['OnlyFarms', 'OnlyFarms'])
    row = census.census_episode(GUARD_SOURCE, episode, 'episode-guard.json')
    season = row['accepted'][0]
    assert season['counters']['_REPORT.errors'] == ROWS
    assert season['counters']['_CHASSIS.diagnostics.v28_entry_errors'] == ROWS
    names = census.counters_of_class(census.handler_layers(GUARD_SOURCE), 'whole_turn_pass')
    # One guard bumping two counters reads as two fires: a bound may overcount, never undercount.
    assert census.upper_bound_zeroed_turns_per_season([season], names) == 2 * ROWS
