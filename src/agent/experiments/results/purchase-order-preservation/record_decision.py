"""Materialize the preregistered stop without relabeling other mechanisms."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(ROOT))
from tools.purchase_order_probe import RESULT,provenance,write

report=json.loads((RESULT/'a-report.json').read_text(encoding='utf-8'))
rows=[json.loads(p.read_text(encoding='utf-8')) for p in (RESULT/'a').glob('*.json')]
errors=[{'file_cell':[r['left'],r['right'],r['seed'],r['seat']],
         'counters':{k:v for k,v in r.get('telemetry',{}).items() if 'error' in k and isinstance(v,(int,float)) and v}}
        for r in rows]
errors=[r for r in errors if r['counters']]
assert len(rows)==512 and report['valid'] and not report['pass']
decision={**provenance('purchase-order-preservation-decision'),
    'status':'INTERVENTION_NOT_SUPPORTED','next':'STOP_AND_REPORT',
    'parent_sha256':'36812d632b181fee7e0f249fa3a1eb364e0d373d6e4211f4e49803e8dd3582aa',
    'candidate_sha256':'54c886bdde65c59527dfe733ac8c0f6eeb870cf2e0bb59c3f1d76a6c5ca6f22c',
    'g0_games':12,'a_games':512,'b_games':0,'full_games_total':524,
    'nonzero_exposed_error_counters':errors,
    'telemetry_limit':'A contains existing final-entry telemetry; overlapping generic keys in ChainMap cannot audit every hidden layer. G0 records separate layer dictionaries. MG-specific counters remain individually exposed.',
    'effects':[{k:e[k] for k in ('opponent','clusters','median','se','positive','negative','outcome_changes')} for e in report['edges']],
    'no_promotion':True,'scope':'this MG repair on frozen v9/3; neither closes source-causal improvement nor licenses a market-family reopening',
    'consumed_bands':['260929300-260929301','260929308-260929371'],
    'unconsumed_reserved_bands':['260929302-260929303','260929372-260929435'],
    'registry_written':False,'uploaded':False,
    'additional_source_findings':'source_audit.json and independent_review.json; MPX/BUYDIP examples are not performance evidence',
    'validation':'23 focused tests; 8 official single-turn cases; G0 OFF/reset parity. Full release suite not started after A failure.'}
write(RESULT/'decision.json',decision)
pending_path=ROOT/'replay_catalog/references/seed-bands-consumed-pending.json'
pending=json.loads(pending_path.read_text(encoding='utf-8'))
for band,games in [('260929300-260929301',12),('260929308-260929371',512)]:
    if not any(r.get('band')==band for r in pending['bands']):
        pending['bands'].append({'band':band,'games':games,'runs':'purchase-order-preservation; positional IsolatedFileAgent, full-game cache in experiment results',
                                 'evidence':'src/agent/experiments/results/purchase-order-preservation/decision.json'})
pending['captured_at']=decision['captured_at']
pending['source'] += '; '+decision['source']+' appends the two bands from the complete task cache; no formal registry write'
write(pending_path,pending)
print(json.dumps(decision,ensure_ascii=False))
