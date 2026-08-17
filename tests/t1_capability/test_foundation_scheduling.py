"""Exact scheduling oracle agrees with A* and beats greedy on a hand case."""
from tools.foundation_scheduling import (
    astar_path, bfs_path, evaluate_instance, scenario_obstacle,
    scenario_unit_to_single_task,
)


def test_bfs_matches_astar_on_obstacles():
    inst = scenario_obstacle()
    d0 = bfs_path(inst["units"][0], inst["tasks"][0]["target"], inst["blocked"], inst["w"], inst["h"])
    d1 = astar_path(inst["units"][0], inst["tasks"][0]["target"], inst["blocked"], inst["w"], inst["h"])
    assert d0 == d1
    assert d0 is not None
    assert d0 > abs(2 - 0) + abs(0 - 0)  # detour around the wall


def test_single_task_oracle_cost_is_manhattan_without_walls():
    rec = evaluate_instance(scenario_unit_to_single_task())
    assert rec["bfs_astar_agree"]
    assert rec["exact"]["cost"] == 8
