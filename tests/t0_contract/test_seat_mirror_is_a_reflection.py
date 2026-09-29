"""Swapping the two seats has to reproduce the episode transposed, not a second independent draw.

Several instruments in this repository "mirror the seats" and then treat the two halves as evidence
about the same comparison: the paired gate, the ladder's per-seed cluster, and the cash recorder probe.
If seat assignment carried any advantage of its own - seat 0 acting first, a shop offering that depends
on the seat index - those two halves would be two different experiments and a cluster would be worth
more than one observation.

Measured 2026-09-29 on two deliberately different policies over two seeds: the raw action streams
differ, and one equals the other with its seats transposed. That is the shape this test pins, because a
future engine or pin change that breaks it silently changes the meaning of every cluster count in
`docs/MODELING.md`.
"""
import json

from kaggle_environments import make

SEEDS = (424242, 777001)


def pass_agent(observation, configuration=None):
    return {"farmer": ["PASS"], "hands": [], "market": []}


def buying_agent(observation, configuration=None):
    step = observation["step"] if isinstance(observation, dict) else 0
    verb = "BUY_SEED" if step % 4 == 1 else "BUY_ANIMAL" if step % 2 == 0 else "PASS"
    return {"farmer": [verb], "hands": [], "market": []}


def play(left, right, seed):
    environment = make("kaggriculture",
                       configuration={"seed": int(seed), "episodeSteps": 720, "actTimeout": 60})
    environment.run([left, right])
    return [[environment.steps[index][seat].get("action") for seat in (0, 1)]
            for index in range(1, len(environment.steps))]


def encode(stream):
    return json.dumps(stream, sort_keys=True)


def test_the_two_seat_orders_give_the_transposed_episode_not_a_second_experiment():
    for seed in SEEDS:
        straight = play(pass_agent, buying_agent, seed)
        swapped = play(buying_agent, pass_agent, seed)
        transposed = [[row[1], row[0]] for row in swapped]

        # Non-vacuity: the two runs must actually differ, or the transpose check below would be
        # satisfied by two copies of one episode read in two ways.
        assert encode(straight) != encode(swapped), seed
        assert encode(straight) == encode(transposed), seed


