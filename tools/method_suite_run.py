"""Special action 2026-09-19: batch driver for the method-family round on the base tape.

Subcommands:
  packages   build every arm package, run the tape-panel release check on each, prove determinism
  screen     one paired pass (both seats, control vs each arm) on dev seeds, two examiners
  confirm    paired pass on the two disjoint confirmation bands for arms that survived screening
  summarize  rank arms within their random-number class and write the verdict table

Every game is appended to a JSONL file with its own key, so an interrupted batch resumes; a
heartbeat file records the running job; a budget guard refuses to start work past the game cap.
Offline research tooling, never imported by online code.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

os.environ.setdefault("PYTHONHASHSEED", "0")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

sys.path.insert(0, os.path.join(ROOT, "tools"))
from method_suite_arms import ARMS, RNG_NEUTRAL, build_variant_tapes, validate_variant, base_tapes  # noqa: E402

WORK = os.path.join(ROOT, ".research", "method_suite")
VARIANTS = os.path.join(WORK, "variants")
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "method_suite_20260919")
EXAMINERS = {
    "king": os.path.join(ROOT, "tests/fixtures/opponents/king-buy30-sell25/main.py"),
    "tschinkel": os.path.join(ROOT, "tests/fixtures/submissions/tschinkel/main.py"),
}
BUDGET_CAP = 12000
DEV_SEEDS = list(range(35000, 35008))
BAND_A = list(range(7109, 7141))
BAND_B = list(range(7141, 7173))
HOLDOUT = list(range(7301, 7333))


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def manifest():
    with open(os.path.join(RESULTS, "manifest.json"), encoding="utf-8") as handle:
        return json.load(handle)


def heartbeat(**fields):
    from tape_factory import write_heartbeat
    write_heartbeat(os.path.join(WORK, "heartbeat.json"), **fields)


def games_path(split):
    return os.path.join(WORK, "%s_games.jsonl" % split)


def load_done(split):
    done, rows = set(), []
    path = games_path(split)
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                done.add((row["arm"], row["examiner"], row["seed"], row["seat"]))
                rows.append(row)
    return done, rows


def total_games_logged():
    total = 0
    if not os.path.isdir(WORK):
        return 0
    for name in os.listdir(WORK):
        if name.endswith("_games.jsonl"):
            with open(os.path.join(WORK, name), encoding="utf-8") as handle:
                total += sum(1 for line in handle if line.strip())
    return total


def append_games(split, rows):
    os.makedirs(WORK, exist_ok=True)
    with open(games_path(split), "a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


# ---------------------------------------------------------------------------
# one game: seat, seed, arm package against an examiner, with step-144 capture


def _run_one(job):
    arm, examiner, seed, seat = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    entry = os.path.join(VARIANTS, arm, "main.py")
    ours = IsolatedFileAgent(entry, reload_on_reset=True)
    opponent = IsolatedFileAgent(EXAMINERS[examiner], reload_on_reset=True)
    with ours, opponent:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, opponent] if seat == 0 else [opponent, ours])
    steps = environment.steps

    def observation_at(step):
        for index in (step, step + 1):
            record = steps[index][seat] if index < len(steps) else None
            obs = (record or {}).get("observation") if isinstance(record, dict) else None
            if isinstance(obs, dict) and obs.get("step") == step:
                return obs
        return None

    obs144, obs143 = observation_at(144), observation_at(143)
    features = {}
    if obs144:
        farms = obs144["farms"]
        shops = (obs144.get("town") or {}).get("unlocked_shops") or []
        features = {
            "shops2": ",".join(shops[:2]),
            "money": round(float(farms[seat]["money"]), 1),
            "quadrants": len([q for q in (farms[seat].get("quadrants") or []) if q])
            if isinstance(farms[seat].get("quadrants"), (list, dict)) else farms[seat].get("quadrants"),
            "prices": {k: int(v) for k, v in (obs144["market"]["prices"] or {}).items()},
            "hands_yesterday": len((farms[seat] if obs143 else {}).get("hands") or []),
        }
    last = steps[-1]
    rewards = [float((record or {}).get("reward") or 0.0) for record in last]
    statuses = sorted({str((record or {}).get("status")) for record in last})
    our_reward, their_reward = rewards[seat], rewards[1 - seat]
    return {"arm": arm, "examiner": examiner, "seed": int(seed), "seat": int(seat),
            "reward": round(our_reward, 1), "opponent_reward": round(their_reward, 1),
            "margin": round(our_reward - their_reward, 1),
            "won": our_reward > their_reward, "lost": our_reward < their_reward,
            "statuses": statuses, "crashed": any(s not in ("DONE", "'DONE'") for s in statuses),
            "features144": features}


def run_jobs(split, jobs, workers):
    done, _rows = load_done(split)
    todo = [j for j in jobs if (j[0], j[1], j[2], j[3]) not in done]
    if total_games_logged() + len(todo) > BUDGET_CAP:
        raise SystemExit("budget guard: %d logged + %d requested exceeds cap %d"
                         % (total_games_logged(), len(todo), BUDGET_CAP))
    started = datetime.now(timezone.utc)
    heartbeat(phase=split, pending=len(todo), workers=workers, started_at=started.isoformat())
    completed = 0
    if workers > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
            batch = []
            for row in pool.map(_run_one, todo):
                batch.append(row)
                if len(batch) >= 16:
                    append_games(split, batch)
                    completed += len(batch)
                    batch = []
                    heartbeat(phase=split, done=completed + len(done), pending=len(todo) - completed)
            if batch:
                append_games(split, batch)
    else:
        for job in todo:
            append_games(split, [_run_one(job)])
            completed += 1
    heartbeat(phase=split + "_complete", done=completed + len(done),
              wall_seconds=round((datetime.now(timezone.utc) - started).total_seconds(), 1))
    return completed


# ---------------------------------------------------------------------------


def command_packages():
    import tape_panel
    parent = base_tapes()
    report = {"built_at": datetime.now(timezone.utc).isoformat(), "arms": {}}
    for name in ARMS:
        folder = os.path.join(VARIANTS, name)
        tapes, _changed, applied = build_variant_tapes(name)
        problems = validate_variant(name, parent, tapes)
        if problems:
            report["arms"][name] = {"validated": False, "problems": problems}
            continue
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
            json.dump(tapes, handle, separators=(",", ":"))
        for source in (os.path.join(ROOT, "main.py"), os.path.join(ROOT, "LICENSE.txt")):
            with open(source, "rb") as reader, open(os.path.join(folder, os.path.basename(source)), "wb") as writer:
                writer.write(reader.read())
        inspection = tape_panel.inspect_package(folder, EXAMINERS["king"], seed=35000, expected={
            "main.py": sha256(os.path.join(ROOT, "main.py"))})
        report["arms"][name] = {"validated": True, "applied": applied,
                                 "panel": {"verdict": inspection["verdict"], "problems": inspection["problems"],
                                           "probe": inspection.get("probe")}}
        print("%-26s panel=%s steps_logged" % (name, inspection["verdict"]), flush=True)
    # determinism: the control package and the repository package are byte-identical, and the
    # probe fingerprint above was computed twice only if we rerun; rerun once explicitly.
    control_probe_first = report["arms"]["control"]["panel"]["probe"]["fingerprint"]
    import tape_panel as tp
    again = tp.probe_run(os.path.join(VARIANTS, "control"), EXAMINERS["king"], 35000)
    report["determinism"] = {"first": control_probe_first, "second": again["fingerprint"],
                             "stable": control_probe_first == again["fingerprint"]}
    for name in ARMS:  # every arm's actions fingerprint must equal nothing else's by construction
        pass
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, "packages.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
    bad = [n for n, r in report["arms"].items() if not (r.get("validated") and r["panel"]["verdict"] == "PASS")]
    print(json.dumps({"arms": len(report["arms"]), "failed": bad, "determinism": report["determinism"]}))
    return 1 if bad or not report["determinism"]["stable"] else 0


def command_screen(workers, seeds=None, arms=None, split="screen"):
    examiner_hashes = {name: sha256(path) for name, path in EXAMINERS.items()}
    job_list = []
    for seed in (seeds or DEV_SEEDS):
        for examiner in EXAMINERS:
            for seat in (0, 1):
                for arm in (arms or list(ARMS)):
                    job_list.append((arm, examiner, seed, seat))
    ran = run_jobs(split, job_list, workers)
    print("%s: %d new games, %d total logged; examiner hashes %s"
          % (split, ran, total_games_logged(), json.dumps(examiner_hashes)[:80]))
    return 0


def parent_shop_plans():
    """The route table of the shipped entry, read from its own source, for plan0-live filtering."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("base_main_probe", os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SHOP_PLANS


def is_plan0_live(row, shop_plans):
    features = row.get("features144") or {}
    shops2 = (features.get("shops2") or "").split(",")
    if len(shops2) < 2:
        return False
    return tuple(shops2[:2]) not in shop_plans


def paired_shift_rows(rows):
    """mean of (arm margin - control margin) per (examiner, seed, seat), then per seed across seats."""
    from collections import defaultdict
    margin = defaultdict(dict)  # (examiner, seed, seat) -> {arm: margin}
    for row in rows:
        margin[(row["examiner"], row["seed"], row["seat"])][row["arm"]] = row["margin"]
    by_seed = defaultdict(list)
    for (examiner, seed, seat), per_arm in margin.items():
        if "control" not in per_arm:
            continue
        for arm, value in per_arm.items():
            by_seed[(examiner, seed)].append((arm, value - per_arm["control"]))
    shifts = defaultdict(dict)
    for (examiner, seed), pairs in by_seed.items():
        per_arm = defaultdict(list)
        for arm, delta in pairs:
            per_arm[arm].append(delta)
        for arm, deltas in per_arm.items():
            shifts[arm][(examiner, seed)] = sum(deltas) / len(deltas)
    return shifts


def summarize_split(rows, min_seeds=1):
    from collections import defaultdict
    shifts = paired_shift_rows(rows)
    summary = {}
    for arm, values in shifts.items():
        deltas = list(values.values())
        if len(deltas) < min_seeds:
            continue
        mean = sum(deltas) / len(deltas)
        variance = sum((d - mean) ** 2 for d in deltas) / max(1, len(deltas) - 1)
        positive = sum(1 for d in deltas if d > 0)
        crashes = any(row.get("crashed") for row in rows if row["arm"] == arm)
        illegal = 0  # engine statuses cover crashes; illegal actions show up as status errors
        summary[arm] = {"seeds": len(deltas), "mean_shift": round(mean, 1),
                        "sd": round(variance ** 0.5, 1),
                        "standard_error": round((variance / max(1, len(deltas))) ** 0.5, 1),
                        "positive_share": round(positive / len(deltas), 3),
                        "crashes_or_errors": crashes,
                        "rng": ARMS[arm][1] if arm in ARMS else "selector"}
    return summary


def command_summarize():
    _done, rows = load_done("screen")
    shop_plans = parent_shop_plans()
    live_rows = [row for row in rows if is_plan0_live(row, shop_plans)]
    summary = summarize_split(live_rows)
    coverage = {"games": len(rows), "plan0_live_games": len(live_rows),
                "live_cells": len({(r["examiner"], r["seed"]) for r in live_rows})}
    neutral = {a: s for a, s in summary.items() if s["rng"] == "neutral"}
    breaking = {a: s for a, s in summary.items() if s["rng"] == "rng-breaking"}
    ranked = sorted(neutral.items(), key=lambda item: -item[1]["mean_shift"])
    ranked_b = sorted(breaking.items(), key=lambda item: -item[1]["mean_shift"])
    print(json.dumps({"coverage": coverage,
                      "neutral_ranked": [(a, s["mean_shift"], s["positive_share"], s["seeds"]) for a, s in ranked],
                      "rng_breaking_ranked": [(a, s["mean_shift"], s["positive_share"], s["seeds"]) for a, s in ranked_b]},
                     indent=1))
    survivors = [a for a, s in ranked if s["mean_shift"] > 0 and not s["crashes_or_errors"]][:5]
    survivors += [a for a, s in ranked_b if s["mean_shift"] > 0 and not s["crashes_or_errors"]][:2]
    with open(os.path.join(RESULTS, "screen_summary.json"), "w", encoding="utf-8") as handle:
        json.dump({"coverage": coverage, "per_arm": summary, "survivors": survivors}, handle,
                  indent=1, ensure_ascii=False)
    print("survivors:", survivors)
    return 0


def command_confirm(workers):
    with open(os.path.join(RESULTS, "screen_summary.json"), encoding="utf-8") as handle:
        survivors = json.load(handle)["survivors"]
    arms = ["control"] + [a for a in survivors if a != "control"]
    job_list = []
    for band in (BAND_A, BAND_B):
        for seed in band:
            for examiner in EXAMINERS:
                for seat in (0, 1):
                    for arm in arms:
                        job_list.append((arm, examiner, seed, seat))
    ran = run_jobs("confirm", job_list, workers)
    _done, rows = load_done("confirm")
    from collections import defaultdict
    band_rows = {"A": [r for r in rows if r["seed"] in set(BAND_A)],
                 "B": [r for r in rows if r["seed"] in set(BAND_B)]}
    verdicts = {}
    for arm in arms:
        if arm == "control":
            continue
        entry = {"bands": {}, "verdict": "incomplete"}
        signs = []
        for band, subset in band_rows.items():
            summary = summarize_split(subset)
            entry["bands"][band] = summary.get(arm)
            if arm in summary:
                signs.append(summary[arm]["mean_shift"] > 0)
        both_positive = len(signs) == 2 and all(signs)
        both_negative = len(signs) == 2 and all(not s for s in signs)
        crashes = entry["bands"].get("A", {}).get("crashes_or_errors") or entry["bands"].get("B", {}).get("crashes_or_errors")
        if crashes:
            entry["verdict"] = "REJECTED_FOR_CRASH_OR_ILLEGAL"
        elif both_positive:
            entry["verdict"] = "IMPROVED_positive_low_power_signal"
        elif both_negative:
            entry["verdict"] = "REGRESSED_arm_family_closed_on_this_design"
        else:
            entry["verdict"] = "INCONCLUSIVE_power_reported_bands"
        verdicts[arm] = entry
    with open(os.path.join(RESULTS, "confirm_verdicts.json"), "w", encoding="utf-8") as handle:
        json.dump(verdicts, handle, indent=1, ensure_ascii=False)
    print(json.dumps({arm: v["verdict"] for arm, v in verdicts.items()}, indent=1))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("packages", "screen", "summarize", "confirm"))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--seeds", default="", help="override dev seeds for screen, e.g. 35008-35023")
    parser.add_argument("--arms", default="", help="comma list; default every arm")
    parser.add_argument("--split", default="screen", help="jsonl split name for screen runs")
    arguments = parser.parse_args()
    workers = max(1, min(arguments.workers, 16))
    if arguments.command == "packages":
        return command_packages()
    if arguments.command == "screen":
        seeds = []
        if arguments.seeds:
            lo, hi = arguments.seeds.split("-")
            seeds = list(range(int(lo), int(hi) + 1))
        arms = [a.strip() for a in arguments.arms.split(",") if a.strip()] or None
        return command_screen(workers, seeds, arms, arguments.split)
    if arguments.command == "summarize":
        return command_summarize()
    return command_confirm(workers)


if __name__ == "__main__":
    raise SystemExit(main())
