"""Which function does kaggle_environments actually call out of a module it execs?

CARD-ENDGAME-CLIP-RELEASE-20260921 got exactly +0 on six paired readings because of the answer to
this question, not because of anything about selling wool. `get_last_callable` execs the entry text
into a fresh dict and hands back the last callable in it. A dict key keeps the position of its first
insertion, so a layer that captures the parent in a callable-valued name and then rebinds `agent`
leaves the *parent* as the last callable inserted - the layer is simply never called, and nothing
raises.
"""
import importlib.util
import pathlib

from kaggle_environments.agent import get_last_callable

ARM = pathlib.Path(__file__).resolve().parents[2] / "tools" / "endgame_clip_release_arm.py"

PARENT = '''
def agent(observation, configuration=None):
    return {"who": "parent"}
'''

SILENT_NOOP_LAYER = '''
_BASE_AGENT = agent


def agent(observation, configuration=None):
    action = _BASE_AGENT(observation, configuration)
    action["who"] = "layer"
    return action
'''

HONEST_LAYER = '''
RELEASE_BASE_AGENT = [agent]


def release_clip_agent(observation, configuration=None):
    action = RELEASE_BASE_AGENT[0](observation, configuration)
    action["who"] = "layer"
    return action


agent = release_clip_agent
'''


def clip_release_layer():
    spec = importlib.util.spec_from_file_location("clip_release_arm_under_test", ARM)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    layer = module.LAYER.replace("__OFFER__", "{}").replace("__CAP__", "{}")
    return layer.replace("__FIRST__", "{}")


def picked(text):
    return get_last_callable(text, path="<test>")({}, None)["who"]


def picked_name(text):
    return getattr(get_last_callable(text, path="<test>"), "__name__", "?")


def test_a_layer_that_rebinds_agent_is_never_called():
    assert picked(PARENT + SILENT_NOOP_LAYER) == "parent"


def test_a_layer_naming_its_wrapper_is_the_one_that_runs():
    assert picked(PARENT + HONEST_LAYER) == "layer"


def test_the_shipped_clip_release_layer_is_the_function_the_loader_hands_back():
    # The two cases above read behaviour through a stub parent. The shipped layer's body is driven by
    # the exported price and cap tables, so what this can check is which function object the engine
    # ends up calling.
    assert picked_name(PARENT + clip_release_layer()) == "release_clip_agent"


def test_the_shipped_layer_captures_its_base_in_a_non_callable_box():
    layer = clip_release_layer()
    assert "RELEASE_BASE_AGENT = [agent]" in layer
    assert "_BASE_AGENT = agent" not in layer


def test_the_paired_arm_refuses_a_run_where_the_layer_offered_nothing():
    text = ARM.read_text(encoding="utf-8")
    assert "units_offered" in text and "not one unit" in text
