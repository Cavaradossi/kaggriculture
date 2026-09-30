"""Append an entry guard that wraps the whole policy call, so a partial observation cannot lose a game.

Read at 2026-09-30T00:48Z, the incumbent archive `candidate-v9-3-36812d632b18.tar.gz` raises instead of
returning an action when the observation is not what its policy expects (`{}` and `{"step": 0}` raise
`KeyError: 'player'` inside the delegated policy; a non-dict observation raises `AttributeError` at the
first line of the entry). The layer's own `try` only wraps the logic it adds, not the delegation, and the
already-submitted "guarded" build has the same five failures because its action validation runs *after*
the policy call, so a raise before it never reaches the guard. AGENTS.md rule 3 requires a schema-valid
safe fallback on unexpected input, which means the guard has to be the *outermost* call.

This tool appends that outermost guard to a single-member `main.py` submission archive and rebinds the
exported name. On well-formed observations the guard is transparent (it returns exactly what the parent
returned), which is the stop condition of the card: if it were not transparent it would be a strategy
change, not a safety change.

    python tools/entry_guard_wrapper.py build --from <incumbent.tar.gz> --out <candidate.tar.gz>
    python tools/entry_guard_wrapper.py verify --archive <candidate.tar.gz> --out <probe.json>

Read-only with respect to Git and the ladder cache; nothing is uploaded.
"""
from __future__ import annotations

import argparse
import ast
import gzip
import hashlib
import importlib.util
import io
import json
import pathlib
import sys
import tarfile
import tempfile
from datetime import datetime, timezone

GUARD_MARKER = '# --- appended entry guard (tools/entry_guard_wrapper.py) ---'

GUARD_TEMPLATE = '''

{marker}
_GUARDED_ENTRY = {entry}


def _guard_hands_count(observation):
    """Size the fallback from the observation without assuming any particular container type."""
    count = 0
    try:
        player = observation.get("id", 0) if hasattr(observation, "get") else getattr(observation, "id", 0)
        farms = observation.get("farms") if hasattr(observation, "get") else getattr(observation, "farms", None)
        if isinstance(farms, (list, tuple)) and 0 <= int(player or 0) < len(farms):
            farm = farms[int(player or 0)]
            hands = farm.get("hands") if isinstance(farm, dict) else getattr(farm, "hands", None)
            if isinstance(hands, (list, tuple)):
                count = len(hands)
    except Exception:
        count = 0
    return count


def _guard_fallback(observation):
    return {{"farmer": ["PASS"], "hands": [["PASS"] for _ in range(_guard_hands_count(observation))],
            "market": []}}


def entry_guarded_agent(observation, configuration=None):
    try:
        return _GUARDED_ENTRY(observation, configuration)
    except Exception:
        return _guard_fallback(observation)


kaggle_agent = entry_guarded_agent
'''


def last_top_level_function(text):
    """The incumbent binds its entry as a module-level alias, so wrap the last real definition."""
    tree = ast.parse(text)
    names = [node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not names:
        raise SystemExit('the handed main.py defines no top-level function to guard')
    return names[-1]


def guard_source(text, entry=None):
    entry = entry or last_top_level_function(text)
    added = GUARD_TEMPLATE.format(marker=GUARD_MARKER, entry=entry)
    return text.rstrip('\n') + '\n' + added.lstrip('\n'), entry


def build_entry(parent_path, out_path):
    """Write the guarded main.py next to the name the archive will use; plain text, no container."""
    text = pathlib.Path(parent_path).read_text(encoding='utf-8')
    guarded, _ = guard_source(text)
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(guarded.encode('utf-8'))
    return out_path


def package_archive(main_py, out_path):
    """Deterministic single-member tar.gz: same main.py bytes always give the same archive bytes."""
    body = pathlib.Path(main_py).read_bytes()
    info = tarfile.TarInfo('main.py')
    info.size = len(body)
    info.mode = 0o644
    info.mtime = 0
    info.uid = info.gid = 0
    info.uname = info.gname = ''
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w') as tar:
        tar.addfile(info, io.BytesIO(body))
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(gzip.compress(raw.getvalue(), compresslevel=9, mtime=0))
    return out_path


def main_archive(path):
    with tarfile.open(path) as tar:
        members = [m for m in tar.getmembers() if m.name.endswith('main.py')]
        if len(members) != 1:
            raise SystemExit('expected exactly one main.py in %s, found %d'
                             % (path, len(members)))
        return tar.extractfile(members[0]).read().decode('utf-8')


PROBES = ('empty_dict', 'step_zero', 'no_step', 'struct_without_get', 'none')


def bound_entry(module):
    """The platform binds the module's last callable, and that name differs across our lineages."""
    values = [value for value in vars(module).values()
              if callable(value) and getattr(value, '__module__', None) == module.__name__]
    if not values:
        raise SystemExit('%s exposes no callable defined in itself' % module.__name__)
    return values[-1]


def probe_module(module):
    class Struct:
        def __init__(self, values):
            self.__dict__.update(values)

    entry = bound_entry(module)
    observations = {'empty_dict': {}, 'step_zero': {'step': 0},
                    'no_step': {'day': 3, 'hour': 5, 'coins': 1000},
                    'struct_without_get': Struct({'step': 10}), 'none': None}
    results = {}
    for name, observation in observations.items():
        try:
            action = entry(observation, {'stepTimeout': 2, 'actTimeout': 1})
            legal = (isinstance(action, dict) and action.get('farmer') == ['PASS']
                     and isinstance(action.get('hands'), list) and isinstance(action.get('market'), list))
            results[name] = {'raised': None, 'returned': repr(action)[:120], 'legal_fallback': legal}
        except BaseException as error:
            results[name] = {'raised': type(error).__name__, 'returned': None,
                             'legal_fallback': False, 'detail': str(error)[:120]}
    return results


def load_main(directory, name):
    spec = importlib.util.spec_from_file_location(name, str(pathlib.Path(directory) / 'main.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def command_verify(args):
    with tempfile.TemporaryDirectory() as work:
        with tarfile.open(args.archive) as tar:
            tar.extractall(work)
        module = load_main(work, 'verify_candidate')
        probes = probe_module(module)
    resolved = bound_entry(module)
    report = {'kind': 'entry_guard_probe_matrix',
              'captured_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'source': ' '.join(sys.argv),
              'archive': str(args.archive).replace('\\', '/'),
              'archive_sha256': hashlib.sha256(pathlib.Path(args.archive).read_bytes()).hexdigest(),
              'bound_entry_name': getattr(resolved, '__name__', None),
              'bound_entry_is_the_guard': resolved is getattr(module, 'entry_guarded_agent', None),
              'probes': probes,
              'all_legal': all(probes[name]['legal_fallback'] for name in PROBES)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes((json.dumps(report, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print(json.dumps({'all_legal': report['all_legal'],
                      'bound_entry_is_the_guard': report['bound_entry_is_the_guard'],
                      'raised': {name: probes[name]['raised'] for name in PROBES}}, ensure_ascii=False))
    return 0 if report['all_legal'] else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    build = sub.add_parser('build')
    build.add_argument('--from', dest='source', type=pathlib.Path, required=True)
    build.add_argument('--out', type=pathlib.Path, required=True)
    verify = sub.add_parser('verify')
    verify.add_argument('--archive', type=pathlib.Path, required=True)
    verify.add_argument('--out', type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    if args.command == 'build':
        text = main_archive(args.source)
        with tempfile.TemporaryDirectory() as work:
            parent = pathlib.Path(work) / 'parent_main.py'
            parent.write_text(text, encoding='utf-8')
            entry = build_entry(parent, pathlib.Path(work) / 'main.py')
            out = package_archive(entry, pathlib.Path(args.out))
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        print(json.dumps({'built': str(out).replace('\\', '/'), 'sha256': digest,
                          'bytes': out.stat().st_size,
                          'guarded_entry': last_top_level_function(text)}, ensure_ascii=False))
        return 0
    return command_verify(args)


if __name__ == '__main__':
    raise SystemExit(main())
