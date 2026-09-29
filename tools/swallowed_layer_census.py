"""Count how often the shipping byte swallows its own layer exceptions, on its own public seasons.

The shipped entry wraps ~80 layers, each guarded by `except Exception` that bumps a named counter
in a module-level report dict and then returns *something*. Two returns are very different:

* returning the parent's action costs that layer's own gain (possibly nothing);
* returning a whole-turn PASS zeroes the turn, and a zeroed turn is a priced unit: RESEARCH section
  4.52 measures |margin| over divergent turns at a median of 8.68 coins (quartiles 3.56-24.2, n=178).

Nothing in this repository had ever counted the fires. This does, on the byte's own recorded public
episodes, with zero engine games: it feeds the observations back through a freshly imported module
per episode (the layers keep their counters in module globals) and reads the counters afterwards.

Run::

    python tools/swallowed_layer_census.py --package ../dist/candidate-v9-3-36812d632b18.tar.gz \
        --expected-sha12 36812d632b18 --episodes ../replay/submissions/56662072/episodes \
        --out src/agent/experiments/results/swallowed_layer_error_census/census.json \
        --checkpoint src/agent/experiments/results/swallowed_layer_error_census/census_checkpoint.json

A linked worktree has no `dist/` or `replay/`, so pass the main checkout's absolute paths there.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import pathlib
import re
import sys
import tarfile
import time
import contextlib
import copy
import functools

# Names a swallowed handler returns that mean "the parent's action survived".
PARENT_ACTION_NAMES = {'action', 'actions', 'out', 'actual', 'result', 'raw', 'standard', 'plan'}
PASS_TOKEN = '"PASS"'
MIN_SEAT_AGREEMENT = 0.90
OUR_TEAM = 'OnlyFarms'
# Price of one divergent turn, measured in RESEARCH section 4.52 as |margin| over divergent turns
# across 178 of our own games. That section explicitly bars the 34-coin figure, which was measured
# between two seats of the same strategy, for pricing an added or removed command, so the usable
# prices are this distribution's median and third quartile.
TURN_PRICE_COINS = {'median': 8.68, 'q3': 24.2}
FUNDING_LINE_COINS = 700.0
# Ways to break one real observation so a guard must fire if the reader works at all.
MUTATIONS = (
    ('drop_market', lambda observation: observation.pop('market', None)),
    ('drop_private', lambda observation: observation.pop('private', None)),
    ('farms_none', lambda observation: observation.__setitem__('farms', None)),
)
ERROR_KEY_RE = re.compile(r'^(?:_?[a-z0-9]+_)?(?:[a-z]+_)*(?:errors?|fallbacks?|failures?)$', re.I)


def load_member(package: pathlib.Path, expected_sha12: str) -> str:
    """Return the shipped main.py text, refusing a package that is not the byte we mean."""
    with tarfile.open(package) as tar:
        names = [n for n in tar.getnames() if n.rsplit('/', 1)[-1] == 'main.py']
        if len(names) != 1:
            raise SystemExit('expected exactly one main.py in %s, found %r' % (package, names))
        blob = tar.extractfile(names[0]).read()
    digest = hashlib.sha256(blob).hexdigest()
    if digest[:12] != expected_sha12:
        raise SystemExit('package member is %s, not %s: refusing to census the wrong bytes'
                         % (digest[:12], expected_sha12))
    return blob.decode('utf-8')


def _counter_target(target: ast.expr) -> str | None:
    """The dotted name of a subscripted counter assignment, e.g. `_IMPL.chassis.diagnostics.k`."""
    if not isinstance(target, ast.Subscript) or not isinstance(target.slice, ast.Constant):
        return None
    key = target.slice.value
    if not isinstance(key, str) or not ERROR_KEY_RE.match(key):
        return None
    owner = target.value
    if isinstance(owner, ast.Name):
        return owner.id + '.' + key
    if isinstance(owner, ast.Attribute):
        return _dotted(owner) + '.' + key
    return None


def _dotted(node: ast.expr) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return '.'.join(reversed(parts))


def _handler_class(body: list[ast.stmt]) -> tuple[str, str | None, list[str]]:
    """Classify what a swallowed handler hands back, and every counter it bumped on the way."""
    counters = []
    returned = None
    for node in body:
        for sub in ast.walk(node):
            if isinstance(sub, (ast.AugAssign, ast.Assign)):
                targets = [sub.target] if isinstance(sub, ast.AugAssign) else sub.targets
                for target in targets:
                    name = _counter_target(target)
                    if name and name not in counters:
                        counters.append(name)
            if isinstance(sub, ast.Return) and returned is None:
                returned = sub.value
    if returned is None:
        return 'no_return_fallthrough', None, counters
    if isinstance(returned, ast.Name):
        return ('parent_action' if returned.id in PARENT_ACTION_NAMES else 'other_name'), \
            returned.id, counters
    text = ast.dump(returned)
    if PASS_TOKEN in json.dumps(text) or 'PASS' in text:
        return 'whole_turn_pass', None, counters
    if isinstance(returned, ast.Call):
        return 'call:' + (returned.func.id if isinstance(returned.func, ast.Name) else '?'), \
            None, counters
    return 'other', None, counters


def handler_layers(source: str) -> list[dict]:
    """Same scan as classify_handlers but attributed to the function that owns the try block."""
    tree = ast.parse(source)
    rows = []

    class Walker(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_FunctionDef(self, node):
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ExceptHandler(self, node):
            types = [] if node.type is None else (
                [node.type.id] if isinstance(node.type, ast.Name) else
                [getattr(t, 'id', '') for t in getattr(node.type, 'elts', [node.type])])
            if not types or any(t == 'Exception' for t in types):
                kind, returns, counters = _handler_class(node.body)
                rows.append({'function': self.stack[-1] if self.stack else '<module>',
                             'line': node.lineno, 'class': kind, 'returns': returns,
                             'counters': counters})
            self.generic_visit(node)

    Walker().visit(tree)
    return rows


@functools.lru_cache(maxsize=4)
def handlers_of(source: str) -> tuple[dict, ...]:
    """The static guard scan, memoised because every episode replays the same source."""
    return tuple(handler_layers(source))


def counters_of_class(handlers, kind: str) -> set[str]:
    """The counter names bumped by guards of one class, so a fire count can be read as that class."""
    return {name for row in handlers if row['class'] == kind for name in row['counters']}


def upper_bound_zeroed_turns_per_season(seasons: list[dict], names: set[str]) -> float:
    """Mean per season of the fires summed over the named counters.

    Summing distinct counters is the right shape for a ceiling and never an undercount: one counter
    shared by two guards (which the shipping byte does) is read once, while one guard bumping two
    counters is read twice. The artifact lists the sites that bump no counter at all, because those
    fires are invisible to this instrument and must not be read as zero.
    """
    if not seasons:
        return 0.0
    return sum(value for row in seasons for name, value in row['counters'].items()
               if name in names) / len(seasons)


def entry_callable(module):
    """The loader's rule, not the name `agent`: the last module-level callable."""
    callables = [(k, v) for k, v in vars(module).items() if callable(v)]
    if not callables:
        raise SystemExit('module exposes no callable entry')
    return callables[-1]


def load_module(source: str, name: str):
    module = type(sys)(name)
    module.__file__ = name + '.py'
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        exec(compile(source, name, 'exec'), module.__dict__)
    return module


def counter_state(module, named: set[str] | None = None) -> dict:
    """The byte's own tallies, by dotted name.

    Two sources, because the guards keep their reports in two shapes: every module-level dict holding
    an error-ish numeric key, plus each dotted counter the static scan saw a guard bump, which may
    live nested inside an object (`_IMPL.chassis.diagnostics`). A named counter that cannot be
    resolved is returned under `UNRESOLVED.` so it reads as unmeasured rather than as zero.
    """
    found = {}
    for name, value in vars(module).items():
        if name.startswith('__') or not isinstance(value, dict):
            continue
        for key, item in value.items():
            if isinstance(key, str) and isinstance(item, int) and ERROR_KEY_RE.match(key):
                found[name + '.' + key] = item
    for dotted in sorted(named or ()):
        if dotted in found:
            continue
        parts = dotted.split('.')
        holder, key = parts[:-1], parts[-1]
        obj = vars(module).get(holder[0])
        for attribute in holder[1:]:
            obj = getattr(obj, attribute, None)
        value = obj.get(key) if isinstance(obj, dict) else None
        if isinstance(value, int):
            found[dotted] = value
        else:
            found['UNRESOLVED.' + dotted] = 0
    return found


def pristine_counters(source: str, named: set[str] | None = None) -> dict:
    """What the byte reports before it has been fed a single turn: every counter must read zero."""
    return counter_state(load_module(source, 'census_pristine'), named)


def forced_fire_control(source: str, observation: dict, configuration: dict | None = None) -> dict:
    """One turn fed to a fresh import, proving the reader can see a fire.

    This is a *cold-start* probe: a fire here is not evidence about real seasons (a module missing
    its own earlier bookkeeping raises in places the continuous replay never does). It exists only so
    that a census reporting zero fires cannot be a reader that was never connected.
    """
    module = load_module(source, 'census_forced_fire')
    _, entry = entry_callable(module)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            entry(dict(observation), configuration)
    except Exception:
        pass  # an unprotected raise is itself the finding; the counters are what this returns
    return counter_state(module)


def season_observations(episode: dict, seat: int) -> list[dict]:
    """Every observation that seat was fed, each carrying the row number it was answering.

    The Kaggle episode writer records `step` on the first seat only, so seat 1 arrives without it
    and the shipping byte raises `KeyError: 'step'` on all 719 turns. The row number *is* the step
    the agent is answering, which is asserted against every seat that does record one.
    """
    rows = []
    for index, step in enumerate(episode['steps']):
        if not step or seat >= len(step) or not step[seat].get('observation'):
            continue
        observation = dict(step[seat]['observation'])
        recorded = observation.get('step')
        if recorded is not None and recorded != index:
            raise SystemExit('recorded step %r at row %d is not the row number: refusing to replay '
                             'a stream we cannot align' % (recorded, index))
        observation['step'] = index
        rows.append(observation)
    return rows


def our_seats(episode: dict, team: str) -> list[int]:
    """The seats played by our byte, read from the recorded team names.

    Agreement is the identity *proof*, never the selector: picking the seat that agrees best would
    quietly census the opponent when our own seat fails to reproduce.
    """
    names = (episode.get('info') or {}).get('TeamNames') or []
    return [index for index, name in enumerate(names) if name == team]


def replay(source: str, episode: dict, seat: int, tag: str, named: set[str] | None = None) -> dict:
    """Feed one seat's recorded observations through a freshly imported module and read its counters.

    The module is re-imported every episode because the layers keep their reports in module globals.
    The entry is the last module-level callable, which is the rule the Kaggle loader actually uses.
    The configuration is the recorded episode's own, so the census and the forced-fire control
    exercise the same code path rather than two different time budgets.
    """
    module = load_module(source, 'census_%s_s%d' % (tag, seat))
    entry_name, entry = entry_callable(module)
    configuration = episode.get('configuration')
    actions, escaped = [], []
    for observation in season_observations(episode, seat):
        observation = dict(observation)
        observation.setdefault('player', seat)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                actions.append(entry(observation, configuration))
        except Exception as exc:  # the byte's own shell should have caught this; count it if not
            actions.append(None)
            escaped.append(repr(exc)[:200])
    return {'entry': entry_name, 'actions': actions, 'counters': counter_state(module, named),
            'escaped': escaped}


ZERO_OUTPUT = {'farmer': ['PASS'], 'hands': [], 'market': []}


def count_zero_output(actions: list) -> int:
    """How many turns the action stream left every channel empty, ignoring the init row.

    Row 0 of a recorded episode is the placeholder the writer stores before the first turn, not a
    turn the byte played, and counting it makes every season look like it wasted one.
    """
    return sum(1 for action in actions[1:] if action == ZERO_OUTPUT)


def agreement(episode: dict, actions: list, seat: int) -> float:
    """How often the replay reproduced the recorded action for that seat.

    A Kaggle episode records at index i the action answering the observation at index i-1, so the
    offset is fixed here rather than guessed by the caller.
    """
    recorded = [s[seat].get('action') for s in episode['steps'] if s and seat < len(s)][1:]
    pairs = [(a, r) for a, r in zip(actions, recorded) if a is not None and r is not None]
    if not pairs:
        return 0.0
    same = sum(1 for a, r in pairs
               if json.dumps(a, sort_keys=True) == json.dumps(r, sort_keys=True))
    return same / len(pairs)


def census_episode(source: str, episode: dict, path: str, team: str = OUR_TEAM) -> dict:
    """Replay each seat our byte held, and keep only the seasons the replay reproduces.

    A season that disagrees is not dropped quietly: it is returned under `refused` with its measured
    agreement so a census can never report a clean mean over the seasons that happened to work.
    """
    named = {name for row in handlers_of(source) for name in row['counters']}
    accepted, refused = [], []
    for seat in our_seats(episode, team):
        run = replay(source, episode, seat, hashlib.sha1(path.encode()).hexdigest()[:8], named)
        rate = agreement(episode, run['actions'], seat)
        recorded = [step[seat].get('action') for step in episode['steps'] if step and seat < len(step)]
        row = {'episode': path, 'seat': seat, 'seat_agreement': round(rate, 4),
               'entry': run['entry'], 'steps': len(episode['steps']),
               'recorded_zero_output_turns': count_zero_output(recorded),
               'replayed_zero_output_turns': count_zero_output(run['actions']),
               'escaped_exceptions': len(run['escaped']), 'first_escaped': run['escaped'][:1],
               'counters': run['counters']}
        (accepted if rate >= MIN_SEAT_AGREEMENT else refused).append(row)
    return {'episode': path, 'accepted': accepted, 'refused': refused}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--package', type=pathlib.Path, required=True)
    parser.add_argument('--expected-sha12', required=True)
    parser.add_argument('--episodes', type=pathlib.Path, required=True)
    parser.add_argument('--team', default='OnlyFarms',
                        help='the team name recorded in info.TeamNames that marks our seat')
    parser.add_argument('--out', type=pathlib.Path, required=True)
    parser.add_argument('--limit', type=int, default=0, help='stop after N episodes (dry run)')
    parser.add_argument('--max-seconds', type=float, default=1500.0)
    parser.add_argument('--checkpoint', type=pathlib.Path, default=None)
    parser.add_argument('--self-check', action='store_true')
    args = parser.parse_args()

    source = load_member(args.package, args.expected_sha12)
    handlers = list(handlers_of(source))
    tally = {}
    for row in handlers:
        tally[row['class']] = tally.get(row['class'], 0) + 1

    if args.self_check:
        # A dead instrument must not be able to report "no fires": prove the scan found the guards.
        if not handlers:
            raise SystemExit('SELF-CHECK FAILED: no except-Exception handlers parsed')
        print(json.dumps({'exception_handlers': len(handlers), 'by_class': tally}, ensure_ascii=False))
        return 0

    done = {}
    if args.checkpoint and args.checkpoint.is_file():
        done = json.loads(args.checkpoint.read_text(encoding='utf-8'))
    episodes = sorted(args.episodes.glob('*.json'))
    started = time.time()
    seasons = [row for value in done.values() for row in value['accepted']]
    refused = [row for value in done.values() for row in value['refused']]

    for path in episodes:
        if path.name in done:
            continue
        if time.time() - started > args.max_seconds:
            break
        episode = json.loads(path.read_text(encoding='utf-8', errors='replace'))
        if not episode.get('steps') or not episode.get('statuses'):
            continue
        value = census_episode(source, episode, path.name, args.team)
        done[path.name] = value
        seasons.extend(value['accepted'])
        refused.extend(value['refused'])
        if args.checkpoint:
            args.checkpoint.write_text(json.dumps(done), encoding='utf-8')
        print('%s seats=%s agree=%s escaped=%d counter_dicts=%d' %
              (path.name, [r['seat'] for r in value['accepted']],
               [r['seat_agreement'] for r in value['accepted']],
               sum(r['escaped_exceptions'] for r in value['accepted']),
               len({k for r in value['accepted'] for k in r['counters']})), flush=True)
        if args.limit and len(seasons) >= args.limit:
            break

    per_season = {}
    for row in seasons:
        for name, value in row['counters'].items():
            per_season.setdefault(name, []).append(value)
    summary = {name: {'seasons_seen': len(vals), 'seasons_fired': sum(1 for v in vals if v),
                      'total_fires': sum(vals), 'mean_per_season': round(sum(vals) / len(vals), 3),
                      'max_in_one_season': max(vals)}
               for name, vals in per_season.items()}
    zero_bound = upper_bound_zeroed_turns_per_season(
        seasons, counters_of_class(handlers, 'whole_turn_pass'))
    recorded_zero = [row['recorded_zero_output_turns'] for row in seasons]
    replay_zero = [row['replayed_zero_output_turns'] for row in seasons]
    zero_output = {
        'seasons': len(seasons),
        'mean_per_season_recorded': round(sum(recorded_zero) / len(recorded_zero), 4) if seasons else None,
        'max_in_one_season_recorded': max(recorded_zero) if recorded_zero else None,
        'seasons_with_any_recorded': sum(1 for v in recorded_zero if v),
        'mean_per_season_replayed': round(sum(replay_zero) / len(replay_zero), 4) if seasons else None,
    }
    named_counters = {name for row in handlers for name in row['counters']}
    pristine = pristine_counters(source, named_counters)
    control = {}
    if seasons:
        sample = next(iter(seasons))
        observation = json.loads((args.episodes / sample['episode']).read_text(
            encoding='utf-8', errors='replace'))
        fed = season_observations(observation, sample['seat'])[300]
        configuration = observation.get('configuration')
        control = {'episode': sample['episode'], 'seat': sample['seat'], 'row': 300,
                   'intact': forced_fire_control(source, fed, configuration),
                   'broken': {label: forced_fire_control(source, mutate(copy.deepcopy(fed)),
                                                          configuration)
                              for label, mutate in MUTATIONS}}
    fires = dict(control.get('broken') or {})
    fires['intact'] = control.get('intact') or {}
    reader_controls = {
        'counters_read_before_any_turn': len(pristine),
        'nonzero_before_any_turn': sorted(name for name, value in pristine.items() if value),
        'cold_start_forced_fires': {label: sorted(name for name, value in counters.items() if value)
                                    for label, counters in sorted(fires.items())},
        'cold_start_probe_episode': control.get('episode'),
        'cold_start_probe_row': control.get('row'),
        'cold_start_caveat': 'a fire in a single-turn cold start only proves the reader works; the '
                             'census protocol is continuous play from the season start',
    }
    report = {'kind': 'swallowed_layer_census', 'g0_reader_controls': reader_controls,
              'captured_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'source': 'python tools/swallowed_layer_census.py ' + ' '.join(sys.argv[1:]),
              'package': str(args.package), 'sha12': args.expected_sha12, 'team': args.team,
              'episodes_dir': str(args.episodes), 'episodes_done': len(done),
              'seasons_censused': len(seasons), 'seasons_refused': len(refused),
              'min_seat_agreement': MIN_SEAT_AGREEMENT,
              'agreement_median': round(sorted(r['seat_agreement'] for r in seasons)[len(seasons) // 2], 4)
              if seasons else None,
              'refused_rows': refused,
              'zero_output_turns': zero_output,
              'whole_turn_pass_upper_bound_turns_per_season': round(zero_bound, 3),
              'whole_turn_pass_upper_bound_coins_per_season':
                  {label: round(zero_bound * price, 1) for label, price in TURN_PRICE_COINS.items()},
              'turns_per_season_to_reach_funding_line':
                  {label: round(FUNDING_LINE_COINS / price, 1) for label, price in TURN_PRICE_COINS.items()},
              'turn_price_source': 'RESEARCH section 4.52, |margin| over divergent turns, n=178 games',
              'upper_bound_zeroed_turns_per_season_by_class': {kind: round(
                  upper_bound_zeroed_turns_per_season(seasons, counters_of_class(handlers, kind)), 3)
                  for kind in sorted({row['class'] for row in handlers})},
              'whole_turn_pass_sites_without_a_counter':
                  [row for row in handlers if row['class'] == 'whole_turn_pass' and not row['counters']],
              'exception_handler_static': {'total': len(handlers), 'by_class': tally,
                                          'whole_turn_pass_sites':
                                              [h for h in handlers if h['class'] == 'whole_turn_pass']},
              'seasons': seasons,
              'per_counter': dict(sorted(summary.items(), key=lambda kv: -kv[1]['total_fires'])),
              'note': 'counts are the byte reporting on itself; whole_turn_pass sites are the ones a '
                      'zeroed turn can be priced at'}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'episodes_done': len(done), 'seasons_censused': len(seasons),
                      'seasons_refused': len(refused), 'handler_classes': tally},
                     ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
