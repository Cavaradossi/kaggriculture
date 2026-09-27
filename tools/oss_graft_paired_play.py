"""Play one season between two source files and a frozen examiner, and read back what fired.

Why this exists: CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926 compares a grafted parent against the
parent itself at the same examiner and the same seed. These packages keep their whole season state in
module globals (the compiled tape, the report counters), so a module is built fresh for every season -
reusing one would let a previous season's tape drive the next, which is the failure mode that makes a
graft look inert or look good depending on run order.

A cluster is one (examiner, seed) with both mirrored seats averaged, so two seats are never two
samples. Every turn is checked for an engine error: this engine turns an agent that raises into an idle
DONE season, so a missing check would read as a cheap loss rather than a broken harness.

Serial by design. Run:
    python tools/oss_graft_paired_play.py --candidate <grafted main.py> --control <parent main.py> \
        --examiner <path> [--examiner <path> ...] --seeds 7464 7465 [--report-out <json>]
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_PIN = "kaggle-environments==1.32.7"
COUNTER_ROBOTS = ("_E346_REPORT", "_ADV_REPORT")


def load(path: Path, name: str):
    """Import one package as its own module, the way Kaggle imports a submission root."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module, entry_point(module, path)


def entry_point(module, path):
    """The callable Kaggle runs: an exported agent, otherwise the last thing the file defines.

    Several published packages hide their entry behind another name deliberately, because the
    platform runs the last callable in main.py. Asking for the literal name ``agent`` made this
    runner refuse strong public agents and report them as loadable by nobody, which then reads
    as "that package is unusable" rather than "our harness is too narrow".
    """
    explicit = getattr(module, "agent", None)
    if callable(explicit):
        return explicit
    defined = [value for name, value in vars(module).items()
               if not name.startswith("_")
               and getattr(value, "__module__", None) == module.__name__
               and callable(value)]
    if not defined:
        raise RuntimeError("%s defines no callable entry the platform could run" % path)
    return defined[-1]


def counters(module) -> dict:
    """The package's own per-mechanism counters, if it keeps any."""
    return {name: dict(getattr(module, name)) for name in COUNTER_ROBOTS
            if isinstance(getattr(module, name, None), dict)}


def play_season(candidate_path, examiner_path, seed, seat, tag):
    from kaggle_environments import make

    candidate_module, candidate_agent = load(candidate_path, "graft_candidate_%s" % tag)
    _, examiner_agent = load(examiner_path, "graft_examiner_%s" % tag)
    agents = [None, None]
    agents[seat] = candidate_agent
    agents[1 - seat] = examiner_agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    bad_status = [t for t, step in enumerate(env.steps) for state in step
                  if isinstance(state, dict) and state.get("status") not in (None, "ACTIVE", "DONE")]
    error_turns = sum(1 for step in env.steps for state in step
                      if isinstance(state, dict) and state.get("error"))
    farms = env.steps[-1][0]["observation"]["farms"]
    return {"seed": seed, "seat": seat,
            "candidate_cash": float(farms[seat]["money"]), "examiner_cash": float(farms[1 - seat]["money"]),
            "error_turns": error_turns, "bad_status_steps": len(bad_status),
            "turns": len(env.steps) - 1, "counters": counters(candidate_module)}


def cluster_rows(candidate_path, control_path, examiner_path, seeds):
    rows = []
    for seed in seeds:
        for seat in (0, 1):
            for arm, path in (("candidate", candidate_path), ("control", control_path)):
                started = time.perf_counter()
                row = {"arm": arm, "examiner": str(examiner_path)}
                row.update(play_season(path, examiner_path, seed, seat,
                                       "%s%d_%d" % (arm[0], seed, seat)))
                row["seconds"] = round(time.perf_counter() - started, 2)
                rows.append(row)
                # Say so every season: a batch that prints nothing at the end cannot be told apart
                # from a batch that died, and the difference decides whether to keep waiting.
                print("season %3d/%-3d %-9s seed %d seat %d  candidate %10.1f  examiner %10.1f  "
                      "%5.2fs  errors %d" % (len(rows), 4 * len(seeds), arm, seed, seat,
                                             row["candidate_cash"], row["examiner_cash"],
                                             row["seconds"], row["error_turns"]),
                      file=sys.stderr, flush=True)
    return rows


def paired_differences(rows, examiner):
    """One observation per (seed, both seats): candidate minus control at the same examiner and seed."""
    by_arm = {}
    for row in rows:
        if row["examiner"] != str(examiner):
            continue
        by_arm.setdefault((row["arm"], row["seed"]), []).append(row)
    differences = []
    for seed in sorted({key[1] for key in by_arm if key[0] == "candidate"}):
        ours, theirs = by_arm.get(("candidate", seed)), by_arm.get(("control", seed))
        if not ours or not theirs or len(ours) != len(theirs) or len(ours) != 2:
            raise RuntimeError("cluster %s is missing a seat: %d candidate, %d control"
                               % (seed, len(ours or []), len(theirs or [])))
        differences.append((statistics.mean(row["candidate_cash"] - row["examiner_cash"] for row in ours)
                            - statistics.mean(row["candidate_cash"] - row["examiner_cash"] for row in theirs)))
    return differences


def summary(differences):
    if not differences:
        return {"clusters": 0}
    mean = statistics.mean(differences)
    sd = statistics.stdev(differences) if len(differences) > 1 else 0.0
    se = sd / (len(differences) ** 0.5) if sd else 0.0
    return {"clusters": len(differences), "mean_paired_cash_difference": round(mean, 1),
            "cluster_standard_deviation": round(sd, 1), "standard_error": round(se, 1),
            "one_sided_95_lower_bound": round(mean - 1.6449 * se, 1) if se else round(mean, 1),
            "positive_clusters": sum(1 for value in differences if value > 0),
            "negative_clusters": sum(1 for value in differences if value < 0),
            "exactly_zero_clusters": sum(1 for value in differences if value == 0),
            "differences": [round(value, 1) for value in differences]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--control", required=True, type=Path)
    parser.add_argument("--examiner", action="append", required=True, type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--limit-clusters", type=int, default=0, help="smoke: play this many seeds only")
    parser.add_argument("--report-out", type=Path)
    args = parser.parse_args(argv)

    seeds = args.seeds[:args.limit_clusters] if args.limit_clusters else args.seeds
    rows, report_examiners = [], {}
    for examiner in args.examiner:
        rows.extend(cluster_rows(args.candidate, args.control, examiner, seeds))
        differences = paired_differences(rows, examiner)
        report_examiners[str(examiner)] = {"statistics": summary(differences),
                                           "max_abs_difference": max((abs(v) for v in differences), default=0.0)}
    pooled = [value for block in report_examiners.values() for value in block["statistics"].get("differences", [])]
    report = {"kind": "oss_graft_paired_play",
              "card": "CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926",
              "captured_at": datetime.now(timezone.utc).isoformat(),
              "source": " ".join(sys.argv),
              "engine_pin": ENGINE_PIN,
              "candidate": {"path": str(args.candidate),
                            "sha256_12": hashlib.sha256(args.candidate.read_bytes()).hexdigest()[:12]},
              "control": {"path": str(args.control),
                          "sha256_12": hashlib.sha256(args.control.read_bytes()).hexdigest()[:12]},
              "seeds": seeds, "seats_per_cluster": 2, "seasons": len(rows),
              "season_seconds": {"min": round(min(r["seconds"] for r in rows), 2),
                                 "max": round(max(r["seconds"] for r in rows), 2)},
              "error_turns_total": sum(r["error_turns"] for r in rows),
              "turns_seen": sorted({r["turns"] for r in rows}),
              "trigger_counters_by_season": [{"arm": r["arm"], "seed": r["seed"], "seat": r["seat"],
                                              "counters": r["counters"]} for r in rows
                                             if any(r["counters"].get(name) for name in COUNTER_ROBOTS)][:12],
              "per_examiner": report_examiners, "pooled": summary(pooled)}
    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("candidate", "control", "seeds", "seasons",
                                                   "season_seconds", "error_turns_total", "turns_seen",
                                                   "pooled")}, indent=1))
    for examiner, block in report_examiners.items():
        print("%s %s" % (Path(examiner).name, json.dumps(block["statistics"])[:220]))
    if report["error_turns_total"]:
        print("engine errors recorded, the harness is not clean", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
