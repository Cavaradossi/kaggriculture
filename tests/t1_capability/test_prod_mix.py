"""Pure tests for E9 production-mix param overrides."""
from tools.oracles.prod_mix_policy import (
    CHAMPION_STRAWBERRY_CAP, CHAMPION_YARN_BRANCH, STRAW_LESS, STRAW_MORE,
    WOOL_LESS, WOOL_MORE, strawberry_caps, yarn_branch,
)


def test_strawberry_overrides_are_modest_and_symmetric_around_champion():
    more = strawberry_caps(STRAW_MORE)
    less = strawberry_caps(STRAW_LESS)
    assert more["strawberry_full_cap"] == 40
    assert less["strawberry_full_cap"] == 26
    assert more["strawberry_pre_cap"] == more["strawberry_open_cap"] == 40
    assert CHAMPION_STRAWBERRY_CAP == 34
    assert STRAW_MORE - CHAMPION_STRAWBERRY_CAP == 6
    assert CHAMPION_STRAWBERRY_CAP - STRAW_LESS == 8


def test_wool_overrides_only_touch_yarn_branch_herd():
    more = yarn_branch(WOOL_MORE)
    less = yarn_branch(WOOL_LESS)
    assert set(more) == {"yarn_branch_animals"}
    assert more["yarn_branch_animals"] == 22
    assert less["yarn_branch_animals"] == 14
    assert CHAMPION_YARN_BRANCH == 18
    # Yarn branch keeps 6 cows; sheep = total - 6.
    assert WOOL_MORE - 6 == 16
    assert WOOL_LESS - 6 == 8
    assert CHAMPION_YARN_BRANCH - 6 == 12
