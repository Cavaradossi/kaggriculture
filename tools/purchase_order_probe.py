"""Bounded, isolated source-repair probe; raw games never authorize promotion."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
RESULT = ROOT / 'src/agent/experiments/results/purchase-order-preservation'
DATA = Path('D:/project/kaggriculture/.research/purchase-order-preservation')
PARENT = ROOT / 'src/agent/experiments/fixtures/measured_bytes/v9_3_layer_stack_main.py'
DEPENDENCIES = ('tools/isolated_file_agent.py', 'tools/obs_codec.py', 'tools/market_cash_recorder.py')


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
                source='D:/project/kaggriculture/.venv/Scripts/python.exe ' + ' '.join(sys.argv))


AUDIT = '''
_ORDER_PROBE = dict(calls=0, crossing_turns=0, events=[])
def _order_probe(observation, action):
    if int(observation.get('step', 0)) == 0:
        _ORDER_PROBE.update(calls=0, crossing_turns=0, events=[])
    _ORDER_PROBE['calls'] += 1
    market = action.get('market', []) if isinstance(action, dict) else []
    seen = {}; barriers = 0; crossing = False
    for i, o in enumerate(market):
        if not o: continue
        if o[0] in ('BUY_PRODUCT','BUY_SEED','BUY_ANIMAL','HIRE','BUY_LAND'):
            barriers += 1
        if len(o) >= 3 and o[0] in ('SELL','BUY_PRODUCT','BUY_SEED'):
            key = (o[0],o[1])
            if key in seen and seen[key] < barriers: crossing = True
            seen[key] = barriers
    if crossing:
        _ORDER_PROBE['crossing_turns'] += 1
        if len(_ORDER_PROBE['events']) < 16:
            _ORDER_PROBE['events'].append(dict(step=int(observation['step']),
                player=int(observation['player']), market=copy.deepcopy(market),
                money=observation['farms'][int(observation['player'])]['money'],
                shed=dict(observation['private']['shed'])))
'''


def instrument(source):
    token = 'def _mg_apply(observation, action):\n'
    if source.count(token) != 1:
        raise ValueError('merge hook changed')
    source = source.replace(token, AUDIT + '\n' + token + '    _order_probe(observation, action)\n', 1)
    source += "\nig_agent.telemetry = {'order_probe': _ORDER_PROBE, 'layers': {k:v for k,v in list(globals().items()) if k.endswith('_REPORT') and isinstance(v, dict)}}\n"
    return source


def initialize():
    from tools.purchase_order_preservation import build_source
    import kaggle_environments.envs.kaggriculture.kaggriculture as engine
    DATA.mkdir(parents=True, exist_ok=True)
    payload = DATA / 'payloads'
    payload.mkdir(exist_ok=True)
    # Use the exact upload bytes and preserve its source file without normalizing newlines.
    (payload / 'parent.py').write_bytes(PARENT.read_bytes())
    source = PARENT.read_text(encoding='utf-8')
    repaired = build_source(PARENT.read_bytes()).decode('utf-8')
    (payload / 'candidate.py').write_text(repaired, encoding='utf-8', newline='\n')
    for name, text in [('parent',source), ('candidate',repaired)]:
        (payload / (name + '_audit.py')).write_text(instrument(text), encoding='utf-8', newline='\n')
    v53 = ROOT / 'tests/fixtures/opponents/oss-v53-opening-signature/main.py'
    valve = Path('D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads/75fa1c89dde4.py')
    for name, path, prefix in [('v53',v53,'20fe549dd457'),('valve',valve,'75fa1c89dde4')]:
        if not sha(path).startswith(prefix): raise ValueError('opponent bytes changed: '+name)
        shutil.copyfile(path, payload / (name+'.py'))
    paths = {p.stem:str(p) for p in payload.glob('*.py')}
    manifest = {**provenance('purchase-order-preservation-manifest'),
        'parent_sha256':sha(PARENT), 'paths':paths,
        'hashes':{k:sha(v) for k,v in paths.items()}, 'engine_sha256':sha(engine.__file__),
        'engine_version':'1.32.7', 'runner_sha256':sha(__file__),
        'builder_sha256':sha(ROOT/'tools/purchase_order_preservation.py'),
        'dependencies':{p:sha(ROOT/p) for p in DEPENDENCIES},
        'seed_bands':{'g0':[260929300,260929303],'a':[260929308,260929371], 'b':[260929372,260929435]},
        'entry_rule':'positional', 'hashseed':'0', 'reload_on_reset':True,
        'checkpoint_boundary':'whole games; each next game starts from seed and reloaded agents',
        'queue_rng_state':random.Random(0).getstate()}
    write(RESULT/'manifest.json',manifest)
    return manifest


def stable(value):
    if isinstance(value,dict):
        return {k:stable(v) for k,v in value.items() if k not in ('duration','remainingOverageTime')}
    if isinstance(value,(list,tuple)): return [stable(v) for v in value]
    return value


def play(job):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from tools.market_cash_recorder import recording
    m, name, opponent, seed, seat, repeat = job
    start = time.monotonic()
    row = dict(left=name,right=opponent,seed=seed,seat=seat,repeat=repeat)
    try:
        with IsolatedFileAgent(m['paths'][name],reload_on_reset=True,entry_rule='positional') as left, \
             IsolatedFileAgent(m['paths'][opponent],reload_on_reset=True,entry_rule='positional') as right:
            left.reset(); right.reset()
            agents=[None,None]; agents[seat]=left; agents[1-seat]=right
            env=make('kaggriculture', configuration={'episodeSteps':720,'seed':seed},debug=False)
            with recording() as cash_rows: env.run(agents)
            row['entry']={name:left.entry_name,opponent:right.entry_name}
            row['telemetry']=dict(left.telemetry())
            row['cash']=[int(f['money']) for f in env.steps[-1][0]['observation']['farms']]
            row['steps']=len(env.steps)
            row['bad']=[(t,i,s.get('status')) for t,states in enumerate(env.steps) for i,s in enumerate(states)
                        if s.get('status') not in ('ACTIVE','DONE')]
            row['actions_sha256']=hashlib.sha256(json.dumps([[s.get('action') for s in states] for states in env.steps],sort_keys=True).encode()).hexdigest()
            row['states_sha256']=hashlib.sha256(json.dumps(stable(env.steps),sort_keys=True).encode()).hexdigest()
            row['cash_identity_residual']=[row['cash'][i]-env.steps[0][i]['observation']['farms'][i]['money']-
                sum(r[4] for r in cash_rows if r[1]==i) for i in (0,1)]
    except Exception as exc:
        import traceback
        row['error']=repr(exc); row['traceback']=traceback.format_exc()
    row['seconds']=time.monotonic()-start
    return row


def run(stage, max_seconds, workers):
    import kaggle_environments.envs.kaggriculture.kaggriculture as engine
    m=json.loads((RESULT/'manifest.json').read_text(encoding='utf-8'))
    if sha(__file__)!=m['runner_sha256']: raise ValueError('runner drift')
    if sha(ROOT/'tools/purchase_order_preservation.py')!=m['builder_sha256']: raise ValueError('builder drift')
    if sha(engine.__file__)!=m['engine_sha256']: raise ValueError('engine drift')
    for path,expected in m['dependencies'].items():
        if sha(ROOT/path)!=expected: raise ValueError('dependency drift: '+path)
    if stage in ('a','b'):
        g0=json.loads((RESULT/'g0-report.json').read_text(encoding='utf-8'))
        if not g0['pass']: raise ValueError('G0 failed')
        if stage=='b' and not json.loads((RESULT/'a-report.json').read_text(encoding='utf-8'))['pass']:
            raise ValueError('A failed')
    for name,path in m['paths'].items():
        if sha(path)!=m['hashes'][name]: raise ValueError('input drift: '+name)
    if os.environ.get('PYTHONHASHSEED')!='0': raise ValueError('set PYTHONHASHSEED before startup')
    if shutil.disk_usage(DATA).free < 60 * 1024**3: raise RuntimeError('disk below 60 GiB')
    if stage=='g0':
        cells=[(name,'v53',seed,seat,0) for seed in (260929300,260929301) for seat in (0,1)
               for name in ('parent_audit','candidate_audit')]
        cells += [(name,'v53',260929300,seat,1) for name in ('parent','parent_audit') for seat in (0,1)]
    else:
        lo,hi=m['seed_bands'][stage]
        cells=[(name,op,seed,seat,0) for seed in range(lo,hi+1) for op in ('v53','valve')
               for seat in (0,1) for name in ('parent','candidate')]
    cache=RESULT/stage; cache.mkdir(exist_ok=True)
    pending=[]
    for cell in cells:
        identity=hashlib.sha256(json.dumps([m['hashes'],m['engine_sha256'],m['runner_sha256'],cell],sort_keys=True).encode()).hexdigest()
        path=cache/(identity+'.json')
        if not path.exists(): pending.append((cell,path))
    deadline=time.monotonic()+max_seconds; completed=0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i in range(0,min(len(pending),256),workers):
            if time.monotonic()>=deadline: break
            batch=pending[i:i+workers]
            rows=list(pool.map(play,[(m,*cell) for cell,path in batch]))
            for ((cell,path),row) in zip(batch,rows):
                write(path,{**provenance('purchase-order-preservation-game'),**row})
                completed+=1
                print(json.dumps({'cell':cell,'cash':row.get('cash'),'error':row.get('error'),'seconds':round(row['seconds'],2)}),flush=True)
            write(RESULT/(stage+'-checkpoint.json'),{**provenance('whole-game-checkpoint'),
                'manifest_sha256':sha(RESULT/'manifest.json'),'queue_rng_state':m['queue_rng_state'],
                'completed':len(cells)-len(pending)+completed,'total':len(cells),
                'pending_cells':[cell for cell,path in pending if not path.exists()]})
    return {'new_games':completed,'total':len(cells),'remaining':len(pending)-completed}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=('init','g0','a','b'))
    parser.add_argument('--max-seconds',type=float,default=60)
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if args.stage=='init':
        initialize()
        print(json.dumps({'manifest':str(RESULT/'manifest.json')}))
    else:
        print(json.dumps(run(args.stage,args.max_seconds,args.workers),ensure_ascii=False))
