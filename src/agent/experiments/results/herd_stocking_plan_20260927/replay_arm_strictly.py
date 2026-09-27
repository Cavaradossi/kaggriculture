"""Feed a recorded season's observations back through one arm and let it raise.

The paired runner cannot see an arm's own bug: the shipped entry swallows every
exception into an all-PASS fallback, so a broken overlay reads as a cheap season rather
than a broken one. This replays the observations with the swallow removed.

Run: python .research/herd_stocking_plan/replay_arm_strictly.py --arm candidate/stock_cows_main.py --episode .research/herd_stocking_plan/our_seasons/episode-8300-replay.json
"""
import argparse
import importlib.util
import json
import pathlib
import re
import sys


def strict_source(path):
    text = path.read_text(encoding="utf-8")
    return re.sub(r"    except Exception:\n        return _online_pass_fallback\(observation\)",
                  "    except Exception as exc:\n        raise RuntimeError('arm raised: %r' % exc) from exc",
                  text)


def load(source, name):
    module = type(sys)(name)
    exec(compile(source, name, "exec"), module.__dict__)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--arm", type=pathlib.Path, required=True)
    parser.add_argument("--episode", type=pathlib.Path, required=True)
    parser.add_argument("--seat", type=int, default=0)
    parser.add_argument("--turns", type=int, default=719)
    args = parser.parse_args()

    arm = load(strict_source(args.arm), "strict_arm")
    document = json.loads(args.episode.read_text(encoding="utf-8"))
    steps = document["steps"]
    configuration = document.get("configuration", {})
    played = 0
    for index in range(len(steps)):
        state = steps[index][args.seat]
        observation = state.get("observation")
        if not isinstance(observation, dict) or "farms" not in observation:
            continue
        if played >= args.turns:
            break
        played += 1
        try:
            arm.agent(observation, configuration)
        except RuntimeError as failure:
            print("step %d seat %d: %s" % (index, args.seat, failure))
            raise
    print("replayed %d turns with no raise" % played)


if __name__ == "__main__":
    main()
