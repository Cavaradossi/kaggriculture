import json, pathlib, statistics as st, collections
d=json.loads(pathlib.Path('src/agent/experiments/results/oss_melon_v53_mechanism_20260925/G1_telemetry_games.json').read_text(encoding='utf-8'))
NAMES={'3a6f9948ab10':'melon','20fe549dd457':'v53','98df1455ad92':'population','pipe18':'pipe18'}
KEYS=('sell_revenue','units_sold','units_bought','spend_total','spend_hire','spend_seed','spend_animal','orders_refused')
def per_seat(g):
    out={'left':collections.defaultdict(float),'right':collections.defaultdict(float)}
    for side,own in (('left',g['seat']),('right',1-g['seat'])):
        for b in g['ledger']['days'].get(str(own),{}).values():
            for k in KEYS: out[side][k]+=b.get(k,0) or 0
            for it,v in (b.get('revenue_by_item') or {}).items(): out[side]['rev_'+it]+=v
        out[side]['cash']=g['cash'][own]
    return out
pairs=collections.defaultdict(list)
for g in d['games']:
    if not g.get('error') and not g.get('silent'): pairs[(NAMES[g['left']],NAMES[g['right']])].append(g)
for key,gs in sorted(pairs.items()):
    cs=[g for g in sorted(gs,key=lambda g:(g['seed'],g['seat'])) if g['seat']==0]
    print(f"\n=== {key[0]} vs {key[1]}   clusters {len(cs)}   median margin "
          f"{st.median([g['cash'][0]-g['cash'][1] for g in cs]):+.0f}")
    for side,name in (('left',key[0]),('right',key[1])):
        acc=collections.defaultdict(list)
        for g in cs:
            for k,v in per_seat(g)[side].items(): acc[k].append(v)
        print(f"  {name:<11} cash {st.fmean(acc['cash']):8.0f}  " + ' '.join(
            f"{k.replace('spend_','s_')}={st.fmean(acc[k]):.0f}" for k in KEYS if acc.get(k)))
        top=sorted(((k[4:],st.fmean(v)) for k,v in acc.items() if k.startswith('rev_')),
                   key=lambda kv:-abs(kv[1]))[:6]
        print("     revenue by item: " + ' '.join(f"{n}={v:.0f}" for n,v in top))
        ctr='left_counters' if side=='left' else 'right_counters'
        seen=collections.defaultdict(list)
        for g in cs:
            for k,v in g[ctr].items():
                if isinstance(v,bool) or not isinstance(v,(int,float)): continue
                seen[k].append(v)
        print("     fired: " + str({k:round(st.fmean(v),1) for k,v in sorted(seen.items()) if abs(st.fmean(v))>0}))
        txt=sorted({k:str(v) for g in cs for k,v in g[ctr].items() if isinstance(v,str)}.split(':',1) if False else {k:str(v)[:34] for g in cs for k,v in g[ctr].items() if isinstance(v,str)}.items())
        if txt: print("     self-report: " + str(dict(txt[:3])))
