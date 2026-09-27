from __future__ import annotations

import argparse
import json
import os

os.environ['OMP_NUM_THREADS'] = '2'
os.environ['MKL_NUM_THREADS'] = '2'
os.environ['OPENBLAS_NUM_THREADS'] = '2'

from .common import RESULTS, read, write, evidence


def main():
    parser=argparse.ArgumentParser(description='Offline TOP late-return learning; no engine games or production changes.')
    parser.add_argument('stage',choices=['prepare','smoke','resume-worker','train','evaluate','report'])
    parser.add_argument('--architecture',choices=['static','history'],default='static')
    parser.add_argument('--seed',type=int,choices=[0,1,2],default=0)
    parser.add_argument('--max-seconds',type=float,default=60)
    parser.add_argument('--phase',choices=['continuous','half','resumed'])
    args=parser.parse_args()
    if args.stage=='prepare':
        from .data import freeze_split
        from .training import prepare_training,setup
        setup(0)
        manifest=freeze_split()
        if manifest['rows']:
            from .audit import run
            run(manifest)
            prep=prepare_training(manifest)
            result=dict(status=manifest['status'],counts=manifest['actual'],S=prep['S'])
        else: result=dict(status='DATA_INSUFFICIENT')
    elif args.stage=='smoke':
        from .smoke import run
        result=run()
    elif args.stage=='resume-worker':
        from .smoke import resume_worker
        resume_worker(args.architecture,args.phase)
        return
    elif args.stage=='train':
        from .training import train
        result=train(args.architecture,args.seed,args.max_seconds)
    elif args.stage=='evaluate':
        from .evaluate import evaluate
        result=evaluate()
    else:
        result={p.name:read(p) for p in RESULTS.glob('*.json') if p.name not in ('sources.json','acquisition.json','split.json')}
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
