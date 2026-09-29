import json
import os
import sys
import time
from kaggle_environments import make
from kaggle_environments.agent import get_last_callable

# Ensure project root is importable so `from src.agent...` resolves when we
# exec() main.py below (exec does not add the caller's directory to sys.path).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))



# Registered by the env itself (make("kaggriculture").agents). "starter" was
# missing from this whitelist, so the strongest built-in opponent could not be
# benchmarked at all -- it fell through to open(spec) and raised FileNotFound.
BUILTIN_AGENTS = ("pass", "random", "starter")


def load_agent(spec, expect_entry="agent"):
    """spec: 'pass' | 'random' | 'starter' | <path>.py

    Resolves the entry point the way the platform resolves it, not the way a
    developer guesses. Reading ``namespace["agent"]`` is the name-based lookup that
    let submission 55397849 run 720 turns of default PASS while every test stayed
    green (see the SUB-001 note in ``tools/package.py``), so this uses the pinned
    loader's own ``get_last_callable`` and then asserts the winner really takes two
    arguments. The *name* is asserted against ``expect_entry`` because the platform
    binds the last module-level callable whatever it is called: the shipped lineage
    resolves to ``ig_agent``, and refusing it outright made the documented release
    command unable to run the bytes we actually upload.
    """
    if spec in BUILTIN_AGENTS:
        return spec
    path = os.path.abspath(spec)
    with open(path, encoding="utf-8") as handle:
        raw = handle.read()
    target = get_last_callable(raw, path=path)
    name = getattr(target, "__name__", repr(target))
    argcount = getattr(getattr(target, "__code__", None), "co_argcount", None)
    if name != expect_entry or argcount != 2:
        raise SystemExit(
            f"{path}: the platform would call '{name}' with {argcount} "
            f"argument(s), not a 2-argument '{expect_entry}' (SUB-001)")
    return target


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=720)
    parser.add_argument("--p0", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"))
    parser.add_argument("--p1", default="pass")
    parser.add_argument("--cfg", default="")   # optional JSON overrides
    parser.add_argument("--expect-entry", default="agent",
                        help="name of the callable the platform will bind for any path argument; "
                             "the signature check (two arguments) always applies")
    args = parser.parse_args()

    configuration = {"seed": args.seed}
    if args.cfg:
        configuration.update(json.loads(args.cfg))

    env = make("kaggriculture", configuration=configuration)
    agents = [load_agent(args.p0, expect_entry=args.expect_entry),
              load_agent(args.p1, expect_entry=args.expect_entry)]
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
