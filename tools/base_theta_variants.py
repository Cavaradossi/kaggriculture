"""Burn one constant into the base's mid-season release valve and prove the constant moves behaviour.

The valve is `_r36_reserve` (`:3987` of the base), live for `192 <= step < 696`. It calls an item
glutted when `prices[i] <= V9_RACEGATE_BASE[i] + V9_RACEGATE_MARGIN`, and when nothing is glutted it
delegates straight to the parent tape's own reservation (`_V9_RACEGATE_RESERVE`). That makes the one
shipped scalar `V9_RACEGATE_MARGIN = 0` (`:3982`) a structural switch and a dial at the same time:
very negative means the valve never fires and the parent tape runs, very positive means it fires on
every turn in the window. Section 4.31 enumerates it as fixed constants; section 4.21 only ever
tested a fitted head pushing the same scalar around in one direction, and lost.

    python tools/theta_variants.py build --margins -1000,-120,-60,-30,-15,15,30,60,120,1000
    python tools/theta_variants.py probe --payload <sha12> --seed 11603

Appending the rebinding at the end of the module is enough because the call site reads the name as a
global, which is what section 4.21 established; nothing here edits a function body.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import datetime
import hashlib
import io
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAYLOADS = pathlib.Path(os.environ.get('KAG_OSS_LADDER_ROOT', 'D:/project/kaggriculture')) / '.research/oss_reproduce_20260921/payloads'
BASE = PAYLOADS / '80b97ae30c0f.py'
MANIFEST = ROOT / 'src/agent/experiments/results/base-release-valve-theta-grid/variants.json'


def build(margins):
    source = BASE.read_text(encoding='utf-8')
    shipped = 'V9_RACEGATE_MARGIN = 0\n'
    if source.count('V9_RACEGATE_MARGIN = 0') != 1:
        raise SystemExit('the shipped scalar is not unique; refusing to build')
    made = []
    for margin in margins:
        if margin == 0:
            raise SystemExit('margin 0 is the shipped byte; it is the control, not a cell')
        out = source + 'V9_RACEGATE_MARGIN = %d\n' % margin
        blob = out.encode('utf-8')
        stem = hashlib.sha256(blob).hexdigest()[:12]
        path = PAYLOADS / (stem + '.py')
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()[:12] != stem:
            raise SystemExit('staged name collides with different bytes at %s' % path)
        path.write_bytes(blob)
        if path.stem != hashlib.sha256(path.read_bytes()).hexdigest()[:12]:
            raise SystemExit('staged name does not equal content hash')
        made.append(dict(margin=margin, payload=stem, path=str(path), appended_line='V9_RACEGATE_MARGIN = %d' % margin,
                         bytes=len(blob), delta_bytes=len(blob) - len(source.encode('utf-8'))))
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(
        kind='theta_variants',
        captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source='python tools/base_theta_variants.py build --margins ' + ','.join(str(m) for m in margins),
        base=dict(payload='80b97ae30c0f', shipped_margin_line='V9_RACEGATE_MARGIN = 0', path=str(BASE)),
        mechanism=('appended rebinding of one module global; the call site reads it as a global so no '
                   'function body is edited'),
        variants=made), ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(dict(count=len(made), payloads=[m['payload'] for m in made]), ensure_ascii=False))
    return 0


def probe(payload, seed):
    """One episode against the shipped base, counting turns where the constant changed the action."""
    os.environ.setdefault('PYTHONHASHSEED', '0')
    sys.path.insert(0, str(ROOT))
    from tools import oss_ladder
    from kaggle_environments import make

    rival = oss_ladder.load(BASE, 'theta_opp').agent
    module = oss_ladder.load(PAYLOADS / (payload + '.py'), 'theta_%s' % payload)
    chassis = module._IMPL.chassis
    seen = {'calls': 0, 'changed_turns': 0, 'window_turns': 0, 'sell_quantity_touched': 0}
    original = module._r36_reserve

    def instrumented(obs, action):
        before = copy.deepcopy(action)
        result = original(obs, action)
        out = result if isinstance(result, dict) else action
        seen['calls'] += 1
        if 192 <= int(obs['step']) < 696:
            seen['window_turns'] += 1
        sells = lambda a: sorted((o[1], o[2]) for o in (a.get('market') or []) if o and o[0] == 'SELL')
        if out != before:
            seen['changed_turns'] += 1
            seen['sell_quantity_touched'] += sum(abs(x[1] - y[1]) for x, y in zip(sells(out), sells(before)))
        return out

    module._r36_reserve = instrumented
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make('kaggriculture', configuration={'episodeSteps': 720, 'seed': seed}, debug=False)
        env.run([module.agent, rival])
    cash = [int(f['money']) for f in env.steps[-1][0]['observation']['farms']]
    print(json.dumps(dict(payload=payload, seed=seed, cash=cash, valve=seen), ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('stage', choices=('build', 'probe'))
    parser.add_argument('--margins', default='-1000,-120,-60,-30,-15,15,30,60,120,1000')
    parser.add_argument('--payload', default='')
    parser.add_argument('--seed', type=int, default=11603)
    args = parser.parse_args()
    if args.stage == 'build':
        return build([int(m) for m in args.margins.split(',')])
    return probe(args.payload, args.seed)


if __name__ == '__main__':
    sys.exit(main())
