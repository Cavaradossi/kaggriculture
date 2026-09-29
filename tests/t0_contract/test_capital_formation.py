"""Tests for the capital-formation read (CARD-ACTION-DIVERGENCE-IN-THIN-LOSSES-20260929).

The operator's hypothesis is that our opening play is behind the top teams. The cash windows cannot answer
that: in both pools the eventual winner has not separated from the loser by day 9 (|net| is 0-84 coins,
inside the 0-100 identical-play floor), and the top pool's cash gain by day 9 (+170 winner, +222 loser) is
FIVE times smaller than ours (+1,538 / +1,443) - they are putting money into something. So the opening
question has to be asked of capital, not of cash: what is standing on their tiles and in their payroll at
the same boundary.

Shape read off the files: `observation.farms[seat]` has `tiles` (10x10 grid of cell dicts with `kind`,
`crop`, `fertilized_until_day`, `planted_day`), `unlocked_quadrants` (a list), and `hands` (one entry per
worker unit).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import capital_formation as cap


def _cell(**kwargs):
    base = {"kind": "EMPTY", "crop": None, "fertilized_until_day": -1, "planted_day": -1}
    base.update(kwargs)
    return base


def _farm_record(day=9, money=1000, tiles=None, quadrants=("NW", "NE"), hands=3):
    """Tiles are a 10x10 grid whose cells are either dicts or the string "LOCKED" - read off the files."""
    flat = ([_cell()] * 6) + (list(tiles) if tiles else [])
    flat = flat + [_cell()] * (10 - len(flat))
    grid = [flat[:5], flat[5:]] + [["LOCKED"] * 5, ["LOCKED"] * 5]
    return {"observation": {"day": day, "hour": 0,
                            "farms": [{"tiles": grid, "unlocked_quadrants": list(quadrants),
                                       "hands": [[] for _ in range(hands)], "money": money},
                                      {"tiles": [["LOCKED"] * 5] * 4, "unlocked_quadrants": ["NW"],
                                       "hands": [[]], "money": 1000}]}}


def test_crops_in_the_ground_are_counted_by_commodity():
    record = _farm_record(tiles=[_cell(kind="PLANT", crop="WHEAT"), _cell(kind="PLANT", crop="WHEAT"),
                                 _cell(kind="PLANT", crop="STRAWBERRY")])
    census = cap.capital(record, seat=0)
    assert census["crops"] == {"WHEAT": 2, "STRAWBERRY": 1}
    assert census["planted_tiles"] == 3


def test_fertilised_means_fertilised_still_covers_this_day():
    record = _farm_record(day=9, tiles=[_cell(kind="PLANT", crop="WHEAT", fertilized_until_day=11),
                                        _cell(kind="PLANT", crop="WHEAT", fertilized_until_day=9),
                                        _cell(kind="PLANT", crop="WHEAT", fertilized_until_day=8)])
    assert cap.capital(record, seat=0)["fertilised_tiles"] == 2


def test_land_and_payroll_are_part_of_capital_too():
    record = _farm_record(quadrants=("NW", "NE", "SW"), hands=6)
    census = cap.capital(record, seat=0)
    assert census["quadrants"] == 3 and census["workers"] == 6
    # 10 of the 20 cells in the fixture are the string "LOCKED", so workable land is the other half.
    assert census["open_tiles"] == 10


def test_pasture_is_counted_separately_because_that_is_what_the_board_holds_for_animals():
    """Animals themselves ride in a worker's inventory, not on a tile - the board only carries pasture."""
    record = _farm_record(tiles=[_cell(kind="PASTURE"), _cell(kind="PASTURE"), _cell(kind="PLANT", crop="WHEAT")])
    census = cap.capital(record, seat=0)
    assert census["pasture_tiles"] == 2 and census["crops"] == {"WHEAT": 1}


def test_seat_of_finds_the_seat_whose_team_name_is_ours():
    # The winner/loser columns cannot answer "is OUR opening behind", because in our own games the winner
    # is often the opponent's seat. Splitting by identity is what makes a cross-pool contrast legitimate.
    episode = {"info": {"TeamNames": ["Somebody Else", "OnlyFarms"]}}
    assert cap.seat_of(episode, lambda name: name == "OnlyFarms") == 1


def test_seat_of_returns_none_when_neither_seat_is_ours():
    episode = {"info": {"TeamNames": ["Team A", "Team B"]}}
    assert cap.seat_of(episode, lambda name: name == "OnlyFarms") is None


def test_a_bare_none_tile_is_workable_land_and_counts_as_open():
    # Discovered while reading the season's last boundary: a harvested tile comes back as `None`, not as
    # a `{"kind": "EMPTY"}` dict, while a locked one is the string "LOCKED". Counting only dicts read the
    # day-30 board as 20 open tiles against 76 on day 21, which was an artifact of the reader, not a
    # collapse of the board. `None` is land you can stand on, so it counts.
    record = _farm_record(tiles=[None, None, _cell(kind="PLANT", crop="WHEAT"), "LOCKED"])
    census = cap.capital(record, seat=0)
    # The fixture pads the row with six EMPTY cells, so the four given tiles plus those six make nine
    # workable cells: the string "LOCKED" is the only one excluded.
    assert census["open_tiles"] == 9
    assert census["planted_tiles"] == 1
