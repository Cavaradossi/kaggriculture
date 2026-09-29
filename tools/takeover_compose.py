"""Compose whole-package late-season takeovers from the shipped in-slot template.

The template is `d84bb60b0547.py`, the package that already occupies a slot: two packages
embedded as zlib+base64 blobs, each exec'd into its own module namespace, dispatch by
`step >= _TAKEOVER_STEP`, telemetry counters for which half actually acted, and a
schema-valid pass if both halves fail. Reusing it means the composite inherits the one
takeover implementation that has already been packaged, guard-checked and run online.

    python tools/takeover_compose.py build --carriers 80b97ae30c0f --donors 98df1455ad92,20fe549dd457 --steps 384,480
    python tools/takeover_compose.py probe --payload <sha12> --seed 9700
"""
from __future__ import annotations

import argparse
import os
import base64
import datetime
import hashlib
import zlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAYLOADS = pathlib.Path(os.environ.get('KAG_OSS_LADDER_ROOT', r'D:/project/kaggriculture')) / '.research/oss_reproduce_20260921/payloads'
TEMPLATE = PAYLOADS / 'd84bb60b0547.py'
MANIFEST = ROOT / 'src/agent/experiments/results/base-ridge-head-gate/takeover_composites.json'

STEP_RE = re.compile(r'^_TAKEOVER_STEP = \d+$', re.M)
BLOB_RE = re.compile(r'^_(CHASSIS|DONOR)_BYTES = _zlib\.decompress\(_base64\.b64decode\(.*\)\)$', re.M)


def encode(name: str, path: pathlib.Path) -> str:
    # Concatenation, not % or f-string: a base64 blob can contain percent signs.
    blob = base64.b64encode(zlib.compress(path.read_bytes(), 9)).decode('ascii')
    return '_' + name + '_BYTES = _zlib.decompress(_base64.b64decode(' + repr(blob) + '))'


def build(carriers, donors, steps, manifest=MANIFEST):
    template = TEMPLATE.read_text(encoding='utf-8')
    if not STEP_RE.search(template) or len(BLOB_RE.findall(template)) != 2:
        raise SystemExit('template shape changed: refusing to patch blindly')
    made = []
    for carrier in carriers:
        for donor in donors:
            if carrier == donor:
                continue
            for step in steps:
                source = STEP_RE.sub('_TAKEOVER_STEP = %d' % step, template)
                blobs = iter([('CHASSIS', carrier), ('DONOR', donor)])
                def substitute(match):
                    name, sha = next(blobs)
                    path = PAYLOADS / (sha + '.py')
                    if not path.is_file():
                        raise SystemExit('payload missing: %s' % path)
                    return encode(name, path)
                source = BLOB_RE.sub(substitute, source)
                blob = source.encode('utf-8')
                stem = hashlib.sha256(blob).hexdigest()[:12]
                out = PAYLOADS / (stem + '.py')
                if out.exists() and hashlib.sha256(out.read_bytes()).hexdigest()[:12] != stem:
                    raise SystemExit('staged name collides with different bytes at %s' % out)
                out.write_bytes(blob)
                if out.stem != hashlib.sha256(out.read_bytes()).hexdigest()[:12]:
                    raise SystemExit('staged name does not equal content hash')
                made.append(dict(payload=stem, carrier=carrier, donor=donor, takeover_step=step,
                                 path=str(out), bytes=len(blob),
                                 source_package=stem in {p.stem for p in PAYLOADS.glob('*.py')}))
    manifest.parent.mkdir(parents=True, exist_ok=True)
    report = dict(kind='takeover_composites',
                  captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  source='python tools/takeover_compose.py build ' + ' '.join(sys.argv[2:]),
                  template=dict(payload='d84bb60b0547', path=str(TEMPLATE),
                                sha256_12=hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()[:12]),
                  composites=made)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(dict(count=len(made), payloads=[m['payload'] for m in made],
                          template_hash_ok=report['template']['sha256_12'] == 'd84bb60b0547'),
                     ensure_ascii=False))
    return 0


def write_probe_report(results, out):
    """Write the probe document to a file, because `kaggle_environments` prints its open_spiel
    warning on **stdout**: `probe > evidence.json` yields a file that starts with a warning line
    and cannot be parsed.
    """
    path = pathlib.Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return path


def probe(payloads, seeds, opponent, out=None):
    """Real episodes, read back from inside the composite: which half acted, from which step.

    Runs through the same in-process loader the ladder uses, so a composite that acts here is a
    composite the gate will actually exercise. Load errors and silent fallbacks both show up here
    rather than as a pair of identical agents in the gate's numbers.
    """
    os.environ.setdefault('PYTHONHASHSEED', '0')
    sys.path.insert(0, str(ROOT))
    from tools import oss_ladder
    from kaggle_environments import make

    results = []
    for payload in payloads:
        for seed in seeds:
            names = [f'probe{seed}a', f'probe{seed}b']
            telemetry, first_donor_step, acted = {}, [], []
            try:
                module_a = oss_ladder.load(PAYLOADS / (payload + '.py'), names[0])
                module_b = oss_ladder.load(PAYLOADS / (opponent + '.py'), names[1])
                inner = module_a.agent

                def composite(observation, configuration=None):
                    before = telemetry.get('donor_turns', 0)
                    action = inner(observation, configuration)
                    if telemetry.get('donor_turns', 0) > before:
                        first_donor_step.append(int(observation.get('step', -1)))
                    acted.append(action)
                    return action

                telemetry = inner.telemetry
                # Zero the turn counters only: a load error recorded during exec must survive into the report.
                for key in list(telemetry):
                    if isinstance(telemetry[key], int):
                        telemetry[key] = 0
                env = make('kaggriculture', configuration={'episodeSteps': 720, 'seed': seed}, debug=False)
                import contextlib
                import io
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    env.run([composite, module_b.agent])
                farms = env.steps[-1][0]['observation']['farms']
                results.append(dict(payload=payload, opponent=opponent, seed=seed,
                                    turns=len(acted), cash=[int(f['money']) for f in farms],
                                    statuses=[s['status'] for s in env.state],
                                    takeover_step=first_donor_step[0] if first_donor_step else None,
                                    donor_turns=telemetry['donor_turns'],
                                    chassis_turns=telemetry['chassis_turns'],
                                    fallback_turns=telemetry['fallback_turns'],
                                    chassis_load_error=telemetry['chassis_load_error'],
                                    donor_load_error=telemetry['donor_load_error']))
            except Exception as exc:
                results.append(dict(payload=payload, opponent=opponent, seed=seed, error=repr(exc)[:200]))
            finally:
                for name in names:
                    sys.modules.pop(name, None)
    if out:
        write_probe_report(results, out)
    print(json.dumps(dict(rows=len(results),
                          errors=sum(1 for r in results if 'error' in r),
                          written=str(out) if out else None), ensure_ascii=False))
    return 0


def resolve(name):
    return PAYLOADS / (name + '.py')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('stage', choices=('build', 'probe'))
    parser.add_argument('--carriers', default='80b97ae30c0f')
    parser.add_argument('--donors', default='98df1455ad92,20fe549dd457')
    parser.add_argument('--steps', default='384,480')
    parser.add_argument('--payload', default='', help='probe: comma list of staged sha12')
    parser.add_argument('--seeds', default='9700')
    parser.add_argument('--opponent', default='80b97ae30c0f')
    parser.add_argument('--manifest', default=str(MANIFEST),
                        help='build: where to write the composite manifest; defaults to the first brief it was written for')
    parser.add_argument('--out', default='',
                        help='probe: file to write the report to; required for citable evidence, '
                             'because the engine prints its open_spiel warning on stdout')
    args = parser.parse_args()
    if args.stage == 'build':
        return build(args.carriers.split(','), args.donors.split(','), [int(v) for v in args.steps.split(',')],
                     pathlib.Path(args.manifest))
    return probe(args.payload.split(','), [int(v) for v in args.seeds.split(',')], args.opponent, args.out)


if __name__ == '__main__':
    sys.exit(main())
