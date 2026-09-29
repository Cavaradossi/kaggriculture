"""Build the single preregistered MODELPX consumption repair and microcheck it."""
from __future__ import annotations

import argparse
import ast
import copy
from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PARENT = ROOT / 'src/agent/experiments/fixtures/measured_bytes/v9_3_layer_stack_main.py'
PARENT_SHA256 = '36812d632b181fee7e0f249fa3a1eb364e0d373d6e4211f4e49803e8dd3582aa'
ENGINE_SHA256 = 'bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e'
NEW_DRAW = '''def _mpx_draw_units(item, step, shops):
    # Match the pinned engine's per-instance shop and town-center consumption.
    return _v9_town_draw(shops, step).get(item, 0)
'''


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_source(parent: bytes, enabled: bool = True) -> bytes:
    if digest(parent) != PARENT_SHA256:
        raise ValueError('frozen parent hash mismatch')
    if not enabled:
        return parent
    source = parent.decode('utf-8')
    tree = ast.parse(source)
    draw = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_mpx_draw_units']
    if len(draw) != 1:
        raise ValueError('expected one MODELPX draw function')
    lines = source.splitlines(keepends=True)
    lines[draw[0].lineno - 1:draw[0].end_lineno] = [NEW_DRAW]
    source = ''.join(lines)
    replacements = {
        '_mpx_draw_units(i, step - 1)': '_mpx_draw_units(i, step - 1, prev["shops"])',
        'hist["prev"] = {"step": step, "inv": inv_now, "own": {}}':
            'hist["prev"] = {"step": step, "inv": inv_now, "own": {},\n'
            '                    "shops": list(observation["town"]["unlocked_shops"])}',
        '_mpx_draw_units(item, step)':
            '_mpx_draw_units(item, step, observation["town"]["unlocked_shops"])',
    }
    for old, new in replacements.items():
        if source.count(old) != 1:
            raise ValueError('frozen call site changed: ' + old)
        source = source.replace(old, new, 1)
    # Only the consumer and its deterministic helper may differ at module level.
    changed = {'_mpx_draw_units', '_mpx_apply'}
    before = [ast.dump(n, include_attributes=False) for n in tree.body
              if not isinstance(n, ast.FunctionDef) or n.name not in changed]
    after_tree = ast.parse(source)
    after = [ast.dump(n, include_attributes=False) for n in after_tree.body
             if not isinstance(n, ast.FunctionDef) or n.name not in changed]
    if before != after:
        raise ValueError('unexpected change outside the frozen scope')
    return source.encode('utf-8')


def load(source: bytes) -> dict:
    namespace = {'__name__': 'town_demand_microcheck', '__file__': str(DEFAULT_PARENT)}
    exec(compile(source, str(DEFAULT_PARENT), 'exec'), namespace)
    return namespace


def pinned_engine():
    engine = importlib.import_module('kaggle_environments.envs.kaggriculture.kaggriculture')
    if digest(Path(engine.__file__).read_bytes()) != ENGINE_SHA256:
        raise ValueError('engine source drift')
    return engine


def engine_draw(engine, shops, step):
    market = engine._new_market()
    before = dict(market['inventory'])
    observation = SimpleNamespace(market=market, town={'unlocked_shops': list(shops)})
    engine._town_consume(SimpleNamespace(configuration={}),
                         [SimpleNamespace(observation=observation)], step)
    return {item: before[item] - market['inventory'][item] for item in engine.PRODUCTS}


def observation(engine, *, step=588, shops=None):
    farms = [engine._new_farm(10, 10000), engine._new_farm(10, 10000)]
    private = engine._new_private()
    private['shed']['MILK'] = 6
    market = engine._new_market()
    market['inventory']['MILK'] = 9900
    engine._refresh_prices(market)
    return {'step': step, 'day': step // 24, 'hour': step % 24, 'player': 0,
            'farms': farms, 'private': private, 'market': market,
            'town': {'unlocked_shops': list(shops or [])}}


def microcheck(parent_path=DEFAULT_PARENT, out_path=None):
    parent = Path(parent_path).read_bytes()
    candidate = build_source(parent)
    p, c = load(parent), load(candidate)
    engine = pinned_engine()
    cases = []
    shop_cases = [[], *[[shop] for shop in engine.SHOPS],
                  ['YARN_STORE'] * 8, ['SMOOTHIE_SHOP'] * 6,
                  list(engine.SHOPS)]
    for shops in shop_cases:
        for step in (0, 1, 4, 23, 24, 588, 599, 600):
            expected = engine_draw(engine, shops, step)
            actual = {item: c['_mpx_draw_units'](item, step, shops) for item in c['_MPX_ITEMS']}
            cases.append({'shops': shops, 'step': step,
                          'expected': {k: expected[k] for k in actual}, 'actual': actual,
                          'pass': all(actual[k] == expected[k] for k in actual)})
    parent_action = {'farmer': ['PASS'], 'hands': [], 'market': []}
    obs = observation(engine, shops=['SMOOTHIE_SHOP'] * 6)
    for ns in (p, c):
        ns['_IMPL'].chassis.players[0] = {'route': 0}
        ns['_MPX_HIST'].clear()
    old = p['_mpx_apply'](copy.deepcopy(obs), copy.deepcopy(parent_action))
    new = c['_mpx_apply'](copy.deepcopy(obs), copy.deepcopy(parent_action))
    # Distinguish previous shop snapshot from the currently visible multiset.
    # This is a synthetic consecutive-state arithmetic test, not a claim that
    # shops change in the middle of the day in the real engine.
    next_obs = observation(engine, step=589, shops=[])
    prev_inv = {k: next_obs['market']['inventory'][k] for k in c['_MPX_ITEMS']}
    c['_MPX_HIST'][0] = {'prev': {'step': 588, 'inv': prev_inv,
                                'own': {}, 'shops': ['SMOOTHIE_SHOP'] * 6}}
    c['_mpx_apply'](next_obs, copy.deepcopy(parent_action))
    inferred_milk = c['_MPX_HIST'][0]['MILK'][-1]
    stored = c['_MPX_HIST'][0]['prev']['shops']
    next_obs['town']['unlocked_shops'].append('YARN_STORE')
    copied = stored == []
    # The existing window is closed at midnight; preserve that behavior even
    # if a saved previous-day record exists. Do not invent a new active window.
    midnight = observation(engine, step=600, shops=['YARN_STORE'])
    history_before = copy.deepcopy(c['_MPX_HIST'])
    midnight_action = c['_mpx_apply'](midnight, copy.deepcopy(parent_action))
    midnight_unchanged = c['_MPX_HIST'] == history_before and midnight_action == parent_action
    from kaggle_environments.agent import get_last_callable
    entry = get_last_callable(candidate.decode('utf-8'))
    passed = (all(x['pass'] for x in cases) and old['market'] == [['SELL', 'MILK', 3]]
              and new == parent_action and inferred_milk == 6 and copied
              and midnight_unchanged and entry.__name__ == 'ig_agent'
              and build_source(parent, False) == parent)
    result = {'kind': 'town-demand-model-official-engine-microcheck',
              'captured_at': datetime.now(timezone.utc).isoformat(),
              'source': str(sys.executable) + ' ' + ' '.join(sys.argv),
              'parent_sha256': PARENT_SHA256, 'candidate_sha256': digest(candidate),
              'engine_sha256': ENGINE_SHA256, 'official_entry': entry.__name__,
              'cases': cases, 'counterexample': {'parent': old, 'candidate': new},
              'previous_shop_snapshot_inferred_milk': inferred_milk,
              'snapshot_copied': copied, 'midnight_window_unchanged': midnight_unchanged,
              'off_bytes_exact': build_source(parent, False) == parent,
              'verdict': 'PASS' if passed else 'FAIL', 'full_episodes': 0,
              'scope': 'deterministic consumption and wiring only; no benefit or natural-incidence claim'}
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('microcheck', 'build'))
    parser.add_argument('--parent', type=Path, default=DEFAULT_PARENT)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--off', action='store_true')
    args = parser.parse_args()
    if args.command == 'microcheck':
        result = microcheck(args.parent, args.out)
        print(json.dumps({k: v for k, v in result.items() if k != 'cases'}))
        raise SystemExit(result['verdict'] != 'PASS')
    result = build_source(args.parent.read_bytes(), not args.off)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(result)
    print(json.dumps({'out': str(args.out), 'sha256': digest(result)}))
