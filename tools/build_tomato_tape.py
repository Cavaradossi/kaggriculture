"""Build an isolated root-tape tomato challenger; never edits production files."""
import argparse, copy, json
from pathlib import Path

def build(src, dst, tomato_count=4):
    src = Path(src); dst = Path(dst); dst.mkdir(parents=True, exist_ok=True)
    tapes = json.loads((src / "actions.json").read_text())
    out=[]
    for tape in tapes:
        t=copy.deepcopy(tape)
        # Add seed purchases at an existing market turn, preserving all other orders.
        buy_step = 216
        orders=t[buy_step].setdefault("market", [])
        orders.append(["BUY_SEED", "TOMATO", int(tomato_count)])
        changed=0
        # Replace late strawberry planting actions only, leaving early cash bridge intact.
        for step in range(216, min(len(t), 648)):
            a=t[step]
            slots=[a.get("farmer")]+a.get("hands",[])
            for acts in slots:
                if changed >= tomato_count: break
                if isinstance(acts,list) and len(acts)>=2 and acts[0]=="PLANT" and acts[1]=="STRAWBERRY":
                    acts[1]="TOMATO"; changed += 1
            if changed >= tomato_count: break
        if changed != tomato_count:
            raise RuntimeError(f"tape lacked {tomato_count} late strawberry plant actions (got {changed})")
        out.append(t)
    (dst / "actions.json").write_text(json.dumps(out, separators=(",",":")))
    (dst / "main.py").write_bytes((src / "main.py").read_bytes())

if __name__ == "__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--src",default="."); ap.add_argument("--dst",required=True); ap.add_argument("--count",type=int,default=4)
    a=ap.parse_args(); build(a.src,a.dst,a.count)
