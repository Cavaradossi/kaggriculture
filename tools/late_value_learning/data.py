"""Whole-group split, train-only preprocessing and bounded shard access."""
from __future__ import annotations

import hashlib
import random
from collections import Counter, OrderedDict

import numpy as np
import torch

from .common import DATES, WORK, RESULTS, digest, read, write, evidence


def duplicate_groups(rows):
    parent = list(range(len(rows)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    signatures = [set(t for seat in r['trajectory'] for t in seat) for r in rows]
    for i in range(len(rows)):
        for j in range(i):
            a, b = signatures[i], signatures[j]
            if rows[i]['sha256'] == rows[j]['sha256'] or (a and b and len(a & b)/max(len(a), len(b)) >= .9):
                parent[find(i)] = find(j)
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(find(i), []).append(row)
    return list(groups.values())


def split_groups(groups, quotas, seed=0):
    rng = random.Random(seed)
    groups = sorted(groups, key=lambda g: min(r['episode_id'] for r in g))
    rng.shuffle(groups)
    counts = {s: Counter() for s in quotas}
    total = sum(quotas.values())
    date_totals = Counter(r['date'] for g in groups for r in g)
    assignments = []
    for group in groups:
        gc = Counter(r['date'] for r in group)
        # Quota-normalized deficits avoid filling the large split first.
        scores = {}
        fitting = [s for s,q in quotas.items() if sum(counts[s].values())+len(group)<=q]
        for split, q in quotas.items():
            if fitting and split not in fitting:
                continue
            date_deficit = sum(gc[d] * (1-counts[split][d]/max(1, date_totals[d]*q/total)) for d in gc)/len(group)
            scores[split] = (1-sum(counts[split].values())/q) + date_deficit
        best = max(scores.values())
        split = rng.choice([s for s in scores if abs(scores[s]-best) < 1e-12])
        gid = digest(sorted(r['episode_id'] for r in group))
        for row in group:
            assignments.append({**row, 'group': gid, 'split': split})
        counts[split].update(gc)
    return assignments, {s: dict(c) for s, c in counts.items()}


def freeze_split():
    path = RESULTS/'split.json'
    if path.exists():
        return read(path)
    acquisition = read(WORK/'acquisition.json')
    if not acquisition.get('finished'):
        raise ValueError('acquisition not finished')
    # Canonical type-applicability mask for shards extracted before this self-check.
    # No input values, labels, eligibility or split decisions change.
    repairs=[]
    from pathlib import Path
    for row in acquisition['rows']:
        if not row['accepted']:
            continue
        shard=Path(row['shard'])
        before=hashlib.sha256(shard.read_bytes()).hexdigest()
        if before!=row['shard_sha256']:
            raise ValueError('input drift before split freeze')
        with np.load(shard,allow_pickle=False) as f:
            arrays={k:f[k] for k in f.files}
        correct=(arrays['tiles'][...,23]>0)
        if np.any(arrays['tile_mask'][...,24]!=correct):
            arrays['tile_mask'][...,24]=correct
            np.savez_compressed(shard,**arrays)
            row['shard_sha256']=hashlib.sha256(shard.read_bytes()).hexdigest()
            repairs.append(dict(episode_id=row['episode_id'],before=before,after=row['shard_sha256']))
    if repairs:
        acquisition['finite_lifespan_mask_repairs']=repairs
        write(WORK/'acquisition.json',acquisition)
        write(RESULTS/'acquisition.json',evidence('acquisition_audit','python -m tools.late_value_learning prepare',**acquisition))
    rows = [r for r in acquisition['rows'] if r['accepted']]
    seen, unique = set(), []
    for r in rows:
        if r['sha256'] not in seen:
            seen.add(r['sha256'])
            unique.append(r)
    counts = Counter(r['date'] for r in unique)
    per_day = 128 if min((counts[d] for d in DATES), default=0) >= 128 else 32
    if min((counts[d] for d in DATES), default=0) < 32:
        per_day = min(counts[d] for d in DATES)
    # Selection is by frozen acquisition order, never outcomes.
    keep, selected = Counter(), []
    for r in unique:
        if keep[r['date']] < per_day:
            selected.append(r)
            keep[r['date']] += 1
    n = len(selected)
    if n < 24:
        result = evidence('frozen_group_split', 'python -m tools.late_value_learning prepare',
                          status='DATA_INSUFFICIENT', rows=[], available=dict(counts))
    else:
        groups = duplicate_groups(selected)
        quotas = dict(train=4*n/6, tune=n/6, validation=n/6)
        rows, actual = split_groups(groups, quotas)
        for row in rows:
            row['trajectory_sha256']=digest(row.pop('trajectory'))
        result = evidence('frozen_group_split', 'python -m tools.late_value_learning prepare',
                          status='READY' if n >= 96 else 'DATA_INSUFFICIENT', rows=rows,
                          quotas=quotas, actual=actual, split_seed=0, available=dict(counts),
                          source_hash=acquisition['source_hash'], group_count=len(groups))
    result['sha256'] = digest(result)
    write(path, result)
    return result


class Corpus:
    def __init__(self, manifest, cache_size=4):
        self.manifest = manifest
        self.rows = {r['episode_id']: r for r in manifest['rows']}
        self.cache = OrderedDict()
        self.cache_size = cache_size

    def ids(self, split):
        return [eid for eid, r in self.rows.items() if r['split'] == split]

    def load(self, eid):
        if eid in self.cache:
            self.cache.move_to_end(eid)
            return self.cache[eid]
        row = self.rows[eid]
        from pathlib import Path
        path = Path(row['shard'])
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['shard_sha256']:
            raise ValueError('feature input drift')
        with np.load(path, allow_pickle=False) as f:
            value = {k: f[k] for k in f.files}
        self.cache[eid] = value
        while len(self.cache) > self.cache_size:
            self.cache.popitem(last=False)
        return value

    def sample(self, eid, row):
        data = self.load(eid)
        sample = {k: data[k][row].copy() for k in ('global_', 'tiles', 'tile_mask', 'history', 'target', 'meta')}
        for k in ('own_units', 'opp_units', 'bags'):
            lo, hi = data[k+'_offsets'][row:row+2]
            sample[k] = data[k][lo:hi].copy()
        return sample


GLOBAL_CONT = list(range(4, 30))+[30,31,32,37,38,39,44]+list(range(45,75))
TILE_CONT = [20,22,24,26,27,28,32,33]


class Scaler:
    def __init__(self, params):
        self.params = params

    @classmethod
    def fit(cls, corpus, ids):
        stats = {}
        for eid in ids:
            data = corpus.load(eid)
            for key, columns in [('global_', GLOBAL_CONT), ('tiles', TILE_CONT),
                                 ('history', list(range(24))), ('bags', list(range(4,16)))]:
                array = data[key].reshape(-1, data[key].shape[-1]).astype(np.float64)
                mask = data['tile_mask'].reshape(array.shape) if key == 'tiles' else np.ones_like(array, bool)
                for col in columns:
                    x = array[mask[:,col], col]
                    n, sm, sq = stats.get((key,col), (0,0.,0.))
                    stats[key,col] = n+len(x), sm+x.sum(), sq+(x*x).sum()
        params = {}
        for (key,col), (n,sm,sq) in stats.items():
            mean = sm/max(1,n)
            sd = np.sqrt(max(0,sq/max(1,n)-mean*mean))
            params.setdefault(key, {})[str(col)] = [float(mean), float(sd if sd >= 1e-6 else 1)]
        return cls(params)

    def apply(self, sample):
        sample = {k: np.array(v, copy=True) for k,v in sample.items()}
        for key, params in self.params.items():
            for col, (mean, sd) in params.items():
                col = int(col)
                sample[key][...,col] = (sample[key][...,col]-mean)/sd
                if key == 'tiles':
                    sample[key][...,col] *= sample['tile_mask'][...,col]
        return sample


def collate(samples, scaler=None, device='cpu'):
    if scaler:
        samples = [scaler.apply(s) for s in samples]
    batch = {k: torch.as_tensor(np.stack([s[k] for s in samples]), dtype=torch.float32, device=device)
             for k in ('global_', 'tiles', 'history', 'target')}
    for key in ('own_units','opp_units','bags'):
        size = max(len(s[key]) for s in samples)
        width = samples[0][key].shape[-1]
        a = np.zeros((len(samples), size, width), np.float32)
        mask = np.zeros((len(samples), size), bool)
        for i, s in enumerate(samples):
            a[i,:len(s[key])] = s[key]
            mask[i,:len(s[key])] = True
        batch[key] = torch.as_tensor(a, device=device)
        batch[key+'_mask'] = torch.as_tensor(mask, device=device)
    return batch


def structured(sample):
    g = sample['global_']
    parts = [g, sample['tiles'].mean(1).flatten()]
    for k in ('own_units','opp_units','bags'):
        parts += [sample[k].mean(0), sample[k].max(0)]
    result = np.concatenate(parts)
    if result.shape != (191,):
        raise ValueError('ridge shape')
    return result


def matrix(corpus, ids):
    xs, ys, metas = [], [], []
    for eid in ids:
        for row in range(72):
            s = corpus.sample(eid,row)
            xs.append(structured(s))
            ys.append(s['target'])
            metas.append([eid,*s['meta']])
    return np.asarray(xs, np.float64), np.asarray(ys, np.float64), np.asarray(metas, np.int64)
