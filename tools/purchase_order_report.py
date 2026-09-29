"""G0 and fixed-panel decisions for the source-level compaction repair."""
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.purchase_order_probe import RESULT,provenance,write
from tools.oss_ladder import cluster_margins
from tools.winrate_gate import seed_cluster_summary,cvar10


def errors(row):
    return {f'{layer}.{key}':v for layer,d in row.get('telemetry',{}).get('layers',{}).items()
            for key,v in d.items() if 'error' in key and isinstance(v,(int,float)) and v}


def validate(rows):
    return all(not r.get('error') and not r.get('bad') and r.get('steps')==720
               and r.get('cash_identity_residual')==[0,0] for r in rows)


def g0(rows):
    index={(r['left'],r['seed'],r['seat'],r['repeat']):r for r in rows}
    parity=[]
    for seat in (0,1):
        original=index['parent',260929300,seat,1]
        first=index['parent_audit',260929300,seat,0]
        repeat=index['parent_audit',260929300,seat,1]
        parity.append(all(original[k]==first[k]==repeat[k] for k in ('cash','states_sha256','actions_sha256')))
    contrasts=[]
    for seed in (260929300,260929301):
        for seat in (0,1):
            p=index['parent_audit',seed,seat,0]; c=index['candidate_audit',seed,seat,0]
            contrasts.append(dict(seed=seed,seat=seat,
                final_actions_changed=c['actions_sha256']!=p['actions_sha256'],
                margin_delta=(c['cash'][seat]-c['cash'][1-seat])-(p['cash'][seat]-p['cash'][1-seat]),
                crossing_turns=p['telemetry']['order_probe']['crossing_turns'],
                parent_errors=errors(p),candidate_errors=errors(c)))
    good= len(rows)==12 and validate(rows) and all(parity)
    good &= all(r['entry'].get(r['left'])=='ig_agent' for r in rows)
    good &= all(not c['candidate_errors'] and not c['parent_errors'] for c in contrasts)
    return {**provenance('purchase-order-g0'), 'pass':bool(good), 'games':len(rows),
        'off_and_reset_exact':parity,'contrasts':contrasts,
        'scope':'correctness/reachability only; two seeds are not an effect gate'}


def panel(rows):
    edges=[]
    for opp in ('v53','valve'):
        arm={name:[r for r in rows if r['left']==name and r['right']==opp] for name in ('parent','candidate')}
        cm={name:cluster_margins(rs,name,opp) for name,rs in arm.items()}
        seeds=sorted(cm['parent'].keys() & cm['candidate'].keys())
        delta=[cm['candidate'][s]-cm['parent'][s] for s in seeds]
        median=statistics.median(delta) if delta else None
        sd=statistics.stdev(delta) if len(delta)>1 else None
        se=sd/math.sqrt(len(delta)) if sd is not None else None
        outcomes={}
        for name,rs in arm.items():
            games=[(r['seed'],r['cash'][r['seat']],r['cash'][1-r['seat']],'DONE') for r in rs if 'cash' in r]
            out=seed_cluster_summary(games)
            out.pop('rows')
            out['game_wdl']={k:sum((a>b if k=='W' else a==b if k=='D' else a<b) for s,a,b,status in games) for k in ('W','D','L')}
            outcomes[name]=out
        paired={(r['left'],r['seed'],r['seat']):r for rs in arm.values() for r in rs}
        flips={'better':0,'same':0,'worse':0}
        for s in seeds:
            for seat in (0,1):
                score=[]
                for name in ('parent','candidate'):
                    r=paired[name,s,seat]; m=r['cash'][seat]-r['cash'][1-seat]
                    score.append(1 if m>0 else .5 if m==0 else 0)
                flips['better' if score[1]>score[0] else 'worse' if score[1]<score[0] else 'same']+=1
        edges.append(dict(opponent=opp,clusters=len(delta),median=median,sd=sd,se=se,
            cvar10=cvar10(delta) if delta else None,positive=sum(d>0 for d in delta),negative=sum(d<0 for d in delta),
            deltas=dict(zip(seeds,delta)),outcomes=outcomes,outcome_changes=flips,
            pass_gate=len(delta)==64 and median>700 and median>2*se))
    return {**provenance('purchase-order-panel'), 'games':len(rows), 'valid':validate(rows),
        'pass':len(rows)==512 and validate(rows) and all(e['pass_gate'] for e in edges),'edges':edges,
        'note':'same seeds across examiners remain correlated; no pooled independent n; median vs mean SE is the repository screening rule, not a median CI'}


if __name__=='__main__':
    stage=sys.argv[1]
    rows=[json.loads(p.read_text(encoding='utf-8')) for p in (RESULT/stage).glob('*.json')]
    result=g0(rows) if stage=='g0' else panel(rows)
    write(RESULT/(stage+'-report.json'),result)
    print(json.dumps(result,ensure_ascii=False))
