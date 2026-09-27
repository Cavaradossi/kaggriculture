"""Gates G1 and G2 of CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927: spend our own fertilizer, then price it.

The candidate is the shipped in-slot package with one rule added: an acting unit that stands on a plant it
could feed, carries a fertilizer unit, and would win more from the extra units than that unit fetches at the
price posted on that turn, spends the turn feeding instead. Feeding is only considered on a tile watered
that day, because the engine pays the bonus only on watered days.

The base is the composite rebuilt by takeover.py, whose staged hash is d84bb60b0547, the member main.py of
submission 56575557. Three arms differ in what the rule may touch:

    replace_any  arm A: retarget whatever the tape chose                       (recorded negative)
    idle_only    arm B1: only a unit the tape left with no verb, standing where it is
    idle_move    arm B2: as B1, and an idle carrier may also step onto an adjacent plant

    python fertilizer_rule.py build --arm idle_only         # stage the arm, print its sha12
    python fertilizer_rule.py selftest --arm idle_move --seed 8020
    python fertilizer_rule.py census --arm idle_only --seeds 8750-8757   # how much of the bound is reached
    python fertilizer_rule.py measure --arm idle_only --seeds 8750-8757 --workers 8 --out G2.json

measure plays the arm, the base, and the base staged under a second name, so the reading the instrument
gives for a change of zero is reported next to the arm's own gain rather than assumed.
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
ARMS = ("idle_only", "idle_move", "replace_any")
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
_IDLE_ONLY = %(idle_only)s
_STEP_ONTO = %(step_onto)s
_ENABLED = %(enabled)s
_STEP_DELTA = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}
_SAFE_PASS = {"farmer": ["PASS"], "hands": [], "market": []}
_TELEMETRY = {"turns": 0, "fires": 0, "no_target_turns": 0, "base_error": None,
              "rule_errors": 0, "targets_seen": 0, "blocked_busy": 0,
              "walks_seen": 0, "walks_onto": 0}


def _load_base():
    module = _types.ModuleType("fertilizer_base")
    module.__file__ = "fertilizer_base.py"
    _sys.modules["fertilizer_base"] = module
    exec(compile(_BASE_BYTES.decode("utf-8"), "fertilizer_base", "exec"), module.__dict__)
    return module.agent


_BASE_AGENT = _load_base()


def _plant_worth_feeding(tile, prices, day):
    crop_data = _MAX_YIELD.get(tile.get("crop"))
    if crop_data is None or not tile.get("watered_today"):
        return 0.0
    if int(tile.get("fertilized_until_day", -1)) >= day + 1:
        return 0.0
    bonus = min(_COVERED_DAYS, crop_data - int(tile.get("yield_units") or 0))
    if bonus <= 0:
        return 0.0
    value = bonus * float(prices.get(tile["crop"]) or 0)
    return value if value > float(prices.get("FERTILIZER") or 0) else 0.0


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


def _idle(verb):
    """A unit the tape was not using this turn: no verb at all, or an explicit PASS."""
    if not verb:
        return True
    if isinstance(verb, str):
        return verb == "PASS"
    return isinstance(verb, list) and (not verb or verb[0] == "PASS")


def _adjacent_targets(farm, positions, inventories, prices, day):
    """Idle units carrying fertiliser that stand next to a plant worth feeding."""
    tiles = farm.get("tiles") or []
    found = []
    for index, position in enumerate(positions):
        if not position or index == 0:
            continue                      # the farmer's own verb list is one slot shorter in practice
        carrying = ((inventories[index] if index < len(inventories) else {}) or {})
        if int(carrying.get("FERTILIZER") or 0) <= 0:
            continue
        best = None
        for direction, (dx, dy) in _STEP_DELTA.items():
            x, y = position[0] + dx, position[1] + dy
            if not (0 <= y < len(tiles)) or not (0 <= x < len(tiles[y])):
                continue
            tile = tiles[y][x]
            value = _plant_worth_feeding(tile, prices, day) if isinstance(tile, dict) else 0.0
            if value and (best is None or value > best[1]):
                best = (direction, value)
        if best:
            found.append((index, best[0]))
    return found


def _retarget(action, index, verb=None):
    farmer = action.get("farmer")
    hands = action.get("hands")
    verb = verb or ["FERTILIZE"]
    if _IDLE_ONLY and not _idle(farmer if index == 0 else (hands or [])[index - 1]
                                if isinstance(hands, list) and index - 1 < len(hands) else None):
        return False
    if index == 0:
        if not isinstance(farmer, list) or farmer == verb:
            return False
        action["farmer"] = list(verb)
        return True
    if not isinstance(hands, list) or index - 1 >= len(hands):
        return False
    slot = hands[index - 1]
    if not isinstance(slot, list) or slot == verb:
        return False
    action["hands"] = [list(slot) for slot in hands]
    action["hands"][index - 1] = list(verb)
    return True


def agent(observation, configuration=None):
    _TELEMETRY["turns"] += 1
    try:
        action = _BASE_AGENT(observation, configuration)
    except Exception as exc:
        _TELEMETRY["base_error"] = repr(exc)[:160]
        return dict(_SAFE_PASS)
    try:
        if not _ENABLED:
            return action
        if not isinstance(action, dict):
            return action
        seat = int(observation.get("player", 0) or 0)
        farms = observation.get("farms") or []
        if len(farms) <= seat:
            return action
        farm = farms[seat]
        private = observation.get("private") or {}
        targets = _targets(farm, private.get("inventories") or [],
                           (observation.get("market") or {}).get("prices") or {},
                           int(observation.get("day", 0) or 0))
        _TELEMETRY["targets_seen"] += len(targets)
        for index, _ in targets:
            if _retarget(action, index):
                _TELEMETRY["fires"] += 1
                return action
        _TELEMETRY["blocked_busy"] += len(targets)
        if _STEP_ONTO:
            positions = [farm.get("farmer")] + list(farm.get("hands") or [])
            prices = (observation.get("market") or {}).get("prices") or {}
            inventories = private.get("inventories") or []
            day = int(observation.get("day", 0) or 0)
            adjacent = _adjacent_targets(farm, positions, inventories, prices, day)
            _TELEMETRY["walks_seen"] += len(adjacent)
            for index, direction in adjacent:
                if _retarget(action, index, verb=[direction]):
                    _TELEMETRY["walks_onto"] += 1
                    return action
        _TELEMETRY["no_target_turns"] += 1
    except Exception as exc:
        _TELEMETRY["rule_errors"] += 1
        _TELEMETRY["last_rule_error"] = repr(exc)[:160]
        return action
    return action


agent.telemetry = _TELEMETRY
'''


def build(arm: str = "idle_only", enabled: bool = True) -> str:
    base = T.build()
    if arm not in ARMS:
        raise SystemExit(f"unknown arm {arm}")
    source = RULE_TEMPLATE % {"card": CARD, "idle_only": arm != "replace_any",
                              "step_onto": arm == "idle_move", "enabled": enabled,
                              "blob": base64.b64encode(zlib.compress(
                                  (L.PAYLOADS / f"{base}.py").read_bytes(), 9)).decode("ascii")}
    key = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
    path = L.PAYLOADS / f"{key}.py"
    if not path.exists():
        path.write_text(source, encoding="utf-8", newline="\n")
    return key


def stage_copy(key: str, suffix: str) -> str:
    """The same bytes staged under a second name, which is what a control has to be."""
    copy = f"{key}{suffix}"
    path = L.PAYLOADS / f"{copy}.py"
    if not path.exists():
        path.write_bytes((L.PAYLOADS / f"{key}.py").read_bytes())
    return copy


def load_agent(key: str):
    return L.load(L.resolve(key), "FERTILIZER_RULE_probe")


def run_one(key: str, examiner: str, seed: int) -> dict:
    """One season of the arm against one examiner, with the rule's own counters attached."""
    from kaggle_environments import make
    import contextlib
    import io
    candidate = load_agent(key)
    other = load_agent(EXAMINERS[examiner])
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run([candidate.agent, other.agent])
    return {
        "seed": seed,
        "telemetry": dict(getattr(candidate.agent, "telemetry", {}) or {}),
        "cash": [int(farm["money"]) for farm in env.steps[-1][0]["observation"]["farms"]],
        "reward": [round(float(env.steps[-1][seat].get("reward") or 0.0), 1) for seat in (0, 1)],
        "steps": len(env.steps),
        "errors": [step[seat].get("error") for step in env.steps for seat in (0, 1)
                   if step[seat].get("error")][:3],
    }


def census(key: str, examiner: str, seeds, workers: int) -> dict:
    """How much of the G0 bound a rule restricted to this arm can actually reach."""
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        games = list(pool.map(run_one, [key] * len(seeds), [examiner] * len(seeds), seeds))
    count = lambda name: statistics.fmean(g["telemetry"].get(name, 0) for g in games)
    return {"card": CARD, "arm": key, "examiner": examiner, "seeds": [seeds[0], seeds[-1]],
            "seasons": len(games),
            "per_season": {name: round(count(name), 1) for name in
                           ("turns", "targets_seen", "fires", "blocked_busy",
                            "walks_seen", "walks_onto", "no_target_turns", "rule_errors")},
            "cash_mean": round(statistics.fmean(sum(g["cash"]) / 2 for g in games), 1),
            "errors": [g["errors"] for g in games if g["errors"]],
            "telemetry_from": "the rule's own counters, read from the loaded module after the season"}


def selftest(key: str, seed: int) -> int:
    """One game: the rule has to fire, the base has to keep serving, and nothing may error."""
    game = run_one(key, "ahmed_v53", seed)
    tele = game["telemetry"]
    print(json.dumps(game, indent=1))
    if abs(game["cash"][0] - game["reward"][0]) > 0.5:
        print("reward does not equal final cash", file=sys.stderr)
        return 2
    if tele.get("base_error") or game["errors"] or tele.get("rule_errors"):
        print("ERRORS PRESENT", file=sys.stderr)
        return 2
    if not tele.get("fires"):
        print("the fertilizer rule never fired - this arm cannot reach a target", file=sys.stderr)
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


def paired_cash(rows, package, other) -> dict:
    """Cash of one package per (seed, seat), read from the games it played against a reference."""
    cells = {}
    for row in rows:
        if row.get("error") or {row["left"], row["right"]} != {package, other}:
            continue
        if row.get("bad"):
            raise SystemExit(f"illegal action {package} vs {other} seed {row['seed']} seat {row['seat']}")
        ours = row["cash"][0 if (row["seat"] == 0) == (row["left"] == package) else 1]
        cells[(row["seed"], row["seat"])] = ours
    return cells


def measure(key: str, seeds, workers: int) -> dict:
    """Play the arm, the shipped base, and the base staged under a second name.

    The third pass is the same bytes as the second, so whatever it reads as a gain is the
    floor of this instrument rather than a property of the arm.
    """
    base = build_base_key()
    base_copy = stage_copy(base, "_copy")
    rows = []
    for examiner in EXAMINERS.values():
        rows += play(key, examiner, seeds, workers)
        rows += play(base, examiner, seeds, workers)
        rows += play(base_copy, examiner, seeds, workers)
    cells = {}
    for name, examiner in EXAMINERS.items():
        candidate = cluster_margins(rows, key, examiner)
        reference = cluster_margins(rows, base, examiner)
        copied = paired_cash(rows, base_copy, examiner)
        original = paired_cash(rows, base, examiner)
        shared = sorted(set(copied) & set(original))
        differences = [copied[k] - original[k] for k in shared]
        cells[name] = {
            "candidate_vs_shipped_base": edge(candidate, reference),
            "same_bytes_floor": edge(cluster_margins(rows, base_copy, examiner), reference),
            "reproducibility_check": {
                "cells": len(shared),
                "mean_gain": round(statistics.fmean(differences), 1) if differences else None,
                "max_abs_difference": max((abs(v) for v in differences), default=None),
            },
        }
    return {"card": CARD, "candidate": key, "shipped_base": base, "base_copy": base_copy,
            "seeds": [seeds[0], seeds[-1]], "games": len(rows), "cells": cells,
            "note": "same_bytes_floor is the shipped base measured against a byte-identical copy of "
                    "itself, so it is the reading this instrument gives for a change of zero; an arm "
                    "only counts if its gain moves further from zero than that, by more than two "
                    "standard errors of the difference"}


def build_base_key() -> str:
    return T.build()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("build", "selftest", "census", "measure"))
    parser.add_argument("--seed", type=int, default=8020)
    parser.add_argument("--seeds", default="8740-8747")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--examiner", default="melon_chassis", choices=tuple(EXAMINERS),
                        help="which frozen examiner plays the other seat in selftest and census")
    parser.add_argument("--arm", default="idle_only", choices=ARMS,
                        help="idle_only may only use a turn the tape was wasting; replace_any is arm A, "
                             "kept so the recorded negative can be reproduced")
    parser.add_argument("--rule-off", action="store_true",
                        help="build the same wrapper with the rule switched off, for the gate G1 no-op proof")
    parser.add_argument("--out")
    args = parser.parse_args()

    key = build(args.arm, enabled=not args.rule_off)
    if args.stage == "build":
        print(json.dumps({"candidate": key, "arm": args.arm, "rule_off": args.rule_off,
                          "shipped_base": build_base_key(),
                          "chassis": T.CHASSIS, "path": str(L.PAYLOADS / f"{key}.py")}, indent=1))
        return 0
    if args.stage == "selftest":
        return selftest(key, args.seed)
    lo, hi = (int(value) for value in args.seeds.split("-"))
    seeds = list(range(lo, hi + 1))
    if args.stage == "census":
        doc = census(key, args.examiner, seeds, args.workers)
    else:
        doc = measure(key, seeds, args.workers)
    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    cells = doc.get("cells")
    if not cells:
        print(json.dumps(doc, indent=1, ensure_ascii=False))
        return 0
    for name, cell in cells.items():
        gain = cell["candidate_vs_shipped_base"] or {}
        floor = cell["same_bytes_floor"] or {}
        print("%-18s gain %9s se %7s %s/%s clusters   floor %8s   repro %8s"
              % (name, gain.get("mean_gain"), gain.get("se"), gain.get("wins"), gain.get("clusters"),
                 floor.get("mean_gain"), cell["reproducibility_check"]["mean_gain"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
