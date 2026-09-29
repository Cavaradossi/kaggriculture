"""Frozen G0 and examiner-specific improvement gates for town-demand-model."""
from __future__ import annotations
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.town_demand_probe import RESULT, provenance, write, cells_for
from tools.oss_ladder import cluster_margins
from tools.winrate_gate import seed_cluster_summary, cvar10


def errors(row):
    telemetry = row.get('telemetry', {})
    layers = telemetry.get('layers', {'exported': telemetry})
    return {f'{layer}.{key}': value for layer, values in layers.items()
            if isinstance(values, dict) for key, value in values.items()
            if 'error' in key and isinstance(value, (int, float)) and value}


def validate(rows):
    return all(not r.get('error') and not r.get('bad') and r.get('steps') == 720
               and r.get('cash_identity_residual') == [0, 0] and not errors(r)
               and r.get('entry', {}).get(r['left']) == 'ig_agent'
               and r.get('entry', {}).get(r['right']) ==
                   ('_e363_agent' if r['right'] == 'v53' else 'agent') for r in rows)


def g0(rows):
    index = {(r['left'], r['seed'], r['seat'], r['repeat']): r for r in rows}
    seed = 260929500
    parity = []
    for seat in (0, 1):
        for name in ('parent', 'candidate'):
            original = index[name, seed, seat, 0]
            first = index[name + '_audit', seed, seat, 0]
            repeat = index[name + '_audit', seed, seat, 1]
            parity.append({'arm': name, 'seat': seat,
                           'exact': all(original[k] == first[k] == repeat[k]
                                        for k in ('cash', 'states_sha256', 'actions_sha256'))})
    contrasts = []
    for seat in (0, 1):
        p = index['parent_audit', seed, seat, 0]
        c = index['candidate_audit', seed, seat, 0]
        contrasts.append(dict(seed=seed, seat=seat,
            final_actions_changed=c['actions_sha256'] != p['actions_sha256'],
            margin_delta=(c['cash'][seat] - c['cash'][1 - seat]) -
                         (p['cash'][seat] - p['cash'][1 - seat]),
            parent_probe=p['telemetry']['demand_probe'],
            candidate_probe=c['telemetry']['demand_probe'],
            parent_errors=errors(p), candidate_errors=errors(c)))
    correctness = len(rows) == 12 and validate(rows) and all(p['exact'] for p in parity)
    reachability = (any(c['final_actions_changed'] for c in contrasts)
                    and any(c['parent_probe']['consumption_mismatch_turns'] > 0 for c in contrasts)
                    and all(c['candidate_probe']['consumption_mismatch_turns'] == 0 for c in contrasts))
    return {**provenance('town-demand-model-g0'), 'pass': bool(correctness and reachability),
            'correctness_pass': bool(correctness), 'reachability_pass': bool(reachability),
            'games': len(rows), 'off_instrumentation_and_reload_parity': parity,
            'contrasts': contrasts, 'scope': 'correctness/reachability only; no effect inference'}


def panel(rows):
    edges = []
    for opponent in ('v53', 'valve'):
        arms = {name: [r for r in rows if r['left'] == name and r['right'] == opponent]
                for name in ('parent', 'candidate')}
        margins = {name: cluster_margins(values, name, opponent) for name, values in arms.items()}
        seeds = sorted(margins['parent'].keys() & margins['candidate'].keys())
        delta = [margins['candidate'][seed] - margins['parent'][seed] for seed in seeds]
        median = statistics.median(delta) if delta else None
        sd = statistics.stdev(delta) if len(delta) > 1 else None
        se = sd / math.sqrt(len(delta)) if sd is not None else None
        outcomes = {}
        for name, values in arms.items():
            games = [(r['seed'], r['cash'][r['seat']], r['cash'][1 - r['seat']], 'DONE')
                     for r in values if 'cash' in r]
            out = seed_cluster_summary(games)
            out.pop('rows')
            out['game_wdl'] = {key: sum((a > b if key == 'W' else a == b if key == 'D' else a < b)
                                      for seed, a, b, status in games) for key in ('W', 'D', 'L')}
            outcomes[name] = out
        paired = {(r['left'], r['seed'], r['seat']): r for values in arms.values() for r in values}
        flips = {'better': 0, 'same': 0, 'worse': 0}
        for seed in seeds:
            for seat in (0, 1):
                scores = []
                for name in ('parent', 'candidate'):
                    r = paired[name, seed, seat]
                    margin = r['cash'][seat] - r['cash'][1 - seat]
                    scores.append(1 if margin > 0 else .5 if margin == 0 else 0)
                flips['better' if scores[1] > scores[0] else 'worse' if scores[1] < scores[0] else 'same'] += 1
        edges.append(dict(opponent=opponent, clusters=len(delta), median=median, sd=sd, se=se,
            cvar10=cvar10(delta) if delta else None, positive=sum(d > 0 for d in delta),
            negative=sum(d < 0 for d in delta), deltas=dict(zip(seeds, delta)),
            outcomes=outcomes, outcome_changes=flips,
            pass_gate=len(delta) == 64 and median > 700 and median > 500 and median > 2 * se))
    saturated = all(e['outcomes']['candidate']['game_wdl']['L'] == 0 for e in edges)
    valid = validate(rows)
    return {**provenance('town-demand-model-panel'), 'games': len(rows), 'valid': valid,
            'saturated_no_resolution': saturated,
            'pass': len(rows) == 512 and valid and not saturated and all(e['pass_gate'] for e in edges),
            'edges': edges,
            'note': 'No pooled independent n across examiners or mirror seats. Median vs mean SE is the repository screen, not a median confidence interval.'}


if __name__ == '__main__':
    stage = sys.argv[1]
    if stage not in ('g0', 'a', 'b'):
        raise ValueError('expected g0/a/b')
    manifest = json.loads((RESULT / 'manifest.json').read_text(encoding='utf-8'))
    rows = [json.loads(p.read_text(encoding='utf-8')) for p in (RESULT / stage).glob('*.json')]
    actual = [(r['left'], r['right'], r['seed'], r['seat'], r['repeat']) for r in rows]
    expected = cells_for(stage, manifest)
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise ValueError(f'incomplete, duplicate, or unexpected cells: {len(actual)} / {len(expected)}')
    result = g0(rows) if stage == 'g0' else panel(rows)
    write(RESULT / (stage + '-report.json'), result)
    print(json.dumps(result, ensure_ascii=False))
