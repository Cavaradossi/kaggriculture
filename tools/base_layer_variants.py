"""Turn on behaviour layers the base package ships switched off, and prove they actually act.

The base `haideptry/the-shepherds-ledger-herd-safe-sovereign@80b97ae30c0f` builds its own agent with
`DEFAULT_SETTINGS` (all nine layers True at `:263`) and then overrides six of them to False on one
line at `:951`. Section 4.19 priced two of those six and closed them with numbers. This tool measures
the remaining three that can fire at all, because each answers a constraint this repository has
already measured as binding: `room_guard` caps the shed at hour 23 against the shared 100-slot
warehouse, `clamp_sells` clamps a SELL to projected stock against the cancelled-order tail, and
`budget_guard` funds purchases per 72-step block. `front_run` is not built here: its call site is
`if cfg["front_run"] and self.opponent_plan:` and the shipped factory passes no opponent plan, so the
flag is inert by construction.

    python tools/base_layer_variants.py build --flags room_guard,clamp_sells,budget_guard,all
    python tools/base_layer_variants.py probe --payload <sha12,...> --seeds 11539,11540

Both stages refuse to touch a byte outside the one settings line, and the probe reports the number of
turns where the layer changed the action it was handed, so an inert layer never reaches a gate.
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
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAYLOADS = pathlib.Path(os.environ.get('KAG_OSS_LADDER_ROOT', 'D:/project/kaggriculture')) / '.research/oss_reproduce_20260921/payloads'
BASE = PAYLOADS / '80b97ae30c0f.py'
MANIFEST = ROOT / 'src/agent/experiments/results/base-shipped-layers-off/variants.json'
LAYERS = ('room_guard', 'clamp_sells', 'budget_guard')
SETTINGS_RE = re.compile(r"^_SETTINGS=(\{.*\})$", re.M)


def patched(source, flags):
    """Return the base source with the named layers flipped True, touching only the settings line."""
    lines = source.splitlines(keepends=True)
    index = [i for i, l in enumerate(lines) if SETTINGS_RE.match(l.rstrip('\n'))]
    if len(index) != 1:
        raise SystemExit('expected exactly one settings line, found %d; refusing to build' % len(index))
    position = index[0]
    settings = SETTINGS_RE.match(lines[position].rstrip('\n')).group(1)
    flipped = settings
    for flag in flags:
        for quote in ("'", '"'):
            off = '%s%s%s: False' % (quote, flag, quote)
            if off in flipped:
                flipped = flipped.replace(off, "%s%s%s: True" % (quote, flag, quote), 1)
                break
        else:
            raise SystemExit('%s is not shipped False; refusing to build' % flag)
    if flipped == settings:
        raise SystemExit('no flag was flipped; refusing to build')
    if sum(("'%s': False" % x) in flipped for x in flags):
        raise SystemExit('a requested layer is still False; refusing to build')
    new_lines = list(lines)
    new_lines[position] = lines[position].replace(settings, flipped, 1)
    if sum(1 for a, b in zip(lines, new_lines) if a != b) != 1:
        raise SystemExit('more than one line changed; refusing to build')
    out = ''.join(new_lines)
    if out.count('_SETTINGS=') != 1:
        raise SystemExit('the settings line is not unique; refusing to build')
    return out


def build(flags):
    source = BASE.read_text(encoding='utf-8')
    made = []
    for name, selected in variants(flags):
        out = patched(source, selected)
        blob = out.encode('utf-8')
        stem = hashlib.sha256(blob).hexdigest()[:12]
        path = PAYLOADS / (stem + '.py')
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()[:12] != stem:
            raise SystemExit('staged name collides with different bytes at %s' % path)
        path.write_bytes(blob)
        if path.stem != hashlib.sha256(path.read_bytes()).hexdigest()[:12]:
            raise SystemExit('staged name does not equal content hash')
        made.append(dict(variant=name, layers=list(selected), payload=stem, path=str(path),
                         bytes=len(blob), delta_bytes=len(blob) - len(source.encode('utf-8'))))
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(
        kind='base_layer_variants',
        captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source='python tools/base_layer_variants.py build --flags ' + ','.join(flags),
        base=dict(payload='80b97ae30c0f', path=str(BASE)),
        inert_by_construction=dict(front_run="call site is `if cfg['front_run'] and self.opponent_plan` "
                                            "and the shipped factory passes no opponent plan"),
        variants=made), ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(dict(count=len(made), payloads=[m['payload'] for m in made]), ensure_ascii=False))
    return 0


def variants(flags):
    for entry in flags:
        if entry == 'all':
            yield 'all-three', list(LAYERS)
        elif entry in LAYERS:
            yield entry, [entry]
        else:
            raise SystemExit('unknown layer %r; known: %s' % (entry, ','.join(LAYERS)))


def probe(payload, seeds):
    """Count turns where the layer actually rewrote the action it was handed."""
    os.environ.setdefault('PYTHONHASHSEED', '0')
    sys.path.insert(0, str(ROOT))
    from tools import oss_ladder
    from kaggle_environments import make
    hits = {layer: {'calls': 0, 'changed_turns': 0, 'sell_items_touched': 0, 'quantity_touched': 0,
                    'farmer_changed_turns': 0, 'hands_changed_turns': 0, 'buys_touched': 0}
            for layer in LAYERS}

    results = []
    for seed in seeds:
        module = oss_ladder.load(PAYLOADS / (payload + '.py'), 'probe_%s_%d' % (payload, seed))
        chassis = module.Chassis
        for layer in LAYERS:
            attribute = '_' + layer
            stored = vars(chassis).get(attribute)
            if stored is None:
                raise SystemExit('%s is not defined on the chassis; refusing to probe' % attribute)
            underlying = stored.__func__ if isinstance(stored, staticmethod) else stored

            def make_wrapper(underlying_function, name):
                def wrapper(*args, **kwargs):
                    target = args[1] if len(args) > 1 else kwargs.get('action')
                    if not isinstance(target, dict):
                        return underlying_function(*args, **kwargs)
                    # These layers edit the action in place and return None, so the only honest
                    # comparison is the object before the call against the same object after it.
                    # Comparing the return value instead reported three called layers as inert.
                    before = copy.deepcopy(target)
                    underlying_function(*args, **kwargs)
                    record = hits[name]
                    record['calls'] += 1
                    if target == before:
                        return None
                    record['changed_turns'] += 1
                    for channel, counter in (('farmer', 'farmer_changed_turns'), ('hands', 'hands_changed_turns')):
                        if target.get(channel) != before.get(channel):
                            record[counter] += 1
                    sells = lambda action: sorted((o[1], o[2]) for o in (action.get('market') or [])
                                                  if o and o[0] == 'SELL')
                    buys = lambda action: sorted((o[1], o[2]) for o in (action.get('market') or [])
                                                 if o and o[0] != 'SELL')
                    if sells(target) != sells(before):
                        record['sell_items_touched'] += 1
                        record['quantity_touched'] += sum(abs(x[1] - y[1]) for x, y in
                                                          zip(sells(target), sells(before)))
                    if buys(target) != buys(before):
                        record['buys_touched'] += 1
                    return None
                return wrapper

            wrapped = make_wrapper(underlying, layer)
            setattr(chassis, attribute, staticmethod(wrapped) if isinstance(stored, staticmethod) else wrapped)
        opponent = oss_ladder.load(BASE, 'opp_%d' % seed).agent
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make('kaggriculture', configuration={'episodeSteps': 720, 'seed': seed}, debug=False)
            env.run([module.agent, opponent])
        cash = [f['money'] for f in env.steps[-1][0]['observation']['farms']]
        results.append(dict(seed=seed, cash=[int(c) for c in cash],
                            statuses=[s['status'] for s in env.state]))
        sys.modules.pop('probe_%s_%d' % (payload, seed), None)
        sys.modules.pop('opp_%d' % seed, None)
    print(json.dumps(dict(payload=payload, layers=hits, episodes=results), ensure_ascii=False, indent=1))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('stage', choices=('build', 'probe'))
    parser.add_argument('--flags', default='room_guard,clamp_sells,budget_guard,all')
    parser.add_argument('--payload', default='')
    parser.add_argument('--seeds', default='11539,11540')
    args = parser.parse_args()
    if args.stage == 'build':
        return build(args.flags.split(','))
    return probe(args.payload, [int(s) for s in args.seeds.split(',')])


if __name__ == '__main__':
    sys.exit(main())
