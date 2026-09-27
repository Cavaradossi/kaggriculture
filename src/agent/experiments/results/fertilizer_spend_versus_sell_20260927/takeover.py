#!/usr/bin/env python3
"""Build, self-test and measure the calendar-segment composite.

The composite is one file: both packages are carried as their own bytes, each is executed into its
own module namespace so their globals cannot collide, and the entry dispatches on the step index -
chassis below day 20, donor from day 20 - falling back to the chassis action on any error.

    python .../takeover.py build                     # stage it and print its sha12
    python .../takeover.py selftest --seed 8020      # prove the switch actually happens
    python .../takeover.py measure --seeds 8020-8027 --workers 10 --out .../takeover_paired.json
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import hashlib
import json
import pathlib
import statistics
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import oss_ladder as L                                  # noqa: E402

CHASSIS = "3a6f9948ab10"          # melon build, owns days 0-19
DONOR = "98df1455ad92"            # population, owns days 20-29
EXAMINERS = {"melon_chassis": CHASSIS, "ahmed_v53": "20fe549dd457",
             "shepherds_ledger": "80b97ae30c0f", "population_donor": DONOR}
TAKEOVER_STEP = 480               # day 20 x 24 turns, fixed from the recorded crossing
CARD = "CARD-OSS-MELON-CHASSIS-PUBLIC-LATE-TAKEOVER-20260926"

TEMPLATE = '''"""Self-developed calendar-segment composite (%(card)s).

Chassis plays the first nineteen days, the donor takes the market and the farm from day 20. Each
package is executed in its own module namespace, so neither can see or overwrite the other's
globals; the only shared thing is the dispatch. Any failure returns the chassis action, and if the
chassis itself cannot load, the schema-valid pass action.
"""
import base64 as _base64
import sys as _sys
import types as _types
import zlib as _zlib

_TAKEOVER_STEP = %(step)s
_CHASSIS_BYTES = _zlib.decompress(_base64.b64decode(%(chassis_blob)r))
_DONOR_BYTES = _zlib.decompress(_base64.b64decode(%(donor_blob)r))
_SAFE_PASS = {"farmer": ["PASS"], "hands": [], "market": []}
_TELEMETRY = {"chassis_turns": 0, "donor_turns": 0, "fallback_turns": 0,
              "chassis_load_error": None, "donor_load_error": None}


def _namespace(name, source):
    module = _types.ModuleType(name)
    module.__file__ = name + ".py"
    _sys.modules[name] = module
    exec(compile(source.decode("utf-8"), name, "exec"), module.__dict__)
    return module.agent


try:
    _chassis_agent = _namespace("takeover_chassis", _CHASSIS_BYTES)
except Exception as _exc:
    _chassis_agent = None
    _TELEMETRY["chassis_load_error"] = repr(_exc)[:200]
try:
    _donor_agent = _namespace("takeover_donor", _DONOR_BYTES)
except Exception as _exc:
    _donor_agent = None
    _TELEMETRY["donor_load_error"] = repr(_exc)[:200]


def _step_of(observation):
    try:
        return int(observation.get("step", 0) or 0)
    except Exception:
        return 0


def agent(observation, configuration=None):
    if _chassis_agent is None:
        _TELEMETRY["fallback_turns"] += 1
        return dict(_SAFE_PASS)
    use_donor = _donor_agent is not None and _step_of(observation) >= _TAKEOVER_STEP
    try:
        if use_donor:
            action = _donor_agent(observation, configuration)
            _TELEMETRY["donor_turns"] += 1
        else:
            action = _chassis_agent(observation, configuration)
            _TELEMETRY["chassis_turns"] += 1
        if not isinstance(action, dict) or "market" not in action:
            _TELEMETRY["fallback_turns"] += 1
            return _chassis_agent(observation, configuration)
        return action
    except Exception:
        _TELEMETRY["fallback_turns"] += 1
        try:
            return _chassis_agent(observation, configuration)
        except Exception:
            return dict(_SAFE_PASS)


agent.telemetry = _TELEMETRY
'''


def build(donor_sha: str = DONOR) -> str:
    chassis = (L.PAYLOADS / f"{CHASSIS}.py").read_bytes()
    donor = (L.PAYLOADS / f"{donor_sha}.py").read_bytes()
    source = TEMPLATE % {
        "card": CARD, "step": TAKEOVER_STEP,
        "chassis_blob": base64.b64encode(zlib.compress(chassis, 9)).decode("ascii"),
        "donor_blob": base64.b64encode(zlib.compress(donor, 9)).decode("ascii")}
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
    key = digest[:12]
    path = L.PAYLOADS / f"{key}.py"
    if not path.exists():
        path.write_text(source, encoding="utf-8", newline="\n")
    return key


def cluster_margins(rows, left, right):
    per = {}
    for r in rows:
        if r.get("error") or {r["left"], r["right"]} != {left, right}:
            continue
        if r.get("bad"):
            raise SystemExit(f"illegal action in {left} vs {right} seed {r['seed']} seat {r['seat']}")
        same = (r["seat"] == 0) == (r["left"] == left)
        cash = r["cash"]
        ours, theirs = (cash[0], cash[1]) if same else (cash[1], cash[0])
        per.setdefault(r["seed"], []).append(ours - theirs)
    return {int(s): sum(v) / len(v) for s, v in sorted(per.items())}


def selftest(key: str, seed: int) -> int:
    """One game against the chassis, reading back which branch served each turn."""
    from kaggle_environments import make
    import contextlib
    import io
    mod = L.load(L.resolve(key), "ST_probe")
    other = L.load(L.resolve(CHASSIS), "ST_other")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run([mod.agent, other.agent])
    tele = dict(getattr(mod.agent, "telemetry", {}) or {})
    cash = env.steps[-1][0]["observation"]["farms"]
    print(json.dumps({"seed": seed, "telemetry": tele,
                      "cash": [int(cash[0]["money"]), int(cash[1]["money"])],
                      "steps_seen": len(env.steps)}, indent=1))
    if tele.get("chassis_load_error") or tele.get("donor_load_error"):
        print("LOAD FAILURE", file=sys.stderr)
        return 2
    if not tele.get("chassis_turns") or not tele.get("donor_turns"):
        print("dispatch never switched - the composite is inert", file=sys.stderr)
        return 2
    return 0


def measure(key: str, seeds, workers: int, donor_sha: str = DONOR) -> dict:
    jobs = [(key, sha, seed, seat) for sha in EXAMINERS.values()
            for seed in seeds for seat in (0, 1)]
    jobs += [(CHASSIS, sha, seed, seat) for sha in EXAMINERS.values()
             for seed in seeds for seat in (0, 1)]
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(L.one, jobs))
    errors = [r for r in rows if r.get("error")]

    cells = {}
    for name, sha in EXAMINERS.items():
        comp = cluster_margins(rows, key, sha)
        base = cluster_margins(rows, CHASSIS, sha)
        shared = sorted(set(comp) & set(base))
        diff = [comp[s] - base[s] for s in shared]
        sd = statistics.stdev(diff) if len(diff) > 1 else None
        cells[name] = {
            "examiner": sha, "clusters": len(shared),
            "composite_margin_median": round(statistics.median(comp[s] for s in shared)),
            "chassis_margin_median": round(statistics.median(base[s] for s in shared)),
            "gain_over_chassis_median": round(statistics.median(diff)) if diff else None,
            "cluster_sd": round(sd, 1) if sd is not None else None,
            "se": round(sd / len(diff) ** 0.5, 1) if sd is not None and diff else None,
            "composite_wins_clusters": sum(1 for s in shared if comp[s] > 0),
            "composite_loses_clusters": sum(1 for s in shared if comp[s] < 0),
            "per_cluster_composite": {str(s): round(comp[s]) for s in shared},
        }
        cells[name]["verdict"] = ("WIN" if cells[name]["composite_wins_clusters"] == len(shared)
                                  and cells[name]["composite_margin_median"] > 0 else
                                  "LOSS" if cells[name]["composite_margin_median"] < 0 else "MIXED")
    return {"card": CARD, "candidate": key, "chassis": CHASSIS, "donor": donor_sha,
            "takeover_step": TAKEOVER_STEP, "seeds": [seeds[0], seeds[-1]],
            "games": len(jobs), "errors": len(errors), "error_rows": errors[:4],
            "cells": cells}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=("build", "selftest", "measure"))
    ap.add_argument("--seed", type=int, default=8020)
    ap.add_argument("--seeds", default="8020-8027")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out")
    ap.add_argument("--donor", default=DONOR,
                    help="staged payload sha12 to hand the last ten days to; changing it changes the "
                         "candidate, so the preregistered run keeps the default and any other donor "
                         "is reported as exploratory")
    args = ap.parse_args()

    key = build(args.donor)
    if args.stage == "build":
        print(json.dumps({"candidate": key, "chassis": CHASSIS, "donor": DONOR,
                          "takeover_step": TAKEOVER_STEP, "donor": args.donor,
                          "path": str(L.PAYLOADS / f"{key}.py")}, indent=1))
        return 0
    if args.stage == "selftest":
        return selftest(key, args.seed)
    lo, hi = (int(x) for x in args.seeds.split("-"))
    doc = measure(key, list(range(lo, hi + 1)), args.workers, args.donor)
    beats = [n for n, c in doc["cells"].items() if c["verdict"] == "WIN"]
    doc["g2_beats_every_examiner"] = len(beats) == len(doc["cells"])
    doc["g2_cells_won"] = beats
    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False),
                                          encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("candidate", "donor", "games", "errors",
                                          "g2_beats_every_examiner")}, indent=1))
    for name, c in doc["cells"].items():
        print(f"{name:<17} 复合中位 {c['composite_margin_median']:>8} 底盘对它 "
              f"{c['chassis_margin_median']:>8} 增益 {str(c['gain_over_chassis_median']):>7} "
              f"{c['composite_wins_clusters']}胜{c['composite_loses_clusters']}负/"
              f"{c['clusters']}簇  {c['verdict']}")
    return 2 if doc["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
