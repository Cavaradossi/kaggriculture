from __future__ import annotations
import json
from pathlib import Path
from connected_suffix import run

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / 'main.py'
EXAMINERS = {
 'tschinkel': ROOT / 'tests/fixtures/submissions/tschinkel/main.py',
 'two_coins': ROOT / 'tests/fixtures/submissions/oss-two-coins-lb-2650/main.py',
 'herd_safe': ROOT / 'tests/fixtures/submissions/herd-safe-2700/main.py',
}

def baseline(opponent, seed, seat):
 from tools.isolated_file_agent import IsolatedFileAgent
 from kaggle_environments import make
 with IsolatedFileAgent(str(AGENT)) as a, IsolatedFileAgent(str(opponent)) as o:
  pair=[a,o] if seat==0 else [o,a]
  e=make('kaggriculture',configuration={'seed':seed}); e.run(pair)
  return {'seed':seed,'seat':seat,'rewards':[float(s.reward or 0) for s in e.state],'status':[str(s.status) for s in e.state]}

def main():
 rows=[]
 for name, opp in EXAMINERS.items():
  for seed in range(5000,5004):
   for seat in (0,1):
    c=run(AGENT,opp,seed,seat); b=baseline(opp,seed,seat)
    rows.append({'examiner':name,'candidate':c,'control':b})
    print(name,seed,seat,'cand',c['rewards'],'ctrl',b['rewards'],flush=True)
 Path('src/agent/experiments/results/connected_suffix_e01.json').parent.mkdir(parents=True,exist_ok=True)
 Path('src/agent/experiments/results/connected_suffix_e01.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')

if __name__=='__main__': main()
