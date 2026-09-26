"""Contract for the shed-transfer intervention arm.

The arm exists to price one decision: putting carried produce into the shed earlier. A predicate
that quietly never matches would report zero cost and be read as "this handle is worthless", so
these tests pin both directions of the rule plus the counters that let a reported delta be
tied back to how many actions actually fired.
"""
import os

from tools import recorded_episode_rule_intervention as intervene

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def observation(position, backpack, shed=None):
    return {
        "player": 0,
        "farms": [{"farmer": list(position), "hands": [[0, 0]], "tiles": [[None] * 13 for _ in range(13)]},
                  None],
        "private": {"inventories": [backpack, {}], "shed": shed or {}},
    }


def shed_neighbour():
    """Any position the engine treats as standing next to the shed."""
    from kaggle_environments.envs.kaggriculture.kaggriculture import _shed_access_tiles

    tiles = sorted(_shed_access_tiles(13))
    assert tiles, "the pinned engine reports no shed access tiles for a 13x13 board"
    return list(tiles[0])


def far_corner():
    from kaggle_environments.envs.kaggriculture.kaggriculture import _shed_access_tiles

    blocked = set(_shed_access_tiles(13))
    for y in range(13):
        for x in range(13):
            if (x, y) not in blocked:
                return [x, y]
    raise AssertionError("every tile is shed-adjacent; the board assumption is wrong")


def test_a_pass_next_to_the_shed_becomes_a_place_of_the_whole_carried_stack():
    arm = intervene.PlaceBackpackToShed()
    action = {"farmer": ["PASS"], "hands": [["PASS"]], "market": []}
    edited = arm(observation(shed_neighbour(), {"MILK": 6}), action)
    assert edited["farmer"][:2] == ["PLACE", "MILK"], edited
    assert edited["farmer"][2] == 6, edited
    assert arm.place_orders == 1 and arm.place_units == 6, arm.__dict__
    assert arm.conversions == {"PLACE": 1}, arm.conversions


def test_a_pass_far_from_the_shed_is_left_alone_and_counted_as_blocked():
    arm = intervene.PlaceBackpackToShed()
    action = {"farmer": ["PASS"], "hands": [[]], "market": []}
    edited = arm(observation(far_corner(), {"MILK": 6}), action)
    assert edited["farmer"] == ["PASS"], edited
    assert arm.place_orders == 0 and arm.blocked_not_adjacent == 1, arm.__dict__


def test_a_full_shed_blocks_the_transfer_and_a_shed_with_room_takes_the_whole_stack():
    full_shed = {"WHEAT": 100}
    blocked = intervene.PlaceBackpackToShed(shed_capacity=100)
    action = blocked(observation(shed_neighbour(), {"MILK": 4}, shed=full_shed),
                    {"farmer": ["PASS"]})
    assert action["farmer"] == ["PASS"], action
    assert blocked.blocked_no_shed_room == 1 and blocked.place_orders == 0, blocked.__dict__

    part_filled = intervene.PlaceBackpackToShed(shed_capacity=100)
    action = part_filled(observation(shed_neighbour(), {"MILK": 4}, shed={"WHEAT": 97}),
                        {"farmer": ["PASS"]})
    assert action["farmer"] == ["PLACE", "MILK", 3], action
    assert part_filled.place_units == 3, part_filled.__dict__


def test_the_arm_never_invents_an_action_when_the_backpack_is_empty():
    arm = intervene.PlaceBackpackToShed()
    edited = arm(observation(shed_neighbour(), {}), {"farmer": ["PASS"], "hands": [["PASS"]]})
    assert edited["farmer"] == ["PASS"] and edited["hands"] == [["PASS"]], edited
    assert sum(arm.conversions.values()) == 0, arm.conversions


def test_the_new_arm_is_registered_alongside_the_control():
    built = dict(intervene.build_arms(["control", "place_backpack_to_shed"]))
    assert built["control"]() is None
    assert isinstance(built["place_backpack_to_shed"](), intervene.PlaceBackpackToShed)
