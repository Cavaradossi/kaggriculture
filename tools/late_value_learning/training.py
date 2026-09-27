"""Deterministic episode sampler, full-state checkpoints and bounded training."""
from __future__ import annotations

import copy
import os
import random
import time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import rankdata

from .common import WORK, RESULTS, DATES, digest, evidence, read, write, code_hash, memory_bytes, replace
from .data import Corpus, Scaler, GLOBAL_CONT, TILE_CONT, collate, matrix
from .model import ValueModel, optimizer


def setup(seed):
    if os.environ.get('PYTHONHASHSEED') != '0' or os.environ.get('CUBLAS_WORKSPACE_CONFIG') != ':4096:8':
        raise RuntimeError('set deterministic environment before child startup')
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.enabled = False
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def rng_state():
    return dict(python=random.getstate(), numpy=np.random.get_state(), torch=torch.get_rng_state(),
                cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [])


def restore_rng(state):
    random.setstate(state['python'])
    np.random.set_state(state['numpy'])
    torch.set_rng_state(state['torch'].cpu())
    if state['cuda']:
        torch.cuda.set_rng_state_all([x.cpu() for x in state['cuda']])


def save_torch(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    torch.save(value, tmp)
    replace(tmp, path)


def rho_columns(y, pred, weights=None):
    y, pred = np.asarray(y), np.asarray(pred)
    yr, pr = rankdata(y, axis=0), rankdata(pred, axis=0)
    w = np.ones((len(y),1)) if weights is None else np.asarray(weights)[:,None]
    yr -= (yr*w).sum(0)/w.sum()
    pr -= (pr*w).sum(0)/w.sum()
    numerator = (w*yr*pr).sum(0)
    den = np.sqrt((w*yr*yr).sum(0)*(w*pr*pr).sum(0))
    return np.divide(numerator, den, out=np.zeros_like(numerator), where=den>0)


def metrics(y, pred):
    y, pred = np.asarray(y).reshape(-1,72), np.asarray(pred).reshape(-1,72)
    return dict(spearman=float(rho_columns(y,pred).mean()), mae=float(np.abs(y-pred).mean()),
                episodes=len(y), constant_columns=int(((np.ptp(y,axis=0)==0)|(np.ptp(pred,axis=0)==0)).sum()))


RIDGE_CONT = GLOBAL_CONT + [75+s*34+c for s in (0,1) for c in TILE_CONT] + list(range(163,175))+list(range(179,191))


def fit_ridge(x, y, columns=None):
    x = np.asarray(x, np.float64)
    continuous = RIDGE_CONT if x.shape[1] == 191 else [2]
    mean, sd = np.zeros(x.shape[1]), np.ones(x.shape[1])
    mean[continuous] = x[:,continuous].mean(0)
    sd[continuous] = x[:,continuous].std(0)
    sd[sd<1e-6] = 1
    z = (x-mean)/sd
    # Fit an unpenalized intercept and alpha=1 coefficients.
    center, ymean = z.mean(0), y.mean()
    z = z-center
    coef = np.linalg.solve(z.T@z+np.eye(z.shape[1]), z.T@(y-ymean))
    return dict(mean=mean.tolist(), sd=sd.tolist(), center=center.tolist(), coef=coef.tolist(), intercept=float(ymean))


def ridge_predict(model,x):
    return ((x-np.asarray(model['mean']))/np.asarray(model['sd'])-np.asarray(model['center'])) @ np.asarray(model['coef'])+model['intercept']


def prepare_training(manifest):
    path = RESULTS/'preprocessing.json'
    if path.exists():
        prep = read(path)
        if prep['split_hash'] != manifest['sha256']:
            raise ValueError('split drift')
        return prep
    corpus = Corpus(manifest)
    ids = corpus.ids('train')
    if not ids:
        raise ValueError('no train episodes')
    x,y,meta = matrix(corpus,ids)
    residual = np.full(len(y), np.nan)
    folds = []
    for date in DATES:
        held = [eid for eid in ids if corpus.rows[eid]['date'] == date]
        groups = {corpus.rows[eid]['group'] for eid in held}
        train = [eid for eid in ids if corpus.rows[eid]['date'] != date and corpus.rows[eid]['group'] not in groups]
        a,b = np.isin(meta[:,0],train), np.isin(meta[:,0],held)
        if not a.any() or not b.any():
            raise ValueError('insufficient cross-fit dates/groups')
        model = fit_ridge(x[a],y[a])
        residual[b] = y[b]-ridge_predict(model,x[b])
        folds.append(dict(date=date, train=train, held=held))
    if not np.isfinite(residual).all():
        raise ValueError('incomplete cross-fit residuals')
    # Each episode supplies exactly 72 anchors; equal row weights are equal episode weights.
    scale = max(1., float(residual.std(ddof=0)))
    prep = evidence('train_only_preprocessing', 'python -m tools.late_value_learning prepare',
                    split_hash=manifest['sha256'], scaler=Scaler.fit(corpus,ids).params, S=scale,
                    residual_mean=float(residual.mean()), folds=folds,
                    structured_ridge=fit_ridge(x,y), clock_ridge=fit_ridge(x[:,[0,1,44]],y))
    prep['sha256'] = digest(prep)
    write(path,prep)
    return prep


class Sampler:
    def __init__(self, ids, seed):
        self.ids = list(ids)
        self.rng = random.Random(seed)
        self.order = []
        self.cursor = 0
        self.epoch = 0

    def next(self):
        if self.cursor >= len(self.order):
            self.order = self.ids.copy()
            self.rng.shuffle(self.order)
            self.cursor = 0
            self.epoch += 1
        ids = self.order[self.cursor:self.cursor+16]
        self.cursor += len(ids)
        samples = []
        for eid in ids:
            for anchor in self.rng.sample(range(36),2):
                samples += [(eid,anchor*2),(eid,anchor*2+1)]
        return samples

    def state(self):
        return dict(ids=self.ids,order=self.order,cursor=self.cursor,epoch=self.epoch,rng=self.rng.getstate())

    def restore(self,state):
        if state['ids'] != self.ids:
            raise ValueError('sampler input drift')
        self.order,self.cursor,self.epoch = state['order'],state['cursor'],state['epoch']
        self.rng.setstate(state['rng'])


@torch.no_grad()
def predict(model, corpus, ids, scaler, scale, device):
    model.eval()
    result = []
    for eid in ids:
        samples = [corpus.sample(eid,r) for r in range(72)]
        batch = collate(samples,scaler,device)
        result.extend((model(batch)*scale).cpu().numpy().astype(float).tolist())
    return np.asarray(result)


def step(model,opt,corpus,sampler,scaler,scale,device):
    selection = sampler.next()
    batch = collate([corpus.sample(eid,r) for eid,r in selection],scaler,device)
    model.train()
    opt.zero_grad(set_to_none=True)
    loss = torch.nn.functional.smooth_l1_loss(model(batch),batch['target']/scale,reduction='none',beta=1).reshape(-1,4).mean(1).mean()
    if not torch.isfinite(loss):
        raise ValueError('nonfinite training loss')
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
    opt.step()
    return float(loss.detach()), selection


def checkpoint(model,opt,sampler,identity,**extra):
    return dict(model=model.state_dict(), optimizer=opt.state_dict(), sampler=sampler.state(),
                rng=rng_state(), identity=identity, **extra)


def train(architecture,seed,max_seconds=60,smoke=False):
    segment_start=time.monotonic()
    manifest, prep = read(RESULTS/'split.json'),read(RESULTS/'preprocessing.json')
    if prep['split_hash'] != manifest['sha256']:
        raise ValueError('input drift')
    if not smoke:
        if manifest['status'] != 'READY':
            raise ValueError('DATA_INSUFFICIENT: formal matrix is not authorized')
        receipt=read(RESULTS/'smoke.json')
        if not receipt.get('passed') or receipt['split_hash']!=manifest['sha256'] or receipt['preprocessing_hash']!=prep['sha256'] or receipt['code_hash']!=code_hash():
            raise ValueError('smoke gate absent or input drift')
    setup(seed)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    corpus, scaler = Corpus(manifest),Scaler(prep['scaler'])
    ids, tune = corpus.ids('train'),corpus.ids('tune')
    if smoke:
        if len(ids)<16 or len(tune)<8:
            raise ValueError('real workflow smoke needs 16 train + 8 tune episodes')
        ids,tune = ids[:16],tune[:8]
    name = ('smoke-' if smoke else '')+architecture+f'-seed-{seed}'
    path = WORK/'checkpoints'/f'{name}.pt'
    report_path = RESULTS/'runs'/f'{name}.json'
    # Hash all selected input bytes again at each process start, not only on cache miss.
    import hashlib
    for eid in ids+tune:
        row = corpus.rows[eid]
        if hashlib.sha256(Path(row['shard']).read_bytes()).hexdigest()!=row['shard_sha256']:
            raise ValueError('input drift before resume')
    identity = dict(manifest=manifest['sha256'],preprocessing=prep['sha256'],architecture=architecture,seed=seed,smoke=smoke,code_hash=code_hash())
    model = ValueModel(architecture=='history').to(device)
    opt,sampler = optimizer(model),Sampler(ids,seed)
    elapsed, records, best, best_state, wait, patience_rho = 0.,[],None,None,0,-float('inf')
    prior_resources={}
    if path.exists():
        saved = torch.load(path,map_location='cpu',weights_only=False)
        if saved['identity'] != identity:
            raise ValueError('checkpoint input drift')
        model.load_state_dict(saved['model'])
        opt.load_state_dict(saved['optimizer'])
        sampler.restore(saved['sampler'])
        restore_rng(saved['rng'])
        elapsed, records, best, best_state, wait, patience_rho = [saved[k] for k in ('elapsed','records','best','best_state','wait','patience_rho')]
        prior_resources=saved.get('resources',{})
        if saved['finished']:
            return read(report_path)
    tune_y=np.concatenate([corpus.load(eid)['target'] for eid in tune])
    start,last_save = segment_start,time.monotonic()
    max_epochs = 3 if smoke else 100
    finished, status = False,'RUNNING'
    def persist():
        current = elapsed+time.monotonic()-start
        resources=memory_bytes()
        resources['gpu_peak_allocated']=torch.cuda.max_memory_allocated() if device=='cuda' else 0
        for key in ('peak_rss','gpu_peak_allocated'):
            resources[key]=max(resources[key],prior_resources.get(key,0))
        save_torch(path,checkpoint(model,opt,sampler,identity,elapsed=current,records=records,best=best,
                                  best_state=best_state,wait=wait,patience_rho=patience_rho,finished=finished,status=status,resources=resources))
        report = evidence('bounded_training_run',f'python -m tools.late_value_learning train --architecture {architecture} --seed {seed} --max-seconds {max_seconds}',
                          **identity,elapsed=current,records=records,best=best,finished=finished,status=status,
                          parameters=sum(p.numel() for p in model.parameters()),device=device,resources=resources)
        write(report_path,report)
        return report
    while not finished:
        total_other = sum(read(p)['elapsed'] for p in (RESULTS/'runs').glob('*.json')
                          if not p.name.startswith('smoke-') and p != report_path)
        import shutil
        if elapsed+time.monotonic()-start >= (900 if smoke else 1800) or (not smoke and total_other+elapsed+time.monotonic()-start >=10800):
            finished,status = True,'RESOURCE_LIMIT'
            break
        if shutil.disk_usage(WORK).free<60_000_000_000:
            finished,status=True,'DISK_LIMIT'
            break
        if time.monotonic()-start>=max_seconds:
            break
        loss,_ = step(model,opt,corpus,sampler,scaler,prep['S'],device)
        if sampler.cursor == len(sampler.order):
            pred = predict(model,corpus,tune,scaler,prep['S'],device)
            metric = metrics(tune_y,pred)
            record = dict(epoch=sampler.epoch,loss=loss,**metric)
            records.append(record)
            key = (metric['spearman'],-metric['mae'],-sampler.epoch)
            if best is None or key>(best['spearman'],-best['mae'],-best['epoch']):
                best=record
                best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
            if metric['spearman']>patience_rho+.001:
                patience_rho,wait=metric['spearman'],0
            else:
                wait+=1
            if sampler.epoch>=max_epochs or (not smoke and sampler.epoch>=20 and wait>=12):
                finished,status=True,'COMPLETE'
            persist()
            last_save=time.monotonic()
            print(name,record,flush=True)
        elif time.monotonic()-last_save>=50:
            persist()
            last_save=time.monotonic()
    return persist()
