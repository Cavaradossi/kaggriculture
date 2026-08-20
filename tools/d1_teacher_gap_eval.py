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
from tests.fixtures.replay_opponents import load_pool, replay_agent  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent  # noqa: E402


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


def _fixture_pool() -> List[Tuple[str, int]]:
    return [
        (str(episode["episode_id"]), int(episode["seed"]))
        for episode in load_pool()["episodes"]
    ]


def _fixture_replay_factory(episode_id: str, seat: int):
    def factory():
        return replay_agent(int(episode_id), int(seat))

    return factory


def _file_agent_factory(path: str):
    def factory():
        return IsolatedFileAgent(path)

    return factory


def compile_teacher(seed: int, opponent_name: str, days: Sequence[int], beam: int):
    return compile_teacher_with_factory(
        seed,
        opponent_name,
        _offload_opponent_factory(opponent_name),
        days=days,
        beam=beam,
        candidate_first=True,
    )


def compile_teacher_with_factory(
    seed: int,
    opponent_name: str,
    opponent_factory: Callable[[], Callable[[Mapping[str, Any], Any], Mapping[str, Any]]],
    days: Sequence[int],
    beam: int,
    candidate_first: bool = True,
):
    compiler = TimeExpandedCompiler(
        search_days=days,
        options=option_names(),
        transition=EngineTransition(
            seed=int(seed),
            opponent_factory=opponent_factory,
            candidate_first=bool(candidate_first),
        ),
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


def _summarize(comparisons: Sequence[Mapping[str, Any]], require_positive_mean: bool) -> Dict[str, Any]:
    total = len(comparisons)
    wins = sum(row["delta_margin"] > 0 for row in comparisons)
    draws = sum(row["delta_margin"] == 0 for row in comparisons)
    losses = sum(row["delta_margin"] < 0 for row in comparisons)
    mean_delta = sum(row["delta_margin"] for row in comparisons) / total if total else 0.0
    candidate_crashes = sum(row["candidate_crash"] for row in comparisons)
    control_crashes = sum(row["control_crash"] for row in comparisons)
    if total == 0:
        verdict = "FAIL_NO_GAMES"
    elif candidate_crashes or control_crashes:
        verdict = "FAIL_CRASH"
    elif require_positive_mean and mean_delta <= 0:
        verdict = "FAIL_MEAN_NOT_POSITIVE"
    elif not require_positive_mean and mean_delta < 0:
        verdict = "WORSE"
    else:
        verdict = "PASS"
    return {
        "games": total,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "mean_delta_margin": mean_delta,
        "candidate_crashes": candidate_crashes,
        "control_crashes": control_crashes,
        "require_positive_mean": bool(require_positive_mean),
        "verdict": verdict,
    }


def build_report(
    opponents: Sequence[str],
    seeds: Sequence[int],
    days: Sequence[int],
    beam: int,
    mode: str = "scripted",
    max_live: int = 12,
    opponent_file: str = "",
    require_positive_mean: bool = False,
):
    teacher_runs = []
    comparisons = []
    for opponent_name in opponents:
        for seed in seeds:
            if mode == "scripted":
                opponent_factory = _offload_opponent_factory(opponent_name)
                teacher = compile_teacher_with_factory(
                    seed,
                    opponent_name,
                    opponent_factory,
                    days=days,
                    beam=beam,
                    candidate_first=True,
                )
                best_plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
                teacher_runs.append({
                    "opponent": opponent_name,
                    "seed": int(seed),
                    "candidate_first": True,
                    "best": teacher["best"],
                    "frontier": teacher["frontier"],
                    "scorer": teacher["scorer"],
                    "option_names": teacher["option_names"],
                })
                opponent_factory = _offload_opponent_factory(opponent_name)
                comparisons.append(compare_teacher_vs_control(seed, opponent_factory, best_plan))
            elif mode == "live":
                for eid, live_seed, steps in _live_pool()[:max_live]:
                    for candidate_first in (True, False):
                        seat = 1 if candidate_first else 0
                        opponent_factory = lambda steps=steps, seat=seat: _live_replay_agent(steps, seat)
                        teacher = compile_teacher_with_factory(
                            live_seed,
                            "top-live:%s:seat%s" % (eid, seat),
                            opponent_factory,
                            days=days,
                            beam=beam,
                            candidate_first=candidate_first,
                        )
                        best_plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
                        teacher_runs.append({
                            "opponent": "top-live:%s:seat%s" % (eid, seat),
                            "seed": int(live_seed),
                            "candidate_first": bool(candidate_first),
                            "best": teacher["best"],
                            "frontier": teacher["frontier"],
                            "scorer": teacher["scorer"],
                            "option_names": teacher["option_names"],
                        })
                        row = compare_teacher_vs_control(live_seed, opponent_factory, best_plan, candidate_first=candidate_first)
                        row["episode_id"] = eid
                        row["proxy_mode"] = "top-live-replay"
                        comparisons.append(row)
            elif mode == "fixture":
                for eid, replay_seed in _fixture_pool()[:max_live]:
                    for candidate_first in (True, False):
                        seat = 1 if candidate_first else 0
                        opponent_factory = _fixture_replay_factory(eid, seat)
                        teacher = compile_teacher_with_factory(
                            replay_seed,
                            "fixture:%s:seat%s" % (eid, seat),
                            opponent_factory,
                            days=days,
                            beam=beam,
                            candidate_first=candidate_first,
                        )
                        best_plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
                        teacher_runs.append({
                            "opponent": "fixture:%s:seat%s" % (eid, seat),
                            "seed": int(replay_seed),
                            "candidate_first": bool(candidate_first),
                            "best": teacher["best"],
                            "frontier": teacher["frontier"],
                            "scorer": teacher["scorer"],
                            "option_names": teacher["option_names"],
                        })
                        row = compare_teacher_vs_control(
                            replay_seed,
                            opponent_factory,
                            best_plan,
                            candidate_first=candidate_first,
                        )
                        row["episode_id"] = eid
                        row["proxy_mode"] = "tracked-frozen-replay-pool"
                        comparisons.append(row)
            elif mode == "file":
                if not opponent_file:
                    raise ValueError("mode=file requires opponent_file")
                for candidate_first in (True, False):
                    opponent_factory = _file_agent_factory(opponent_file)
                    teacher = compile_teacher_with_factory(
                        seed,
                        "%s:%s" % (opponent_name, os.path.basename(opponent_file)),
                        opponent_factory,
                        days=days,
                        beam=beam,
                        candidate_first=candidate_first,
                    )
                    best_plan = tuple((int(day), str(name)) for day, name in teacher["best"]["plan"])
                    teacher_runs.append({
                        "opponent": "%s:%s" % (opponent_name, os.path.basename(opponent_file)),
                        "seed": int(seed),
                        "candidate_first": bool(candidate_first),
                        "best": teacher["best"],
                        "frontier": teacher["frontier"],
                        "scorer": teacher["scorer"],
                        "option_names": teacher["option_names"],
                    })
                    row = compare_teacher_vs_control(
                        seed,
                        opponent_factory,
                        best_plan,
                        candidate_first=candidate_first,
                    )
                    row["opponent_file"] = os.path.abspath(opponent_file)
                    row["proxy_mode"] = "isolated-file-agent"
                    comparisons.append(row)
            else:
                raise ValueError("unknown mode %r" % mode)
    summary = _summarize(comparisons, require_positive_mean=require_positive_mean)
    return {
        "kind": "d1_teacher_gap_eval",
        "status": "GATE_EVAL" if mode in ("fixture", "file") or len(seeds) > 1 else "SMOKE_ONLY",
        "production_continuation_index": 0,
        "days": list(days),
        "beam_width": int(beam),
        "mode": mode,
        "max_live": int(max_live),
        "opponent_file": os.path.abspath(opponent_file) if opponent_file else None,
        "opponents": list(opponents),
        "seeds": list(seeds),
        "teacher_runs": teacher_runs,
        "comparisons": comparisons,
        "summary": summary,
        "claim_limit": (
            "Fixture replay agents are open-loop pressure proxies; passing them "
            "does not mean beating the original live leaderboard strategy."
        ),
        "gate": {
            "pass_condition": (
                "0 candidate/control crashes and mean_delta_margin > 0"
                if require_positive_mean
                else "0 candidate/control crashes and mean_delta_margin >= 0"
            ),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--opponents", default="melon_front_run,fertilizer_wheat_dump,top_tier_cow_sheep_profile")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--days", default="6-8")
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--mode", choices=["scripted", "live", "fixture", "file"], default="scripted")
    ap.add_argument("--max-live", type=int, default=12)
    ap.add_argument("--opponent-file", default="")
    ap.add_argument("--require-positive-mean", action="store_true")
    ap.add_argument("--out-json")
    args = ap.parse_args()

    days = tuple(int(x) for x in range(6, 9)) if args.days == "6-8" else tuple(
        int(tok) for tok in args.days.split(",") if tok
    )
    opponents = _parse_opponents(args.opponents)
    unknown = sorted(set(opponents) - set(available_archetypes()))
    if unknown:
        raise SystemExit("unknown scripted opponents: %s" % ",".join(unknown))
    report = build_report(
        opponents,
        _parse_seeds(args.seeds),
        days=days,
        beam=args.beam,
        mode=args.mode,
        max_live=args.max_live,
        opponent_file=args.opponent_file,
        require_positive_mean=args.require_positive_mean,
    )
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
        "verdict": report["summary"]["verdict"],
    }, ensure_ascii=False))
    return 0 if report["summary"]["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
