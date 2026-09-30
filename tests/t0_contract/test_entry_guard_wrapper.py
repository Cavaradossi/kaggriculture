"""The submission entry must return a legal action when the observation is not what it expects.

Why this exists: the incumbent bytes we upload are a single 7,482-line `main.py` whose last callable is
`ig_agent`. Read at 2026-09-30T00:48Z, calling that entry with `{}`, `{"step": 0}`, a struct without
`get`, or `None` raises `KeyError: 'player'` / `AttributeError` instead of returning an action, because
its `try` only wraps the logic the layer *adds*, not the delegated policy call. AGENTS.md non-negotiable
rule 3 requires a schema-valid safe fallback on unexpected input, so the guard has to wrap the whole call.

The shape being tested is the one the repository's own production `main.py` already uses: a wrapper that
becomes the module's last callable (Kaggle binds the last callable, not `agent`) and a fallback that
mirrors the engine's action schema.
"""
import importlib.util
import pathlib
import sys
import tarfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import tools.entry_guard_wrapper as guard


def write_parent(tmp_path, body):
    module = tmp_path / 'parent_main.py'
    module.write_text(body, encoding='utf-8')
    return module


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BROKEN_PARENT = '''
def policy_agent(observation, configuration=None):
    return {"farmer": [observation["required_key"]], "hands": [], "market": []}
'''


def test_the_built_entry_returns_a_legal_action_instead_of_raising(tmp_path):
    parent = write_parent(tmp_path, BROKEN_PARENT)
    built = guard.build_entry(parent, tmp_path / 'guarded_main.py')
    module = load(built, 'guarded_partial')
    action = module.kaggle_agent({})                       # must not raise
    assert action['farmer'] == ['PASS']
    assert isinstance(action['hands'], list) and isinstance(action['market'], list)


def test_the_wrapper_is_the_last_callable_so_the_platform_actually_binds_it(tmp_path):
    """Kaggle runs the module's last callable, so appending is only correct if the guard ends up last."""
    parent = write_parent(tmp_path, BROKEN_PARENT)
    module = load(guard.build_entry(parent, tmp_path / 'guarded_main.py'), 'guarded_order')
    callables = [name for name, value in vars(module).items() if callable(value)
                 and getattr(value, '__module__', None) == module.__name__]
    assert callables[-1] == 'kaggle_agent'


def test_a_wellformed_observation_still_gets_the_parents_action_bit_for_bit(tmp_path):
    """The guard must change only the error path, or it is a strategy edit and belongs to another brief."""
    parent_body = '''
def policy_agent(observation, configuration=None):
    return {"farmer": ["WORK", observation.get("step")], "hands": [], "market": []}
'''
    parent = write_parent(tmp_path, parent_body)
    original = load(parent, 'order_original')
    guarded = load(guard.build_entry(parent, tmp_path / 'guarded_main.py'), 'order_guarded')
    for step in range(5):
        observation = {'step': step, 'player': 0}
        assert guarded.kaggle_agent(observation) == original.policy_agent(observation)


def test_the_packed_archive_is_reproducible_so_a_pinned_hash_survives_a_fresh_clone(tmp_path):
    """The bytes that get uploaded are what a claim must be pinned to, not the text before packing."""
    parent = write_parent(tmp_path, BROKEN_PARENT)
    entry = guard.build_entry(parent, tmp_path / 'guarded_main.py')
    first = guard.package_archive(entry, tmp_path / 'a.tar.gz')
    second = guard.package_archive(entry, tmp_path / 'b.tar.gz')
    assert first.read_bytes() == second.read_bytes()
    with tarfile.open(first) as tar:
        assert [member.name for member in tar.getmembers()] == ['main.py']


def test_a_parent_that_already_exports_kaggle_agent_still_resolves_to_the_guard(tmp_path):
    """The incumbent ends with `kaggle_agent = cha20_entry_agent`, so rebinding must not self-recurse."""
    parent_body = BROKEN_PARENT + '\nkaggle_agent = policy_agent\n'
    parent = write_parent(tmp_path, parent_body)
    module = load(guard.build_entry(parent, tmp_path / 'guarded_main.py'), 'guarded_rebind')
    assert module.kaggle_agent is module.entry_guarded_agent
    assert module.kaggle_agent({})['farmer'] == ['PASS']          # the parent would raise here
    names = [name for name, value in vars(module).items() if callable(value)
             and getattr(value, '__module__', None) == module.__name__]
    assert getattr(module, names[-1]) is module.entry_guarded_agent


def test_the_fallback_sizes_the_hands_from_the_observation_without_raising(tmp_path):
    """A two-hand farm answered with one PASS is an illegal action, so the fallback must read the count."""
    parent = write_parent(tmp_path, BROKEN_PARENT)
    module = load(guard.build_entry(parent, tmp_path / 'guarded_main.py'), 'guarded_hands')
    observation = {'id': 0, 'farms': [{'hands': [{}, {}]}]}
    action = module.kaggle_agent(observation)
    assert len(action['hands']) == 2 and action['hands'][0] == ['PASS']


def test_the_online_guard_uses_no_assertions_and_no_absolute_paths(tmp_path):
    """Rule 3 bans assertions as control flow and rule 1 bans absolute paths in shipped bytes."""
    parent = write_parent(tmp_path, BROKEN_PARENT)
    source = guard.build_entry(parent, tmp_path / 'guarded_main.py').read_text(encoding='utf-8')
    added = source[len(BROKEN_PARENT):]
    assert 'assert ' not in added
    assert 'D:/project' not in added and 'D:\\\\project' not in added


def test_the_probe_reports_the_package_raise_not_its_own_missing_attribute(tmp_path):
    """Caught 2026-09-30T01:11Z: the probe called `module.kaggle_agent`, a name only the v9-3 lineage exports.

    Every package whose entry is bound under another name (`agent`, `release_agent`) then looked like
    it raised `AttributeError` on all five probes, which was our instrument, not their behaviour.
    """
    parent_body = '''
def agent(observation, configuration=None):
    if "step" not in observation:
        raise ValueError("no step")
    return {"farmer": ["PASS"], "hands": [], "market": []}
'''
    results = guard.probe_module(load(write_parent(tmp_path, parent_body), 'probe_bound_entry'))
    assert results['step_zero']['raised'] is None              # a step is present, so it answers
    assert results['empty_dict']['raised'] == 'ValueError'     # the package's own raise, not ours
    assert results['none']['raised'] == 'TypeError'            # `"step" not in None`, the package's error
    assert all('kaggle_agent' not in results[key].get('detail', '') for key in results)


def test_the_probe_still_reaches_the_guard_after_that_change(tmp_path):
    parent = write_parent(tmp_path, BROKEN_PARENT)
    module = load(guard.build_entry(parent, tmp_path / 'guarded_main.py'), 'probe_after_guard')
    assert guard.probe_module(module)['empty_dict']['legal_fallback'] is True
