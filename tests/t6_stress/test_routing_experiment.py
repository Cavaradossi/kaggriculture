from tools.evaluate_routing import greedy_assignment, hungarian_assignment, _metrics


def test_matching_dominates_greedy_on_crossed_assignment():
    units = [(0, 0), (0, 2)]
    tasks = [((0, 1), 0, "urgent"), ((10, 0), 0, "urgent")]
    greedy = _metrics(units, tasks, greedy_assignment(units, tasks))
    optimal = _metrics(units, tasks, hungarian_assignment(units, tasks))
    assert optimal["cost"] <= greedy["cost"]
    assert optimal["distance"] < greedy["distance"]


def test_matching_preserves_priority_before_distance():
    units = [(0, 0)]
    tasks = [((9, 9), 0, "dying"), ((0, 1), 3, "free")]
    assignment = hungarian_assignment(units, tasks)
    assert assignment == [0]
