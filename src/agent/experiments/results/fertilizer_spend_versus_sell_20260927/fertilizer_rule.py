"""Gates G1 and G2 of CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927: spend our own fertilizer, then price it.

The candidate is the shipped in-slot package with one rule added: an acting unit that is standing on a
plant it could feed, and is carrying a fertilizer unit, spends the turn feeding it instead of whatever the
tape had chosen, provided the units that feeding can win are worth more than the unit would fetch at the
price posted on that turn. Feeding is only considered on a tile that was watered that day, because the
engine pays the bonus only on watered days.

The base is the composite rebuilt by takeover.py, whose staged hash is d84bb60b0547, the member main.py of
submission 56575557. The control is that candidate copied under a different name, which is what turns the
first-loaded advantage into a measured floor instead of an assumption.

    python fertilizer_rule.py build                       # stage the candidate, print its sha12
    python fertilizer_rule.py selftest --seed 8020        # prove the rule actually fires
    python fertilizer_rule.py measure --seeds 8740-8747 --workers 10 --out G2_paired.json

Arm A only, deliberately: no unit is redirected onto a tile it was not already standing on, so the rule
costs at most one action per application and cannot lengthen a turn. If it fires too rarely to matter,
that is a finding about reachability, and the redirect arm needs its own preregistration.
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

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import takeover as T                                     # noqa: E402
import oss_ladder as L                                   # noqa: E402

CARD = "CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927"
EXAMINERS = T.EXAMINERS
RULE_TEMPLATE = '''"""Self-developed fertilizer arm A on top of the shipped composite (%(card)s).

The base package is carried as its own bytes and executed into its own module namespace, so nothing here
shares globals with it. The base action is taken first and then, at most, one acting unit is retargeted to
FERTILIZE. Every failure path returns the base action untouched.
"""
import base64 as _base64
import sys as _sys
import types as _types
import zlib as _zlib

_BASE_BYTES = _zlib.decompress(_base64.b64decode(%(blob)r))
_MAX_YIELD = {"WHEAT": 6, "CARROT": 4, "TOMATO": 4, "STRAWBERRY": 4, "MELON": 6}
_COVERED_DAYS = 3
_SAFE_PASS = {"farmer": ["PASS"], "hands": [], "market": []}
_TELEMETRY = {"turns": 0, "fires": 0, "no_target_turns": 0, "base_error": None}


def _load_base():
    module = _types.ModuleType("fertilizer_base")
    module.__file__ = "fertilizer_base.py"
    _sys.modules["fertilizer_base"] = module
    exec(compile(_BASE_BYTES.decode("utf-8"), "fertilizer_base", "exec"), module.__dict__)
    return module.agent


_BASE_AGENT = _load_base()


def _targets(farm, inventories, prices, day):
    """Acting units that stand on a watered plant which is short of its cap and not already fed."""
    found = []
    tiles = farm.get("tiles") or []
    positions = [farm.get("farmer")] + list(farm.get("hands") or [])
    for index, position in enumerate(positions):
        if not position:
            continue
        carrying = ((inventories[index] if index < len(inventories) else {}) or {})
        if int(carrying.get("FERTILIZER") or 0) <= 0:
            continue
        x, y = int(position[0]), int(position[1])
        if not (0 <= y < len(tiles)) or not (0 <= x < len(tiles[y])):
            continue
        tile = tiles[y][x]
        if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
            continue
        crop = tile.get("crop")
        ceiling = _MAX_YIELD.get(crop)
        if ceiling is None or not tile.get("watered_today"):
            continue
        if int(tile.get("fertilized_until_day", -1)) >= day + 1:
            continue
        bonus = min(_COVERED_DAYS, ceiling - int(tile.get("yield_units") or 0))
        if bonus <= 0:
            continue
        if bonus * float(prices.get(crop) or 0) <= float(prices.get("FERTILIZER") or 0):
            continue
        found.append((index, bonus * float(prices.get(crop) or 0)))
    return sorted(found, key=lambda item: -item[1])


def _retarget(action, index):
    farmer = action.get("farmer")
    hands = action.get("hands")
    if index == 0:
        if not isinstance(farmer, list) or farmer == ["FERTILIZE"]:
            return False
        action["farmer"] = ["FERTILIZE"]
        return True
    if not isinstance(hands, list) or index - 1 >= len(hands):
        return False
    slot = hands[index - 1]
    if not isinstance(slot, list) or slot == ["FERTILIZE"]:
        return False
    action["hands"] = [list(slot) for slot in hands]
    action["hands"][index - 1] = ["FERTILIZE"]
    return True


def agent(observation, configuration=None):
    _TELEMETRY["turns"] += 1
    try:
        action = _BASE_AGENT(observation, configuration)
    except Exception as exc:
        _TELEMETRY["base_error"] = repr(exc)[:160]
        return dict(_SAFE_PASS)
    try:
        if not isinstance(action, dict):
            return action
        seat = int(observation.get("player", 0) or 0)
        farms = observation.get("farms") or []
        if len(farms) <= seat:
            return action
        private = observation.get("private") or {}
        targets = _targets(farms[seat], private.get("inventories") or [],
                           (observation.get("market") or {}).get("prices") or {},
                           int(observation.get("day", 0) or 0))
        for index, _ in targets:
            if _retarget(action, index):
                _TELEMETRY["fires"] += 1
                return action
        _TELEMETRY["no_target_turns"] += 1
    except Exception:
        return action
    return action


agent.telemetry = _TELEMETRY
'''


def build() -> str:
    base = T.build()
    source = RULE_TEMPLATE % {"card": CARD,
                              "blob": base64.b64encode(zlib.compress(
                                  (L.PAYLOADS / f"{base}.py").read_bytes(), 9)).decode("ascii")}
    key = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
    path = L.PAYLOADS / f"{key}.py"
    if not path.exists():
        path.write_text(source, encoding="utf-8", newline="\n")
    return key


def load_agent(key: str):
    return L.load(L.resolve(key), "FERTILIZER_RULE_probe")


def selftest(key: str, seed: int) -> int:
    """One game: the rule has to fire, the base has to keep serving, and nothing may error."""
    from kaggle_environments import make
    import contextlib
    import io
    candidate = load_agent(key)
    other = load_agent(EXAMINERS["ahmed_v53"])
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run([candidate.agent, other.agent])
    tele = dict(getattr(candidate.agent, "telemetry", {}) or {})
    cash = [int(farm["money"]) for farm in env.steps[-1][0]["observation"]["farms"]]
    errors = [step[seat].get("error") for step in env.steps for seat in (0, 1)
              if step[seat].get("error")]
    print(json.dumps({"seed": seed, "telemetry": tele, "cash": cash,
                      "reward": [round(float(env.steps[-1][seat].get("reward") or 0.0), 1)
                                 for seat in (0, 1)],
                      "steps": len(env.steps), "errors": errors[:3]}, indent=1))
    if abs(cash[0] - float(env.steps[-1][0].get("reward") or 0.0)) > 0.5:
        print("reward does not equal final cash", file=sys.stderr)
        return 2
    if tele.get("base_error") or errors:
        print("ERRORS PRESENT", file=sys.stderr)
        return 2
    if not tele.get("fires"):
        print("the fertilizer rule never fired - arm A cannot reach a target", file=sys.stderr)
        return 2
    return 0


def play(key: str, examiner: str, seeds, workers: int) -> list:
    jobs = [(key, examiner, seed, seat) for seed in seeds for seat in (0, 1)]
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(L.one, jobs))


def cluster_margins(rows, left, right) -> dict:
    per = {}
    for row in rows:
        if row.get("error") or {row["left"], row["right"]} != {left, right}:
            continue
        if row.get("bad"):
            raise SystemExit(f"illegal action {left} vs {right} seed {row['seed']} seat {row['seat']}")
        same = (row["seat"] == 0) == (row["left"] == left)
        ours, theirs = (row["cash"][0], row["cash"][1]) if same else (row["cash"][1], row["cash"][0])
        per.setdefault(row["seed"], []).append(ours - theirs)
    return {int(seed): sum(values) / len(values) for seed, values in sorted(per.items())}


def edge(candidate_margins, reference_margins):
    shared = sorted(set(candidate_margins) & set(reference_margins))
    differences = [candidate_margins[seed] - reference_margins[seed] for seed in shared]
    if not differences:
        return None
    sd = statistics.stdev(differences) if len(differences) > 1 else 0.0
    se = sd / len(differences) ** 0.5
    mean_value = statistics.fmean(differences)
    return {"clusters": len(shared), "mean_gain": round(mean_value, 1),
            "median_gain": round(statistics.median(differences), 1), "se": round(se, 1),
            "wins": sum(1 for value in differences if value > 0),
            "losses": sum(1 for value in differences if value < 0),
            "clears_500": bool(abs(mean_value) > 500.0),
            "clears_two_standard_errors": bool(se and abs(mean_value) > 2 * se),
            "per_cluster": {str(seed): round(value) for seed, value in zip(shared, differences)}}


def measure(key: str, control: str, seeds, workers: int) -> dict:
    rows = []
    base = build_base_key()
    for examiner in EXAMINERS.values():
        rows += play(key, examiner, seeds, workers)
        rows += play(control, examiner, seeds, workers)
        rows += play(base, examiner, seeds, workers)
    cells = {}
    for name, examiner in EXAMINERS.items():
        candidate = cluster_margins(rows, key, examiner)
        reference = cluster_margins(rows, base, examiner)
        control_edge = edge(cluster_margins(rows, control, examiner), reference)
        cells[name] = {"candidate_vs_shipped_base": edge(candidate, reference),
                       "same_bytes_control": control_edge}
    return {"card": CARD, "candidate": key, "control": control, "base": build_base_key(),
            "seeds": [seeds[0], seeds[-1]], "games": len(rows), "cells": cells,
            "note": "the control is the candidate staged under a second name; its edge against the same "
                    "reference is the floor this measurement has to clear, because the first file loaded "
                    "into a game keeps a small advantage"}


def build_base_key() -> str:
    return T.build()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("build", "selftest", "measure"))
    parser.add_argument("--seed", type=int, default=8020)
    parser.add_argument("--seeds", default="8740-8747")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--out")
    args = parser.parse_args()

    key = build()
    if args.stage == "build":
        print(json.dumps({"candidate": key, "shipped_base": build_base_key(),
                          "chassis": T.CHASSIS, "path": str(L.PAYLOADS / f"{key}.py")}, indent=1))
        return 0
    if args.stage == "selftest":
        return selftest(key, args.seed)
    lo, hi = (int(value) for value in args.seeds.split("-"))
    control = key + "_control"     # staged copy, same bytes, a different name
    path = L.PAYLOADS / f"{control}.py"
    if not path.exists():
        path.write_bytes((L.PAYLOADS / f"{key}.py").read_bytes())
    doc = measure(key, control, list(range(lo, hi + 1)), args.workers)
    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    for name, cell in doc["cells"].items():
        gain = cell["candidate_vs_shipped_base"] or {}
        floor = cell["same_bytes_control"] or {}
        print("%-18s gain %9s se %8s %s/%s clusters   floor %8s"
              % (name, gain.get("mean_gain"), gain.get("se"), gain.get("wins"), gain.get("clusters"),
                 floor.get("mean_gain")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
