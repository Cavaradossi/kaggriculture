"""The recorded-replay pairing convention is the whole correctness of seat identification.

`steps[i][seat].action` answers `steps[i-1][seat].observation`, not the observation stored beside
it. A tool that reads them as same-frame pairs reports every step as a disagreement, including the
steps where the candidate is the very code that produced the recording - which is what the first
version of this tool did, caught only because the known-answer control was pre-registered.
"""
from __future__ import annotations

import json
from pathlib import Path

from tools.replay_seat_identification import (action_verbs, compare, recorded_steps, run)

QUIET = {"farmer": "PASS", "hands": [], "market": []}
MOVING = {"farmer": "NORTH", "hands": [["PICKUP", "COW"]], "market": [["SELL", "MILK", 3]]}


def replay_with(actions):
    """A two-seat recording: frame i+1 carries the reply computed from frame i's observation."""
    frames = [{"observation": {"step": 0, "private": {}}, "action": None}]
    frames += [{"observation": {"step": index + 1, "private": {}}, "action": action}
               for index, action in enumerate(actions)]
    return {"steps": [[{"observation": frame["observation"], "action": frame["action"]},
                       {"observation": frame["observation"], "action": frame["action"]}]
                      for frame in frames],
            "configuration": {"seed": 1},
            "rewards": [1000, 1000],
            "info": {"TeamNames": ["a", "b"]}}


def writing_agent(path: Path, action) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    path.joinpath("main.py").write_text(
        "def agent(observation, configuration):\n    return %r\n" % (action,), encoding="utf-8")
    return path / "main.py"


def test_recorded_steps_pair_an_observation_with_the_next_frames_action(tmp_path):
    replay = replay_with([QUIET, MOVING])
    steps = recorded_steps(replay, seat=1)
    assert [step["step"] for step in steps] == [0, 1]
    assert [step["observation"]["step"] for step in steps] == [0, 1]
    assert steps[0]["action"] == QUIET and steps[1]["action"] == MOVING


def test_a_payload_that_matches_the_recording_reads_zero_mismatches(tmp_path):
    main = writing_agent(tmp_path / "same", MOVING)
    steps = recorded_steps(replay_with([MOVING, MOVING, MOVING]), seat=1)
    reading = compare(str(main), steps, {"seed": 1}, max_seconds=30.0)
    assert reading["error"] is None
    assert (reading["compared_steps"], reading["mismatch_count"]) == (3, 0)


def test_the_same_payload_reads_every_step_wrong_when_shifted_by_one(tmp_path):
    """The pre-fix bug, kept as a test so nobody reintroduces the other convention."""
    main = writing_agent(tmp_path / "shift", MOVING)
    steps = recorded_steps(replay_with([QUIET, MOVING, QUIET]), seat=1)
    reading = compare(str(main), steps, {"seed": 1}, max_seconds=30.0)
    assert reading["mismatch_count"] == 2
    assert reading["first_mismatch_step"] == 0


def test_verb_counts_name_the_lane_that_disagrees():
    verbs = action_verbs({"farmer": "NORTH", "hands": [["PICKUP", "COW"], ["PASS"]],
                          "market": [["SELL", "MILK", 3]]})
    assert verbs == {"farmer:NORTH": 1, "hands:PICKUP": 1, "hands:PASS": 1, "market:SELL": 1}


def test_a_payload_that_cannot_load_never_leads_the_ranking(tmp_path):
    """A load failure mismatches nothing over zero steps; sorting by count alone ranked it first.

    That ordering once printed a broken file as if it were the identity, so the summary order and
    the verdict both have to ignore it.
    """
    writing_agent(tmp_path / "library" / "alpha", MOVING)
    broken = tmp_path / "library" / "broken"
    broken.mkdir(parents=True)
    broken.joinpath("main.py").write_text("def agent(observation configuration)\n", encoding="utf-8")
    replay_path = tmp_path / "episode.json"
    replay_path.write_text(json.dumps(replay_with([MOVING, MOVING, MOVING])), encoding="utf-8")

    document = run(replay_path, 1, tmp_path / "library", tmp_path / "out.json", None, None, 30.0)
    assert [c["label"] for c in document["candidates"]][0] == "alpha"
    assert document["candidates"][0]["mismatch_count"] == 0
    assert any(c["error"] for c in document["candidates"])
    assert document["verdict"] == "COPY_OF:['alpha']"
