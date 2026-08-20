#!/usr/bin/env python3
"""Teacher-gap smoke for D.1.

Builds a time-expanded teacher plan against a small set of deterministic
scripted opponents, then compares that plan to the production-continuation
baseline on the same seed/opponent pairs. This is an offline research smoke,
not a release gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import glob
from typing import Any, Callable, Dict, Iterable, List, Mapping, Sequence, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.day_boundary_compiler import PRODUCTION_CONTINUATION  # noqa: E402
from tools.day_boundary_compiler import option_names  # noqa: E402
from tools.scripted_opponents import available_archetypes, make_scripted_opponent  # noqa: E402
from tools.time_expanded_plan_compiler import (  # noqa: E402
    DPNode,
    EngineTransition,
    TimeExpandedCompiler,
    run_engine_plan,
)


def _parse_seeds(raw: str) -> Tuple[int, ...]:
    out = []
    for token in str(raw).split(","):
        token = token.strip()
        if token:
            out.append(int(token))
    return tuple(out)


def _parse_opponents(raw: str) -> Tuple[str, ...]:
    if raw == "all":
        return available_archetypes()
    return tuple(token for token in raw.split(",") if token)


def _offload_opponent_factory(name: str):
    def factory():
        return make_scripted_opponent(name)

    return factory


def _live_pool() -> List[Tuple[str, int, list]]:
    pat = os.path.join(ROOT, "replay", "reference", "top-live", "episodes", "*.json")
    out = []
    for path in sorted(glob.glob(pat)):
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        steps = doc.get("steps") or []
        if not steps:
            continue
        cfg = doc.get("configuration") or {}
        seed = cfg.get("seed")
        if seed is None:
            eid = doc.get("id") or os.path.basename(path)
            seed = int(hashlib.sha256(str(eid).encode("utf-8")).hexdigest()[:8], 16) % (2 ** 31)
        out.append((str(doc.get("id") or os.path.basename(path)), int(seed), steps))
    return out


def _live_replay_agent(steps: Sequence[Any], seat: int):
    n = len(steps)

    def agent(obs, _config):
        step = int((obs or {}).get("step", 0))
        if 0 <= step < n:
            row = steps[step]
            if isinstance(row, list) and seat < len(row):
                action = row[seat].get("action")
                if isinstance(action, dict):
                    return action
        return {"farmer": ["PASS"], "hands": [], "market": []}

    return agent


def compile_teacher(seed: int, opponent_name: str, days: Sequence[int], beam: int):
    compiler = TimeExpandedCompiler(
        search_days=days,
        options=option_names(),
        transition=EngineTransition(seed=int(seed), opponent_factory=_offload_opponent_factory(opponent_name), candidate_first=True),
        beam_width=int(beam),
    )
    return compiler.run(DPNode(day=int(days[0]), state_key="root"), resume=False)


def compare_teacher_vs_control(seed: int, opponent_factory: Callable[[], Callable[[Mapping[str, Any], Any], Mapping[str, Any]]], teacher_plan: Sequence[Tuple[int, str]], candidate_first: bool = True):
    control = run_engine_plan(
        seed=int(seed),
        opponent_factory=opponent_factory,
        candidate_first=candidate_first,
        plan=(),
        state_key_day=None,
    )
    candidate = run_engine_plan(
        seed=int(seed),
        opponent_factory=opponent_factory,
        candidate_first=candidate_first,
        plan=teacher_plan,
        state_key_day=None,
    )
    return {
        "opponent": getattr(opponent_factory, "__name__", "proxy"),
        "seed": int(seed),
        "candidate_first": bool(candidate_first),
        "control_margin": float(control["game_margin"]),
        "candidate_margin": float(candidate["game_margin"]),
        "delta_margin": float(candidate["game_margin"]) - float(control["game_margin"]),
        "control_crash": bool(control["crash"]),
        "candidate_crash": bool(candidate["crash"]),
    }


def build_report(opponents: Sequence[str], seeds: Sequence[int], days: Sequence[int], beam: int, mode: str = "scripted", max_live: int = 12):
    teacher_runs = []
    comparisons = []
    for opponent_name in opponents:
        for seed in seeds:
            teacher = compile_teacher(seed, opponent_name, days=days, beam=beam)
            best_plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
            teacher_runs.append({
                "opponent": opponent_name,
                "seed": int(seed),
                "best": teacher["best"],
                "frontier": teacher["frontier"],
                "scorer": teacher["scorer"],
                "option_names": teacher["option_names"],
            })
            if mode == "scripted":
                opponent_factory = _offload_opponent_factory(opponent_name)
                comparisons.append(compare_teacher_vs_control(seed, opponent_factory, best_plan))
            elif mode == "live":
                for eid, live_seed, steps in _live_pool()[:max_live]:
                    for candidate_first in (True, False):
                        seat = 1 if candidate_first else 0
                        opponent_factory = lambda steps=steps, seat=seat: _live_replay_agent(steps, seat)
                        row = compare_teacher_vs_control(live_seed, opponent_factory, best_plan, candidate_first=candidate_first)
                        row["episode_id"] = eid
                        row["proxy_mode"] = "top-live-replay"
                        comparisons.append(row)
            else:
                raise ValueError("unknown mode %r" % mode)
    total = len(comparisons)
    wins = sum(row["delta_margin"] > 0 for row in comparisons)
    draws = sum(row["delta_margin"] == 0 for row in comparisons)
    losses = sum(row["delta_margin"] < 0 for row in comparisons)
    mean_delta = sum(row["delta_margin"] for row in comparisons) / total if total else 0.0
    return {
        "kind": "d1_teacher_gap_eval",
        "status": "SMOKE_ONLY",
        "production_continuation_index": 0,
        "days": list(days),
        "beam_width": int(beam),
        "mode": mode,
        "max_live": int(max_live),
        "opponents": list(opponents),
        "seeds": list(seeds),
        "teacher_runs": teacher_runs,
        "comparisons": comparisons,
        "summary": {
            "games": total,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "mean_delta_margin": mean_delta,
            "candidate_crashes": sum(row["candidate_crash"] for row in comparisons),
            "control_crashes": sum(row["control_crash"] for row in comparisons),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--opponents", default="melon_front_run,fertilizer_wheat_dump,top_tier_cow_sheep_profile")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--days", default="6-8")
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--mode", choices=["scripted", "live"], default="scripted")
    ap.add_argument("--max-live", type=int, default=12)
    ap.add_argument("--out-json")
    args = ap.parse_args()

    days = tuple(int(x) for x in range(6, 9)) if args.days == "6-8" else tuple(
        int(tok) for tok in args.days.split(",") if tok
    )
    opponents = _parse_opponents(args.opponents)
    unknown = sorted(set(opponents) - set(available_archetypes()))
    if unknown:
        raise SystemExit("unknown scripted opponents: %s" % ",".join(unknown))
    report = build_report(opponents, _parse_seeds(args.seeds), days=days, beam=args.beam, mode=args.mode, max_live=args.max_live)
    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, sort_keys=True)
            fh.write("\n")
    print(json.dumps({
        "kind": report["kind"],
        "games": report["summary"]["games"],
        "mean_delta_margin": report["summary"]["mean_delta_margin"],
        "wins": report["summary"]["wins"],
        "losses": report["summary"]["losses"],
    }, ensure_ascii=False))
    return 0 if report["summary"]["candidate_crashes"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
