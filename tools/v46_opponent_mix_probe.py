"""Instrumentation census for CARD-V46-OPPONENT-MIX-DIFFERENTIATION.

Measures, on the frozen V46 chassis:

  (a) whether the opponent's publicly revealed crop mix is non-constant across
      seeds and opponents at the candidate decision points;
  (b) whether our realised unit price for a crop is measurably lower when the
      opponent is heavy in that same crop, with a consistent sign;
  (c) whether the parent's crop choice at those points is even variable.

This stage runs no candidate and consumes no outcome-bearing gate seeds beyond
the preregistered instrumentation block. It is a census, not a promotion test.

Run with PYTHONHASHSEED=0 already set in the environment so that V46's
string-hash-dependent ordering is reproducible.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# The frozen chassis and most opponent sources are gitignored local assets that
# live only in the main checkout, never inside a worktree. Resolve them from an
# explicit asset root so this tool also runs from an isolated worktree.
DEFAULT_ASSET_ROOT = Path(r"D:\project\Kaggriculture\.research")

V46_SHA256 = "735c370383b70d3bf3aac792f2c147e0afc99166fc9f253ede10e8a030acedb6"

# relative to the asset root
OPPONENTS_REL = {
    "V45": "h5_vs_v45/v45_main.py",
    "PIPE7": "tmp/pipe7_src/main.py",
}
# git-tracked fixtures live inside whichever checkout runs the tool
OPPONENTS_TRACKED = {
    "KING": "tests/fixtures/opponents/king-buy30-sell25/main.py",
}

DECISION_STEPS = (144, 216, 288, 432)  # day 6, 9, 12, 18
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")

WRAPPER = '''

# --- instrumentation wrapper (tools/v46_opponent_mix_probe.py) ---
_MIX_PARENT = agent
_MIX_SNAPSHOTS = []
_MIX_SALES = []
_MIX_CTX = {"seed": None, "opponent": None, "seat": None}


def _crop_hist(farm):
    hist = {}
    for row in (farm.get("tiles") or []):
        for tile in row:
            if not isinstance(tile, dict):
                continue
            crop = tile.get("crop")
            name = None
            if isinstance(crop, dict):
                name = crop.get("name")
            elif isinstance(crop, str):
                name = crop
            if name:
                hist[name] = hist.get(name, 0) + 1
    return hist


def agent(observation, configuration=None):
    try:
        step = int(observation.get("step", -1))
        me = int(observation.get("player", 0))
        farms = observation.get("farms") or []
        opp_farm = farms[1 - me] if len(farms) > 1 - me else {}
        own_farm = farms[me] if len(farms) > me else {}
        if step in _DECISION_STEPS:
            _MIX_SNAPSHOTS.append({
                "seed": _MIX_CTX.get("seed"),
                "opponent": _MIX_CTX.get("opponent"),
                "seat": me,
                "step": step,
                "opponent_crops": _crop_hist(opp_farm),
                "own_crops": _crop_hist(own_farm),
                "own_money": own_farm.get("money"),
                "opp_money": opp_farm.get("money"),
                "prices": dict((observation.get("market") or {}).get("prices") or {}),
            })
    except Exception:
        pass
    action = _MIX_PARENT(observation, configuration)
    try:
        prices = (observation.get("market") or {}).get("prices") or {}
        for order in (action.get("market") or []):
            if order and order[0] == "SELL" and len(order) >= 3:
                product, qty = order[1], order[2]
                _MIX_SALES.append({
                    "seed": _MIX_CTX.get("seed"),
                    "opponent": _MIX_CTX.get("opponent"),
                    "seat": me,
                    "step": int(observation.get("step", -1)),
                    "product": product,
                    "qty": qty,
                    "quoted_price": prices.get(product),
                })
    except Exception:
        pass
    return action


agent.telemetry = getattr(_MIX_PARENT, "telemetry", None)
'''


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_agent(path: Path, modname: str):
    path = Path(path)
    spec = importlib.util.spec_from_file_location(modname, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod.agent


def build_probe_agent(out_dir: Path, asset_root: Path):
    """Write the wrapped chassis OUTSIDE the tracked tree.

    The generated file is a full copy of the frozen V46 source (license
    UNVERIFIED), so it must never be committed. It belongs in the gitignored
    local asset tree next to the chassis it was derived from.
    """
    src = V46_SOURCE.read_text(encoding="utf-8")
    text = src + WRAPPER.replace("_DECISION_STEPS", repr(DECISION_STEPS))
    gen_dir = asset_root / "mix_probe"
    gen_dir.mkdir(parents=True, exist_ok=True)
    path = gen_dir / "v46_mix_probe_agent.py"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def run_pair(agent_a, agent_b, seed, ctx_a, ctx_b, setter_a, setter_b):
    from kaggle_environments import make
    setter_a(ctx_a)
    setter_b(ctx_b)
    env = make("kaggriculture", configuration={"seed": seed})
    env.run([agent_a, agent_b])
    st = env.state
    return {
        "seed": seed,
        "status": [str(getattr(s, "status", None)) for s in st],
        "reward": [float(getattr(s, "reward", 0.0) or 0.0) for s in st],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", default="6340-6343")
    ap.add_argument("--opponents", default="V45,PIPE7,KING")
    ap.add_argument("--out-dir", default=str(ROOT / "src" / "agent" / "experiments"
                                             / "results" / "v46_opponent_mix_differentiation"))
    ap.add_argument("--asset-root", default=str(DEFAULT_ASSET_ROOT),
                    help="root of the gitignored local agent assets")
    args = ap.parse_args()

    asset_root = Path(args.asset_root)
    V46_SOURCE = asset_root / "jaxa_vs_v46" / "v46_main.py"
    OPPONENTS = {k: asset_root / v for k, v in OPPONENTS_REL.items()}
    OPPONENTS.update({k: ROOT / v for k, v in OPPONENTS_TRACKED.items()})
    globals()["V46_SOURCE"] = V46_SOURCE
    globals()["OPPONENTS"] = OPPONENTS

    actual = sha256(V46_SOURCE)
    if actual != V46_SHA256:
        print(json.dumps({"error": "V46 source hash mismatch",
                          "expected": V46_SHA256, "actual": actual}, indent=2))
        return 1

    lo, hi = args.seeds.split("-")
    seeds = list(range(int(lo), int(hi) + 1))
    opponents = [o.strip() for o in args.opponents.split(",") if o.strip()]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    probe_path = build_probe_agent(out_dir, asset_root)

    probe_agent = load_agent(probe_path, "v46_mix_probe")
    ns = {"snaps": [], "sales": []}
    # reach into the generated module globals through the function's module
    mod = sys.modules["v46_mix_probe"]
    mod._MIX_SNAPSHOTS = ns["snaps"]
    mod._MIX_SALES = ns["sales"]

    opp_agents = {}
    for name in opponents:
        p = OPPONENTS.get(name)
        if p is None or not Path(p).is_file():
            print(json.dumps({"error": f"opponent source missing: {name}"}, indent=2))
            return 1
        opp_agents[name] = load_agent(p, f"opp_{name}")

    games = []
    for name in opponents:
        for seed in seeds:
            mod._MIX_CTX.update({"seed": seed, "opponent": name, "seat": 0})
            r0 = run_pair(probe_agent, opp_agents[name], seed,
                          {"seed": seed, "opponent": name, "seat": 0}, None,
                          lambda c: mod._MIX_CTX.update(c), lambda c: None)
            r0["opponent"] = name
            r0["probe_seat"] = 0
            games.append(r0)

            mod._MIX_CTX.update({"seed": seed, "opponent": name, "seat": 1})
            r1 = run_pair(opp_agents[name], probe_agent, seed,
                          None, {"seed": seed, "opponent": name, "seat": 1},
                          lambda c: None, lambda c: mod._MIX_CTX.update(c))
            r1["opponent"] = name
            r1["probe_seat"] = 1
            games.append(r1)

    result = {
        "card_id": "CARD-V46-OPPONENT-MIX-DIFFERENTIATION",
        "stage": "instrumentation",
        "v46_source_sha256": actual,
        "probe_agent_sha256": sha256(probe_path),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "seeds": seeds,
        "opponents": opponents,
        "decision_steps": list(DECISION_STEPS),
        "games": games,
        "snapshots": ns["snaps"],
        "sales": ns["sales"],
    }
    (out_dir / "instrumentation.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "games": len(games),
        "snapshots": len(ns["snaps"]),
        "sales": len(ns["sales"]),
        "crashes": sum(1 for g in games if any(s != "DONE" for s in g["status"])),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
