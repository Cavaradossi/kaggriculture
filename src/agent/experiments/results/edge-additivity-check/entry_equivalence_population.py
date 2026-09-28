"""Does population's named entry differ from the callable Kaggle runs? Two seeds, cache untouched.

v53 was found to differ (its last callable `_e363_agent` is a different implementation than `agent`), so the
question for population `98df1455ad92` is whether the same is true there or whether `v15_submission_entry`
merely delegates to the module's live `agent`. If the two produce identical cash, the recorded edges against
population stay valid as readings of the uploaded behaviour and must NOT be retracted; if they differ, every
population edge on record measured a different callable.
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, r"D:/project/kaggriculture-wt/edge-additivity-check")
from tools import oss_ladder as L  # noqa: E402
from kaggle_environments import make  # noqa: E402
from kaggle_environments.agent import get_last_callable  # noqa: E402


def target(stem):
    p = Path(L.resolve(stem))
    return p / "main.py" if p.is_dir() else p


def positional(stem):
    t = target(stem)
    return get_last_callable(t.read_text(encoding="utf-8"), path=str(t))


def named(stem):
    return getattr(L.load(str(target(stem)), "eq_" + stem), "agent", None)


def play(opp_stem, entry, seed, seat):
    agents = [None, None]
    agents[seat] = positional(opp_stem)
    agents[1 - seat] = entry
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    return [int(farms[0]["money"]), int(farms[1]["money"])]


POP, REF = "98df1455ad92", "80b97ae30c0f"
for seed in (10513, 10514):
    a = play(REF, named(POP), seed, 0)
    b = play(REF, positional(POP), seed, 0)
    print("seed %d  named agent %s   positional entry %s   identical=%s" % (seed, a, b, a == b))
