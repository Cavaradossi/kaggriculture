#!/usr/bin/env python3
"""Build an uploadable candidate artifact from a reverify spec -- SAFE.

The sandbox blocks AI upload, so this only PRODUCES the artifact + prints the
manual `kaggle` submit command. It never commits and never leaves production
strategy.json modified:

  1. backup src/agent/params/strategy.json
  2. patch it with the SAME merge semantics as strategy.temporary_overrides
     (routing_mode replace; layers merge; params_by_layer merge)
  3. tools.package.build + verify_params + smoke (SUB-001, no-outside-modules)
  4. restore production strategy.json in a finally block

The patch matches exactly what tools/reverify_survivor.py re-verified, so the
packaged behavior is identical to the rescued candidate.

Usage:
  .venv/bin/python tools/package_candidate.py --label p9_zp8_sp2 \
      --spec src/agent/experiments/specs/reverify_p9_zp8_sp2.json \
      --out /tmp/sub_p9_zp8_sp2.tar.gz
"""
import argparse
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import package as _pkg
from tools.legacy_config import translate_spec

STRATEGY = os.path.join(ROOT, "src", "agent", "params", "strategy.json")
BACKUP = STRATEGY + ".prod_backup"


def apply_spec(prod, spec):
    spec = translate_spec(spec)
    cand = {
        "routing_mode": spec.get("routing") or prod.get("routing_mode"),
        "layers": dict(prod.get("layers", {})),
        "params": {k: dict(v) for k, v in prod.get("params", {}).items()},
    }
    cand["layers"].update(spec.get("layers", {}))
    for k, vals in (spec.get("params_by_layer") or {}).items():
        cand["params"].setdefault(k, {}).update(vals)
    if "_note" in prod:
        cand["_note"] = prod["_note"]
    return cand


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--legacy", action="store_true", required=True,
                    help="this strategy-override builder only targets legacy Hungarian")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = args.out or os.path.join("/tmp", "sub_%s.tar.gz" % args.label)

    with open(args.spec) as f:
        spec = json.load(f)
    prod = json.load(open(STRATEGY))
    cand = apply_spec(prod, spec)

    shutil.copy2(STRATEGY, BACKUP)
    try:
        with open(STRATEGY, "w") as f:
            json.dump(cand, f, indent=2)
        problems = _pkg.verify_params()
        if problems:
            print("ARTIFACT VERIFY FAILED:")
            for p in problems:
                print("  -", p)
            return 1
        _pkg.build(out, legacy=True)
        info = _pkg.inspect(out)
        from kaggle_environments import make
        env = make("kaggriculture", configuration={"seed": 0})
        obs = json.loads(json.dumps(env.state[0].observation))
        cfg = json.loads(json.dumps(env.configuration))
        res = _pkg.smoke(out, obs, cfg)
        ok = (res.get("ok") and res.get("selected") == "agent"
              and res.get("argcount") == 2 and not res.get("empty")
              and not res.get("outside"))
        print("archive : %s (%.1f KiB, %d members)"
              % (out, info["size"] / 1024.0, len(info["names"])))
        print("smoke   : ok=%s selected=%s argcount=%s empty=%s outside=%s"
              % (res.get("ok"), res.get("selected"), res.get("argcount"),
                 res.get("empty"), bool(res.get("outside"))))
        print("PACKAGE %s" % ("OK" if ok else "FAIL"))
    finally:
        shutil.move(BACKUP, STRATEGY)
        print("restored production strategy.json (opening_book=%s, routing_mode=%s)"
              % (json.load(open(STRATEGY))["layers"].get("opening_book"),
                 json.load(open(STRATEGY)).get("routing_mode")))
    if ok:
        print("\nMANUAL SUBMIT (sandbox blocks AI upload):")
        print('  kaggle competitions submit -c kaggriculture -f %s '
              '-m "reverify survivor %s"' % (out, args.label))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
