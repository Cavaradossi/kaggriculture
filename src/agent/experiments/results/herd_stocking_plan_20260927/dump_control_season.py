"""Play one shipped-agent season against a live examiner and keep the replay.

The stage-0 ledger was read over other people's seasons. This makes one of ours, so the
same profiler can say how many turns our own plan leaves idle and how many of our own
animals go unfed, which is the number the arms are sized against.

Run: python .research/herd_stocking_plan/dump_control_season.py --seed 8300 --out-dir .research/herd_stocking_plan/our_seasons
"""
import argparse
import contextlib
import importlib.util
import io
import json
import pathlib
import sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        spec.loader.exec_module(module)
    return module.agent


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidate", type=pathlib.Path, required=True)
    parser.add_argument("--examiner", type=pathlib.Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--seat", type=int, default=0)
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()

    from kaggle_environments import make
    ours = load(args.candidate, "dump_ours_%d" % args.seed)
    theirs = load(args.examiner, "dump_theirs_%d" % args.seed)
    agents = [None, None]
    agents[args.seat] = ours
    agents[1 - args.seat] = theirs
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": args.seed}, debug=False)
        env.run(agents)

    steps = json.loads(json.dumps(env.steps, default=str))
    document = {key: getattr(env, key) for key in
                ("configuration", "description", "id", "info", "module_version", "name",
                 "rewards", "schema_version", "specification", "statuses", "title")
                if hasattr(env, key)}
    document["steps"] = steps
    document["statuses"] = [str(state.get("status") or "DONE") for state in env.steps[-1]]
    final_farms = env.steps[-1][0]["observation"]["farms"]
    document["rewards"] = [float(farm["money"]) for farm in final_farms]
    document["info"] = dict(document.get("info") or {}, EpisodeId=args.seed,
                            TeamNames=["ours", "examiner"])
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / ("episode-%d-replay.json" % args.seed)
    path.write_text(json.dumps(document), encoding="utf-8")
    farms = env.steps[-1][0]["observation"]["farms"]
    print("wrote %s  ours %.0f  theirs %.0f  turns %d"
          % (path, farms[args.seat]["money"], farms[1 - args.seat]["money"], len(env.steps) - 1))


if __name__ == "__main__":
    main()
