"""SUB-001: Kaggle must actually call `agent`, not merely be able to find it.

Submission 55397849 scored exactly 3000 -- the untouched starting money -- in
every episode, with 720 no-op turns, no traceback, and a green test suite. The
cause was not in the agent at all:

``kaggle_environments.agent.get_last_callable`` resolves the submitted agent by
POSITION, not by name::

    return [v for v in env.values() if callable(v)][-1]

and ``callable_agent`` then truncates the arguments to whatever that object
accepts::

    args = args[: agent.__code__.co_argcount]

``main.py`` bound ``agent`` first and ``print_build_id`` second, so Kaggle
selected ``print_build_id``, called it with zero arguments once per turn, and
got ``None`` back. ``None`` is not a valid action, so the engine substituted its
default -- ``{"farmer": ["PASS"], "hands": [], "market": []}`` -- for all 720
turns. Nothing raised, so the ONLINE guard never fired and the agent log showed
only a cheerful BUILD_ID line per step.

Every existing test resolved the agent by NAME (``from main import agent``), so
none of them could see it. These tests resolve it by position, exactly as the
grader does.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN = os.path.join(ROOT, "main.py")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "server_obs_step0.json")

#: What the engine falls back to when an agent returns something unusable.
DEFAULT_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def select_like_kaggle(main_path):
    """Resolve the agent exactly as kaggle_environments does.

    Mirrors get_last_callable(): exec the module source, then take the LAST
    callable in the resulting globals. Deliberately does NOT look up the name
    "agent" -- that is the bug this module exists to catch.
    """
    with open(main_path) as f:
        raw = f.read()
    env = {}
    exec(compile(raw, os.path.abspath(main_path), "exec"), env)
    callables = [v for v in env.values() if callable(v)]
    assert callables, "%s binds no callable at module scope" % main_path
    return callables[-1]


def call_like_kaggle(fn, observation, configuration):
    """Invoke with Kaggle's argument truncation."""
    args = [observation, configuration][: fn.__code__.co_argcount]
    return fn(*args)


def test_kaggle_selects_agent_and_not_some_other_callable():
    fn = select_like_kaggle(MAIN)
    assert fn.__name__ == "agent", (
        "Kaggle would call %r, not agent(). `agent` must be the LAST callable "
        "bound at module scope in main.py." % fn.__name__
    )


def test_selected_callable_takes_observation_and_configuration():
    fn = select_like_kaggle(MAIN)
    assert fn.__code__.co_argcount == 2, (
        "Kaggle truncates args to co_argcount; %r accepts %d, so it would be "
        "called without the observation."
        % (fn.__name__, fn.__code__.co_argcount)
    )


def test_entrypoint_acts_on_a_real_server_observation():
    """The exact observation the live grader handed us, replayed end to end.

    A schema-valid action is not sufficient: the engine's default PASS is also
    schema-valid. On step 0 the farm is empty and holds 3000, so a do-nothing
    turn means the pipeline is not running.
    """
    with open(FIXTURE) as f:
        data = json.load(f)

    action = call_like_kaggle(
        select_like_kaggle(MAIN), data["observation"], dict(data["configuration"])
    )

    assert isinstance(action, dict)
    assert {"farmer", "hands", "market"} <= set(action)
    assert action != DEFAULT_ACTION, (
        "entry point returned the engine's default PASS on step 0 -- this is the "
        "zero-action signature that scored 3000 in episode %s" % data["episode_id"]
    )


def test_a_trailing_zero_arg_callable_is_detected(tmp_path):
    """The regression itself: reproduce the old main.py and prove we catch it.

    Without this, a future refactor could reintroduce a trailing helper and the
    two assertions above would be the only thing standing in the way -- with no
    evidence they discriminate.
    """
    broken = tmp_path / "main.py"
    broken.write_text(
        "def agent(observation, configuration):\n"
        "    return {'farmer': ['NORTH'], 'hands': [], 'market': []}\n"
        "\n"
        "def print_build_id():\n"
        "    return None\n"
        "\n"
        "print_build_id()\n"
    )

    fn = select_like_kaggle(str(broken))
    assert fn.__name__ == "print_build_id"
    assert fn.__code__.co_argcount == 0
    # ...and this is what the grader would have recorded as our action.
    assert call_like_kaggle(fn, {"any": "obs"}, {}) is None


def test_submission_entrypoint_does_not_read_env():
    with open(MAIN, encoding="utf-8") as fh:
        source = fh.read()
    assert "os.environ" not in source
    assert "getenv" not in source


def test_l1_binding_stays_last():
    fn = select_like_kaggle(MAIN)
    assert fn.__name__ == "agent"
    assert fn.__code__.co_argcount == 2


def test_starter_policy_is_importable_without_env():
    from src.agent.starter_policy import agent as l0_agent
    assert l0_agent.__name__ == "agent"
    assert l0_agent.__code__.co_argcount == 2
