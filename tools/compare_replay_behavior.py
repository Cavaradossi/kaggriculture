"""Compare a recorded episode seat with the current root agent, read-only."""
import argparse, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import main

def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))

def main_cli():
    ap=argparse.ArgumentParser(); ap.add_argument("replay"); ap.add_argument("--seat",type=int,default=0); ap.add_argument("--out",required=True)
    a=ap.parse_args(); raw=json.loads(Path(a.replay).read_text()); seat=a.seat
    main._POLICY=None
    rows=[]
    for step in raw["steps"]:
        row=step[seat]; expected=row["action"]
        actual=main.agent(row["observation"], raw.get("configuration"))
        if canon(expected)!=canon(actual): rows.append({"step":row["observation"].get("step"),"recorded":expected,"current":actual})
    out={"kind":"replay_behavior_comparison","replay":str(a.replay),"seat":seat,"recorded_steps":len(raw["steps"]),"mismatch_count":len(rows),"first_mismatches":rows[:20],"recorded_sha256":hashlib.sha256(Path(a.replay).read_bytes()).hexdigest()}
    Path(a.out).write_text(json.dumps(out,indent=2))
    print(json.dumps({k:out[k] for k in ("seat","recorded_steps","mismatch_count","recorded_sha256")},indent=2))
if __name__=='__main__': main_cli()
