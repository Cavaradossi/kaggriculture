"""Does the positional entry differ from `module.agent` for v53? Run both in memory, cache untouched.

If they behave identically then the 513-cluster v53 edges already in the cache (played before the entry fix)
and the edges played tonight (after the fix) are the same object and T2 may be read. If they differ, the
cached v53 edges measured a different function than the uploaded package would run, every v53 edge on record
has to be re-measured, and the +966 reading quoted by RESEARCH 4.36/4.37 is about the wrong callable.
Nothing here writes the ladder cache: the episode is run directly, not through `oss_ladder.one()`.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, r"D:/project/kaggriculture-wt/edge-additivity-check")
from tools import oss_ladder as L  # noqa: E402
from kaggle_environments import make  # noqa: E402
from kaggle_environments.agent import get_last_callable  # noqa: E402


def entry(path, by_name=False):
    target = Path(path) / "main.py" if Path(path).is_dir() else Path(path)
    if not by_name:
        return get_last_callable(target.read_text(encoding="utf-8"), path=str(target))
    # the old code path used oss_ladder.load(...).agent; reuse it so this compares the same two rules
    module = L.load(str(target), "probe_named_module")
    return getattr(module, "agent", None)


def play(left_stem, right_stem, seed, seat, right_by_name):
    agents = [None, None]
    agents[seat] = entry(L.resolve(left_stem))
    agents[1 - seat] = entry(L.resolve(right_stem), by_name=right_by_name)
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    return [int(farms[0]["money"]), int(farms[1]["money"])]


VALVE, V53 = "75fa1c89dde4", "20fe549dd457"
cached = json.loads((L.CACHE / "75fa1c89dde4__20fe549dd457__15000__0.json").read_text(encoding="utf-8"))
print("cached row (played before the entry fix) seat0 cash:", cached["cash"])
for seed in (15000, 15001):
    positional = play(VALVE, V53, seed, 0, right_by_name=False)
    named = play(VALVE, V53, seed, 0, right_by_name=True)
    print("   seed %d  positional entry %s   module.agent entry %s   identical=%s" % (
        seed, positional, named, positional == named))
