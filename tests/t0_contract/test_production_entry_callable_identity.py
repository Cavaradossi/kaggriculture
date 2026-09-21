"""Does the engine's loader pick the same function the module calls `agent`?

kaggle_environments runs a submitted `main.py` through `get_last_callable`, which execs the file and
takes the last callable in the resulting namespace - it does not look the name `agent` up. Our own
`IsolatedFileAgent` does look the name up. If those two ever resolve to different functions, then
every path-loaded evaluation and the online runner disagree about who is playing, and the release
safety net cannot see it. This asserts they agree for the production entry.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from kaggle_environments.agent import get_last_callable  # noqa: E402

ENTRY = pathlib.Path(__file__).resolve().parents[2] / "main.py"


def last_callable_name(text):
    return getattr(get_last_callable(text, path="<test>"), "__name__", "?")


def named_agent(text):
    namespace = {}
    exec(compile(text, "<test>", "exec"), namespace)
    return getattr(namespace.get("agent"), "__name__", "?")


def test_the_engine_picks_the_production_entry_by_its_own_name():
    text = ENTRY.read_text(encoding="utf-8")
    assert last_callable_name(text) == "agent"
    assert named_agent(text) == "agent"
