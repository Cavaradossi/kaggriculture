"""Bounded isolated paired probe for the preregistered town-demand-model repair."""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
RESULT = ROOT / 'src/agent/experiments/results/town-demand-model'
DATA = Path('D:/project/kaggriculture/.research/town-demand-model')
PARENT = ROOT / 'src/agent/experiments/fixtures/measured_bytes/v9_3_layer_stack_main.py'
DEPENDENCIES = ('tools/isolated_file_agent.py', 'tools/obs_codec.py',
                'tools/market_cash_recorder.py', 'tools/oss_ladder.py',
                'tools/winrate_gate.py', 'tools/town_demand_report.py')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def provenance(kind):
    return dict(kind=kind, captured_at=datetime.now(timezone.utc).isoformat(),
                source=subprocess.list2cmdline([sys.executable, *sys.argv]))


AUDIT_PREFIX = '''
_DEMAND_PROBE = dict(calls=0, active_calls=0, consumption_mismatch_turns=0,
                     modified_turns=0, added_orders=0, events=[])
'''
AUDIT_WRAPPER = '''
def _mpx_apply(observation, action):
    step = int(observation['step'])
    if step == 0:
        _DEMAND_PROBE.update(calls=0, active_calls=0, consumption_mismatch_turns=0,
                             modified_turns=0, added_orders=0, events=[])
    _DEMAND_PROBE['calls'] += 1
    active = 144 <= step < 696 and step % 24 in _MPX_HOURS
    if active:
        _DEMAND_PROBE['active_calls'] += 1
        shops = list(observation['town']['unlocked_shops'])
        true_draw = _v9_town_draw(shops, step)
        used = {i: (_mpx_draw_units(i, step, shops)
                    if _mpx_draw_units.__code__.co_argcount == 3
                    else _mpx_draw_units(i, step)) for i in _MPX_ITEMS}
        differs = any(used[i] != true_draw.get(i, 0) for i in _MPX_ITEMS)
        _DEMAND_PROBE['consumption_mismatch_turns'] += int(differs)
    before = copy.deepcopy(action)
    result = _demand_original_apply(observation, action)
    if result != before:
        _DEMAND_PROBE['modified_turns'] += 1
        _DEMAND_PROBE['added_orders'] += max(0, len(result.get('market', [])) - len(before.get('market', [])))
        if len(_DEMAND_PROBE['events']) < 16:
            _DEMAND_PROBE['events'].append(dict(step=step,
                before_market=before.get('market'), after_market=result.get('market'),
                shops=list(observation['town']['unlocked_shops'])))
    return result
'''


def instrument(source):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == '_mpx_apply']
    if len(nodes) != 1:
        raise ValueError('MODELPX audit hook changed')
    node = nodes[0]
    lines = source.splitlines(keepends=True)
    body = ''.join(lines[node.lineno - 1:node.end_lineno])
    body = body.replace('def _mpx_apply(', 'def _demand_original_apply(', 1)
    lines[node.lineno - 1:node.end_lineno] = [AUDIT_PREFIX + body + '\n' + AUDIT_WRAPPER]
    result = ''.join(lines)
    result += "\nig_agent.telemetry = {'demand_probe': _DEMAND_PROBE, 'layers': {k:v for k,v in list(globals().items()) if k.endswith('_REPORT') and isinstance(v, dict)}}\n"
    return result


def seed_check(stage, lo, hi):
    env = dict(os.environ, KAG_OSS_LADDER_ROOT='D:/project/kaggriculture')
    command = [sys.executable, str(ROOT / 'tools/check_seed_band_free.py'),
               '--strict', '--band', f'{lo}-{hi}']
    result = subprocess.run(command, text=True, encoding='utf-8', capture_output=True, env=env)
    row = {**provenance('town-demand-model-seed-band-check'),
           'source': subprocess.list2cmdline(command), 'exit_code': result.returncode,
           'stdout': result.stdout, 'stderr': result.stderr, 'band': [lo, hi]}
    write(RESULT / (stage + '-seed-check.json'), row)
    if result.returncode != 0:
        raise ValueError('seed band not strictly free: ' + result.stdout + result.stderr)


def initialize():
    from tools.town_demand_model import build_source, pinned_engine
    if (RESULT / 'manifest.json').exists():
        raise ValueError('manifest already frozen; use the existing run')
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('set PYTHONHASHSEED before interpreter startup')
    DATA.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(DATA).free < 60 * 1024**3:
        raise RuntimeError('disk below 60 GiB')
    micro = json.loads((RESULT / 'microcheck.json').read_text(encoding='utf-8'))
    if micro['verdict'] != 'PASS':
        raise ValueError('microcheck failed')
    engine = pinned_engine()
    payload = DATA / 'payloads'
    payload.mkdir(exist_ok=True)
    source = PARENT.read_bytes()
    repaired = build_source(source)
    (payload / 'parent.py').write_bytes(source)
    (payload / 'candidate.py').write_bytes(repaired)
    for name, raw in [('parent', source), ('candidate', repaired)]:
        (payload / (name + '_audit.py')).write_text(instrument(raw.decode('utf-8')), encoding='utf-8', newline='\n')
    v53 = ROOT / 'tests/fixtures/opponents/oss-v53-opening-signature/main.py'
    valve = Path('D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads/75fa1c89dde4.py')
    for name, path, prefix in [('v53', v53, '20fe549dd457'), ('valve', valve, '75fa1c89dde4')]:
        if not sha(path).startswith(prefix):
            raise ValueError('opponent bytes changed: ' + name)
        shutil.copyfile(path, payload / (name + '.py'))
    seed_check('all', 260929500, 260929635)
    paths = {name: str(payload / (name + '.py')) for name in
             ('parent', 'candidate', 'parent_audit', 'candidate_audit', 'v53', 'valve')}
    engine_dependencies = {}
    for name in ('kaggle_environments.core', 'kaggle_environments.agent', 'kaggle_environments.utils'):
        path = importlib.import_module(name).__file__
        engine_dependencies[str(path)] = sha(path)
    manifest = {**provenance('town-demand-model-manifest'),
        'parent_sha256': sha(PARENT), 'paths': paths,
        'hashes': {name: sha(path) for name, path in paths.items()},
        'engine_sha256': sha(engine.__file__), 'engine_version': '1.32.7',
        'engine_dependencies': engine_dependencies, 'runner_sha256': sha(__file__),
        'builder_sha256': sha(ROOT / 'tools/town_demand_model.py'),
        'dependencies': {p: sha(ROOT / p) for p in DEPENDENCIES},
        'microcheck_sha256': sha(RESULT / 'microcheck.json'),
        'seed_bands': {'g0': [260929500, 260929503], 'a': [260929508, 260929571], 'b': [260929572, 260929635]},
        'entry_rule': 'positional', 'hashseed': '0', 'reload_on_reset': True,
        'wall_budget_seconds': 7200,
        'checkpoint_boundary': 'whole games; deterministic queue; fresh isolated modules per game',
        'queue_rng_state': random.Random(0).getstate()}
    write(RESULT / 'manifest.json', manifest)
    return manifest


def stable(value):
    if isinstance(value, dict):
        return {k: stable(v) for k, v in value.items() if k not in ('duration', 'remainingOverageTime')}
    if isinstance(value, (list, tuple)):
        return [stable(v) for v in value]
    return value


def play(job):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from tools.market_cash_recorder import recording
    m, name, opponent, seed, seat, repeat = job
    start = time.monotonic()
    row = dict(left=name, right=opponent, seed=seed, seat=seat, repeat=repeat)
    try:
        with IsolatedFileAgent(m['paths'][name], reload_on_reset=True, entry_rule='positional') as left, \
             IsolatedFileAgent(m['paths'][opponent], reload_on_reset=True, entry_rule='positional') as right:
            left.reset(); right.reset()
            agents = [None, None]; agents[seat] = left; agents[1 - seat] = right
            env = make('kaggriculture', configuration={'episodeSteps': 720, 'seed': seed}, debug=False)
            with recording() as cash_rows:
                env.run(agents)
            row['entry'] = {name: left.entry_name, opponent: right.entry_name}
            row['telemetry'] = dict(left.telemetry())
            row['cash'] = [int(f['money']) for f in env.steps[-1][0]['observation']['farms']]
            row['steps'] = len(env.steps)
            row['bad'] = [(t, i, s.get('status')) for t, states in enumerate(env.steps)
                          for i, s in enumerate(states) if s.get('status') not in ('ACTIVE', 'DONE')]
            row['actions_sha256'] = hashlib.sha256(json.dumps([[s.get('action') for s in states] for states in env.steps], sort_keys=True).encode()).hexdigest()
            row['states_sha256'] = hashlib.sha256(json.dumps(stable(env.steps), sort_keys=True).encode()).hexdigest()
            row['cash_identity_residual'] = [row['cash'][i] - env.steps[0][i]['observation']['farms'][i]['money'] -
                sum(r[4] for r in cash_rows if r[1] == i) for i in (0, 1)]
    except Exception as exc:
        import traceback
        row['error'] = repr(exc); row['traceback'] = traceback.format_exc()
    row['seconds'] = time.monotonic() - start
    return row


def cells_for(stage, manifest):
    if stage == 'g0':
        seed = manifest['seed_bands']['g0'][0]
        cells = [(name, 'v53', seed, seat, 0) for seat in (0, 1)
                 for name in ('parent', 'parent_audit', 'candidate', 'candidate_audit')]
        cells += [(name, 'v53', seed, seat, 1) for seat in (0, 1)
                  for name in ('parent_audit', 'candidate_audit')]
        return cells
    lo, hi = manifest['seed_bands'][stage]
    return [(name, opponent, seed, seat, 0) for seed in range(lo, hi + 1)
            for opponent in ('v53', 'valve') for seat in (0, 1)
            for name in ('parent', 'candidate')]


def run(stage, max_seconds, workers):
    from tools.town_demand_model import pinned_engine
    if not 0 < max_seconds <= 60 or not 1 <= workers <= 8:
        raise ValueError('call budget must be <=60 seconds and 1..8 workers')
    engine = pinned_engine()
    m = json.loads((RESULT / 'manifest.json').read_text(encoding='utf-8'))
    elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(m['captured_at'])).total_seconds()
    if elapsed > m['wall_budget_seconds']:
        raise RuntimeError('two-hour wall budget exhausted')
    if sha(__file__) != m['runner_sha256'] or sha(ROOT / 'tools/town_demand_model.py') != m['builder_sha256']:
        raise ValueError('runner or builder drift')
    if sha(engine.__file__) != m['engine_sha256']:
        raise ValueError('engine drift')
    for path, expected in m['dependencies'].items():
        if sha(ROOT / path) != expected:
            raise ValueError('dependency drift: ' + path)
    for path, expected in m['engine_dependencies'].items():
        if sha(path) != expected:
            raise ValueError('engine dependency drift: ' + path)
    if sha(RESULT / 'microcheck.json') != m['microcheck_sha256']:
        raise ValueError('microcheck drift')
    if stage in ('a', 'b'):
        if not json.loads((RESULT / 'g0-report.json').read_text(encoding='utf-8'))['pass']:
            raise ValueError('G0 failed')
        if stage == 'b' and not json.loads((RESULT / 'a-report.json').read_text(encoding='utf-8'))['pass']:
            raise ValueError('A failed')
    for name, path in m['paths'].items():
        if sha(path) != m['hashes'][name]:
            raise ValueError('input drift: ' + name)
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise ValueError('set PYTHONHASHSEED before startup')
    if shutil.disk_usage(DATA).free < 60 * 1024**3:
        raise RuntimeError('disk below 60 GiB')
    cache = RESULT / stage
    if not cache.exists():
        seed_check(stage, *m['seed_bands'][stage])
    cache.mkdir(exist_ok=True)
    cells = cells_for(stage, m)
    pending = []
    identity_inputs = [m['hashes'], m['engine_sha256'], m['runner_sha256'], m['dependencies']]
    for cell in cells:
        identity = hashlib.sha256(json.dumps([identity_inputs, cell], sort_keys=True).encode()).hexdigest()
        path = cache / (identity + '.json')
        if not path.exists():
            pending.append((cell, path))
    deadline = time.monotonic() + max_seconds
    completed = 0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i in range(0, min(len(pending), 256), workers):
            if time.monotonic() >= deadline:
                break
            batch = pending[i:i + workers]
            rows = list(pool.map(play, [(m, *cell) for cell, path in batch]))
            for ((cell, path), row) in zip(batch, rows):
                write(path, {**provenance('town-demand-model-game'), **row})
                completed += 1
                print(json.dumps({'cell': cell, 'error': row.get('error'), 'seconds': round(row['seconds'], 2)}), flush=True)
            write(RESULT / (stage + '-checkpoint.json'), {**provenance('whole-game-checkpoint'),
                'manifest_sha256': sha(RESULT / 'manifest.json'), 'queue_rng_state': m['queue_rng_state'],
                'completed': len(cells) - len(pending) + completed, 'total': len(cells),
                'pending_cells': [cell for cell, path in pending if not path.exists()]})
            if any(row.get('error') or row.get('bad') for row in rows):
                break
    return {'new_games': completed, 'total': len(cells), 'remaining': len(pending) - completed}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('init', 'g0', 'a', 'b'))
    parser.add_argument('--max-seconds', type=float, default=60)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    print(json.dumps(initialize() if args.stage == 'init' else run(args.stage, args.max_seconds, args.workers), ensure_ascii=False))
