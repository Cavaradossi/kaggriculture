import json
import os
import sys
import time
from kaggle_environments import make

# Ensure project root is importable so `from src.agent...` resolves when we
# exec() main.py below (exec does not add the caller's directory to sys.path).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))



# Registered by the env itself (make("kaggriculture").agents). "starter" was
# missing from this whitelist, so the strongest built-in opponent could not be
# benchmarked at all -- it fell through to open(spec) and raised FileNotFound.
BUILTIN_AGENTS = ("pass", "random", "starter")


def load_agent(spec):
    """spec: 'pass' | 'random' | 'starter' | <path>.py"""
    if spec in BUILTIN_AGENTS:
        return spec
    namespace = {}
    code = open(spec).read()
    exec(compile(code, spec, "exec"), namespace)
    return namespace["agent"]


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=720)
    parser.add_argument("--p0", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"))
    parser.add_argument("--p1", default="pass")
    parser.add_argument("--cfg", default="")   # optional JSON overrides
    args = parser.parse_args()

    configuration = {"seed": args.seed}
    if args.cfg:
        configuration.update(json.loads(args.cfg))

    env = make("kaggriculture", configuration=configuration)
    agents = [load_agent(args.p0), load_agent(args.p1)]
    t0 = time.perf_counter()
    env.run(agents)
    elapsed = time.perf_counter() - t0

    status_list = [s.status for s in env.state]
    reward_list = [s.reward for s in env.state]

    print(f"seed={args.seed} steps={len(env.steps)} t={elapsed:.3f}s")
    print("status:", status_list)
    print("reward:", reward_list)
    return 0 if all(s == "DONE" for s in status_list) else 1


if __name__ == "__main__":
    sys.exit(main())
