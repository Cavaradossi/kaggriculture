#!/usr/bin/env python3
"""CARD-0909-HIRE-FEED-TAKEOVER screen, Stage 1 flip, and Stage 2 Wilson.

Offline IsolatedFileAgent only. Does not upload. Root main.py stays frozen
until Stage 2 holdout.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.opponent_shelf import load_catalog, resolve_path  # noqa: E402
from tools.out_of_family_panel import (  # noqa: E402
    append_jsonl,
    game_key,
    index_games,
    load_jsonl,
    summarize_opponent,
    write_json,
)
from tools.winrate_gate import (  # noqa: E402
    IsolatedFileAgent,
    classify_verdict,
    run_game,
    seed_cluster_summary,
)

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg"
    / "own_0909_hire_feed_takeover.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = ROOT / "src" / "agent" / "experiments" / "results" / "own_0909_hire_feed"
CONTROL_RELATIVE = "main.py"
CANDIDATE_RELATIVE = "tests/fixtures/opponents/own-hire-feed-0909/main.py"
SQUEEZE_RELATIVE = "tests/fixtures/opponents/wheat-squeeze-0909/main.py"
TSCHINKEL_ID = "tschinkel-router"
SEVEN_TURN_ID = "oss-seven-turn-rescue"
HIRE_HOLE_ID = "wheat-squeeze-0909"
SCREEN_IDS = (TSCHINKEL_ID, SEVEN_TURN_ID, HIRE_HOLE_ID)
H2H_ID = "shop-router-0909"
SEATS = (True, False)
ROLES = ("candidate", "control")
SCREEN_BLOCK = "4824-4831"


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def cash_wdl(our, opp):
    if our > opp:
        return "W"
    if our < opp:
        return "L"
    return "D"


def gate_ok(report):
    required = report.get("required")
    verdict = str(report.get("verdict") or "")
    if required == "STRICTLY_BETTER":
        return verdict == "STRICTLY_BETTER"
    if required == "not_WORSE":
        return not verdict.startswith("WORSE")
    return False


def catalog_by_id(catalog=None):
    catalog = catalog or load_catalog()
    return {row["agent_id"]: row for row in catalog.get("agents", [])}


def resolve_named(agent_id, catalog=None):
    if agent_id == HIRE_HOLE_ID:
        path = ROOT / SQUEEZE_RELATIVE
        if not path.is_file():
            return None, "missing wheat-squeeze fixture", None
        return {"agent_id": agent_id, "kind": "named_file_examine_as_independent",
                "license_status": "UNVERIFIED"}, "ok", path
    row = catalog_by_id(catalog).get(agent_id)
    if not row:
        return None, "missing catalog row", None
    path = resolve_path(row, ROOT)
    if not path.is_file():
        return None, "missing file", path
    return row, "ok", path


def mark_screen_consumed(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    if SCREEN_BLOCK not in document.setdefault("do_not_reuse", []):
        document["do_not_reuse"].append(SCREEN_BLOCK)
    block = document.setdefault("consumed_allocations", {}).get(
        "own_0909_hire_feed_takeover", {})
    block["status"] = "SCREEN_STARTED"
    document["consumed_allocations"]["own_0909_hire_feed_takeover"] = block
    reserved = document.setdefault("reserved_future_blocks", {})
    hire = reserved.get("own_0909_hire_feed_takeover", {})
    hire["status"] = "SCREEN_STARTED"
    reserved["own_0909_hire_feed_takeover"] = hire
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return document


def write_heartbeat(out_dir, **fields):
    payload = {"pid": os.getpid(), "updated_at": utc_now()}
    payload.update(fields)
    write_json(Path(out_dir) / "heartbeat.json", payload)


def run_job_group(jobs, jsonl_path, our_path, out_dir, phase):
    done = index_games(load_jsonl(jsonl_path))
    remaining = [
        job for job in jobs
        if game_key(job["opponent_id"], job["role"], job["seed"],
                    job["candidate_first"]) not in done
    ]
    print("%s checkpoint done=%d remaining=%d" % (
        phase, len(done), len(remaining)), flush=True)
    grouped = {}
    for job in remaining:
        grouped.setdefault(job["opponent_path"], []).append(job)
    for opp_path, pair_jobs in grouped.items():
        print("%s opponent=%s games=%d" % (
            phase, pair_jobs[0]["opponent_id"], len(pair_jobs)), flush=True)
        with IsolatedFileAgent(str(our_path)) as ours, \
                IsolatedFileAgent(str(opp_path)) as opp:
            for job in pair_jobs:
                write_heartbeat(
                    out_dir, phase=phase, opponent_id=job["opponent_id"],
                    role=job["role"], seed=job["seed"],
                    candidate_first=job["candidate_first"])
                reset_failure = None
                for actor in (ours, opp):
                    try:
                        actor.reset()
                    except BaseException as exc:
                        reset_failure = repr(exc)
                        break
                if reset_failure:
                    our_reward, opp_reward, status = 0.0, 0.0, "CRASH"
                    error = reset_failure
                else:
                    our_reward, opp_reward, status = run_game(
                        opp, job["seed"], job["candidate_first"], ours)
                    error = None
                wdl = None if status == "CRASH" else cash_wdl(our_reward, opp_reward)
                row = {
                    "kind": job["kind"],
                    "opponent_id": job["opponent_id"],
                    "role": job["role"],
                    "seed": job["seed"],
                    "candidate_first": job["candidate_first"],
                    "our_reward": our_reward,
                    "opp_reward": opp_reward,
                    "status": status,
                    "wdl": wdl,
                }
                if error:
                    row["error"] = error
                append_jsonl(jsonl_path, row)
                print("%s %s %s seed=%s seat0=%s our=%.1f opp=%.1f %s %s" % (
                    phase, job["opponent_id"], job["role"], job["seed"],
                    job["candidate_first"], our_reward, opp_reward, wdl, status),
                    flush=True)
    return load_jsonl(jsonl_path)


def screen_jobs(seeds, catalog=None):
    jobs = []
    missing = []
    catalog = catalog or load_catalog()
    for agent_id in SCREEN_IDS:
        row, detail, path = resolve_named(agent_id, catalog)
        if path is None:
            missing.append({"opponent_id": agent_id, "reason": detail})
            continue
        for seed in seeds:
            for candidate_first in SEATS:
                jobs.append({
                    "kind": "screen",
                    "opponent_id": agent_id,
                    "opponent_path": str(path),
                    "role": "control",
                    "seed": int(seed),
                    "candidate_first": bool(candidate_first),
                })
    return jobs, missing


def stage1_jobs(seeds, catalog=None):
    row, detail, path = resolve_named(HIRE_HOLE_ID, catalog)
    if path is None:
        return [], [{"opponent_id": HIRE_HOLE_ID, "reason": detail}]
    jobs = []
    for seed in seeds:
        for candidate_first in SEATS:
            jobs.append({
                "kind": "stage1",
                "opponent_id": HIRE_HOLE_ID,
                "opponent_path": str(path),
                "role": "candidate",
                "seed": int(seed),
                "candidate_first": bool(candidate_first),
            })
    return jobs, []


def pair_key(row):
    return (row["opponent_id"], int(row["seed"]), bool(row["candidate_first"]))


def flip_report(control_rows, candidate_rows, opponent_id=HIRE_HOLE_ID):
    control = {pair_key(row): row for row in control_rows
               if row.get("opponent_id") == opponent_id}
    candidate = {pair_key(row): row for row in candidate_rows
                 if row.get("opponent_id") == opponent_id}
    flips = []
    still_l_extra = []
    extra_on_wins = []
    for key, ctrl in control.items():
        cand = candidate.get(key)
        if not cand:
            continue
        if ctrl.get("status") != "DONE" or cand.get("status") != "DONE":
            continue
        if ctrl.get("wdl") == "L" and cand.get("wdl") == "W":
            flips.append({
                "seed": ctrl["seed"],
                "candidate_first": ctrl["candidate_first"],
                "control_our": ctrl["our_reward"],
                "candidate_our": cand["our_reward"],
                "opp": cand["opp_reward"],
            })
        if (ctrl.get("wdl") == "L" and cand.get("wdl") == "L"
                and float(cand["our_reward"]) > float(ctrl["our_reward"])):
            still_l_extra.append({
                "seed": ctrl["seed"],
                "candidate_first": ctrl["candidate_first"],
                "control_our": ctrl["our_reward"],
                "candidate_our": cand["our_reward"],
            })
        if (ctrl.get("wdl") == "W" and cand.get("wdl") == "W"
                and float(cand["our_reward"]) > float(ctrl["our_reward"])):
            extra_on_wins.append(key)
    return {
        "control_losses": sum(1 for row in control.values() if row.get("wdl") == "L"),
        "flips": flips,
        "n_flips": len(flips),
        "still_L_extra_cash": still_l_extra,
        "extra_cash_on_wins": len(extra_on_wins),
        "extra_cash_only_on_wins": bool(
            extra_on_wins and not flips
            and not still_l_extra
        ),
    }


def load_mechanism(out_dir):
    path = Path(out_dir) / "mechanism.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def summarize_h2h(rows, required="not_WORSE"):
    h2h_rows = [row for row in rows if row.get("kind") == "h2h"]
    games = [
        (row["seed"], float(row["our_reward"]), float(row["opp_reward"]),
         row["status"])
        for row in h2h_rows
    ]
    clusters = seed_cluster_summary(games) if games else {
        "n": 0, "wins": 0, "draws": 0, "losses": 0,
        "paired_score": 0.0, "ci_low": 0.0, "ci_high": 0.0,
        "cluster_rule": "per_game_wdl_mean_by_seed", "rows": [],
    }
    crashes = sum(1 for row in h2h_rows if row.get("status") != "DONE")
    verdict = classify_verdict(
        clusters["ci_low"], clusters["ci_high"],
        0.0, 0.0, crashes, gate_policy="winrate_primary",
    )
    return {
        "opponent_id": H2H_ID,
        "kind": "direct_h2h",
        "required": required,
        "verdict": verdict,
        "paired": {
            "n": clusters["n"],
            "wins": clusters["wins"],
            "draws": clusters["draws"],
            "losses": clusters["losses"],
            "paired_score": clusters["paired_score"],
            "ci_low": clusters["ci_low"],
            "ci_high": clusters["ci_high"],
            "cluster_rule": clusters["cluster_rule"],
        },
        "crashes": crashes,
        "game_count": len(h2h_rows),
    }


def stage2_lock():
    catalog = load_catalog()
    tsch_row, tsch_detail, tsch_path = resolve_named(TSCHINKEL_ID, catalog)
    squeeze_row, squeeze_detail, squeeze_path = resolve_named(HIRE_HOLE_ID, catalog)
    failures = []
    if tsch_path is None:
        failures.append("tschinkel: %s" % tsch_detail)
    if squeeze_path is None:
        failures.append("wheat-squeeze: %s" % squeeze_detail)
    if failures:
        return {"status": "BLOCKED", "failures": failures}
    return {
        "status": "LOCKED",
        "candidate": {"relative": CANDIDATE_RELATIVE},
        "control": {"path": CONTROL_RELATIVE},
        "h2h": {"opponent_id": H2H_ID, "path": CONTROL_RELATIVE},
        "opponents": [
            {
                "agent_id": TSCHINKEL_ID,
                "path": str(tsch_path),
                "required": "not_WORSE",
            },
            {
                "agent_id": HIRE_HOLE_ID,
                "path": str(squeeze_path),
                "required": "STRICTLY_BETTER",
            },
        ],
    }


def stage2_jobs(lock, seeds):
    jobs = []
    control_path = str(ROOT / CONTROL_RELATIVE)
    for seed in seeds:
        for candidate_first in SEATS:
            jobs.append({
                "kind": "h2h",
                "opponent_id": H2H_ID,
                "opponent_path": control_path,
                "role": "candidate",
                "seed": seed,
                "candidate_first": candidate_first,
            })
    for opponent in lock["opponents"]:
        for role in ROLES:
            our_is_candidate = role == "candidate"
            for seed in seeds:
                for candidate_first in SEATS:
                    jobs.append({
                        "kind": "field",
                        "opponent_id": opponent["agent_id"],
                        "opponent_path": opponent["path"],
                        "role": role,
                        "seed": seed,
                        "candidate_first": candidate_first,
                        "_our_is_candidate": our_is_candidate,
                    })
    return jobs


def run_stage2_jobs(lock, seeds, jsonl_path, out_dir):
    jobs = stage2_jobs(lock, seeds)
    done = index_games(load_jsonl(jsonl_path))
    remaining = [
        job for job in jobs
        if game_key(job["opponent_id"], job["role"], job["seed"],
                    job["candidate_first"]) not in done
    ]
    print("stage2 checkpoint done=%d remaining=%d" % (
        len(done), len(remaining)), flush=True)
    candidate_path = str(ROOT / CANDIDATE_RELATIVE)
    control_path = str(ROOT / CONTROL_RELATIVE)
    grouped = {}
    for job in remaining:
        if job["kind"] == "h2h":
            key = ("h2h", candidate_path, job["opponent_path"])
        else:
            our_path = candidate_path if job["role"] == "candidate" else control_path
            key = ("field", our_path, job["opponent_path"])
        grouped.setdefault(key, []).append(job)
    for (kind, our_path, opp_path), pair_jobs in grouped.items():
        print("stage2 kind=%s our=%s opp=%s games=%d" % (
            kind, Path(our_path).name, Path(opp_path).name, len(pair_jobs)),
            flush=True)
        with IsolatedFileAgent(our_path) as ours, IsolatedFileAgent(opp_path) as opp:
            for job in pair_jobs:
                write_heartbeat(
                    out_dir, phase="stage2", kind=kind,
                    opponent_id=job["opponent_id"], role=job["role"],
                    seed=job["seed"], candidate_first=job["candidate_first"])
                reset_failure = None
                for actor in (ours, opp):
                    try:
                        actor.reset()
                    except BaseException as exc:
                        reset_failure = repr(exc)
                        break
                if reset_failure:
                    our_reward, opp_reward, status = 0.0, 0.0, "CRASH"
                    error = reset_failure
                else:
                    our_reward, opp_reward, status = run_game(
                        opp, job["seed"], job["candidate_first"], ours)
                    error = None
                wdl = None if status == "CRASH" else cash_wdl(our_reward, opp_reward)
                row = {
                    "kind": job["kind"],
                    "opponent_id": job["opponent_id"],
                    "role": job["role"],
                    "seed": job["seed"],
                    "candidate_first": job["candidate_first"],
                    "our_reward": our_reward,
                    "opp_reward": opp_reward,
                    "status": status,
                    "wdl": wdl,
                }
                if error:
                    row["error"] = error
                append_jsonl(jsonl_path, row)
                print("%s %s %s seed=%s seat0=%s our=%.1f opp=%.1f %s %s" % (
                    kind, job["opponent_id"], job["role"], job["seed"],
                    job["candidate_first"], our_reward, opp_reward, wdl, status),
                    flush=True)
    return load_jsonl(jsonl_path)


def summarize_stage2(lock, rows, split_name):
    h2h = summarize_h2h(rows, required="not_WORSE")
    field = []
    for opponent in lock["opponents"]:
        report = summarize_opponent(opponent["agent_id"], rows)
        report["required"] = opponent["required"]
        field.append(report)
    extra = flip_report(
        [row for row in rows if row.get("role") == "control"
         and row.get("opponent_id") == HIRE_HOLE_ID],
        [row for row in rows if row.get("role") == "candidate"
         and row.get("opponent_id") == HIRE_HOLE_ID],
    )
    passed = (
        gate_ok(h2h)
        and all(gate_ok(report) for report in field)
        and not extra.get("extra_cash_only_on_wins")
        and h2h.get("crashes", 0) == 0
        and all(report.get("crashes", 0) == 0 for report in field)
    )
    if extra.get("extra_cash_only_on_wins"):
        passed = False
    return {
        "split": split_name,
        "panel_passed": passed,
        "h2h": h2h,
        "opponents": field,
        "hire_hole_flips": extra,
    }


def cmd_screen(args):
    out_dir = Path(args.out_dir)
    prereg = load_prereg()
    seeds = seed_range(prereg["splits"]["screen"]["lo"],
                       prereg["splits"]["screen"]["hi"])
    jobs, missing = screen_jobs(seeds)
    if missing:
        write_json(out_dir / "screen.json", {
            "status": "BLOCKED", "missing": missing, "recorded_at": utc_now(),
        })
        print("BLOCKED", missing)
        return 2
    if not args.dry_run:
        mark_screen_consumed()
    jsonl_path = out_dir / "screen_games.jsonl"
    rows = run_job_group(
        jobs, jsonl_path, ROOT / CONTROL_RELATIVE, out_dir, "screen")
    by_opp = {}
    for row in rows:
        if row.get("kind") != "screen":
            continue
        bucket = by_opp.setdefault(row["opponent_id"], {"W": 0, "D": 0, "L": 0, "CRASH": 0})
        if row.get("status") != "DONE":
            bucket["CRASH"] += 1
        else:
            bucket[row.get("wdl") or "D"] += 1
    squeeze_l = by_opp.get(HIRE_HOLE_ID, {}).get("L", 0)
    mechanism = load_mechanism(out_dir) or {}
    public_trigger_n = (
        (mechanism.get("public_audit") or {}).get("hire_fail_unfed_cow_idle") or 0
    )
    mechanism_ok = bool(mechanism.get("passed"))
    continue_ok = mechanism_ok and (squeeze_l > 0 or public_trigger_n > 1)
    document = {
        "status": "CONTINUE_STAGE1" if continue_ok else "DECIDED_REJECT",
        "recorded_at": utc_now(),
        "games": len(rows),
        "by_opponent": by_opp,
        "wheat_squeeze_cash_L": squeeze_l,
        "mechanism_passed": mechanism_ok,
        "public_trigger_cases": public_trigger_n,
        "continue": continue_ok,
        "missing": missing,
    }
    write_json(out_dir / "screen.json", document)
    print(json.dumps({k: document[k] for k in (
        "status", "wheat_squeeze_cash_L", "mechanism_passed",
        "public_trigger_cases", "continue")}, ensure_ascii=True))
    return 0 if continue_ok else 1


def cmd_stage1(args):
    out_dir = Path(args.out_dir)
    screen = json.loads((out_dir / "screen.json").read_text(encoding="utf-8"))
    if not screen.get("continue"):
        print("refusing stage1: screen did not continue")
        return 2
    prereg = load_prereg()
    seeds = seed_range(prereg["splits"]["screen"]["lo"],
                       prereg["splits"]["screen"]["hi"])
    jobs, missing = stage1_jobs(seeds)
    if missing:
        print("BLOCKED", missing)
        return 2
    jsonl_path = out_dir / "stage1_games.jsonl"
    rows = run_job_group(
        jobs, jsonl_path, ROOT / CANDIDATE_RELATIVE, out_dir, "stage1")
    control_rows = [
        row for row in load_jsonl(out_dir / "screen_games.jsonl")
        if row.get("opponent_id") == HIRE_HOLE_ID
    ]
    flips = flip_report(control_rows, rows)
    ok = flips["n_flips"] >= 1
    document = {
        "status": "CANDIDATE" if ok else "DECIDED_REJECT",
        "recorded_at": utc_now(),
        "flips": flips,
        "continue": ok,
        "note": "extra cash on still-L is not a flip",
    }
    write_json(out_dir / "stage1.json", document)
    print(json.dumps({
        "status": document["status"],
        "n_flips": flips["n_flips"],
        "control_losses": flips["control_losses"],
    }, ensure_ascii=True))
    return 0 if ok else 1


def cmd_stage2(args):
    out_dir = Path(args.out_dir)
    stage1 = json.loads((out_dir / "stage1.json").read_text(encoding="utf-8"))
    if not stage1.get("continue"):
        print("refusing stage2: no candidate")
        return 2
    split = args.split
    prereg = load_prereg()
    if split != "train":
        previous = {"validation": "train", "holdout": "validation"}[split]
        prev_path = out_dir / ("%s.json" % previous)
        if not prev_path.is_file() or not json.loads(
                prev_path.read_text(encoding="utf-8")).get("panel_passed"):
            print("refusing %s: %s did not pass" % (split, previous))
            return 2
    lock = stage2_lock()
    if lock.get("status") != "LOCKED":
        print("BLOCKED", lock.get("failures"))
        return 2
    write_json(out_dir / "panel_lock.json", lock)
    seeds = seed_range(prereg["splits"][split]["lo"],
                       prereg["splits"][split]["hi"])
    jsonl_path = out_dir / ("%s_games.jsonl" % split)
    rows = run_stage2_jobs(lock, seeds, jsonl_path, out_dir)
    expected = stage2_jobs(lock, seeds)
    if len(index_games(rows)) < len(expected):
        print("incomplete checkpoint")
        return 3
    summary = summarize_stage2(lock, rows, split)
    write_json(out_dir / ("%s.json" % split), summary)
    print("split=%s panel_passed=%s" % (split, summary["panel_passed"]))
    print("h2h", summary["h2h"]["verdict"], summary["h2h"]["paired"])
    for report in summary["opponents"]:
        print("field", report["opponent_id"], report["required"],
              report["verdict"], report["paired"]["paired_score"])
    return 0 if summary["panel_passed"] else 1


def cmd_decide(args):
    out_dir = Path(args.out_dir)
    mechanism = load_mechanism(out_dir) or {}
    screen = json.loads((out_dir / "screen.json").read_text(encoding="utf-8")) \
        if (out_dir / "screen.json").is_file() else {}
    stage1 = json.loads((out_dir / "stage1.json").read_text(encoding="utf-8")) \
        if (out_dir / "stage1.json").is_file() else {}
    train = json.loads((out_dir / "train.json").read_text(encoding="utf-8")) \
        if (out_dir / "train.json").is_file() else {}
    validation = json.loads((out_dir / "validation.json").read_text(encoding="utf-8")) \
        if (out_dir / "validation.json").is_file() else {}
    holdout = json.loads((out_dir / "holdout.json").read_text(encoding="utf-8")) \
        if (out_dir / "holdout.json").is_file() else {}
    if not mechanism.get("passed"):
        status = "DECIDED_REJECT"
        reason = "mechanism check failed"
    elif not screen.get("continue"):
        status = "DECIDED_REJECT"
        reason = "screen had no hire-hole L and no second public trigger"
    elif not stage1.get("continue"):
        status = "DECIDED_REJECT"
        reason = "Stage 1 flipped no screen hire-hole L"
    elif not train.get("panel_passed"):
        status = "DECIDED_REJECT"
        reason = "Stage 2 train failed"
    elif not validation.get("panel_passed"):
        status = "DECIDED_REJECT"
        reason = "Stage 2 validation failed"
    elif not holdout.get("panel_passed"):
        status = "DECIDED_REJECT"
        reason = "Stage 2 holdout failed"
    else:
        status = "DECIDED_ACCEPT"
        reason = "holdout passed; upload requires operator confirm"
    document = {
        "card": "CARD-0909-HIRE-FEED-TAKEOVER",
        "status": status,
        "reason": reason,
        "recorded_at": utc_now(),
        "mechanism_passed": bool(mechanism.get("passed")),
        "screen": screen.get("status"),
        "stage1": stage1.get("status"),
        "train_passed": bool(train.get("panel_passed")),
        "validation_passed": bool(validation.get("panel_passed")),
        "holdout_passed": bool(holdout.get("panel_passed")),
        "upload": "not automatic; operator_after_holdout_and_checklist",
        "root_main_frozen": status != "DECIDED_ACCEPT",
    }
    write_json(out_dir / "decision.json", document)
    print(json.dumps({"status": status, "reason": reason}, ensure_ascii=True))
    return 0 if status == "DECIDED_ACCEPT" else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    screen = sub.add_parser("screen")
    screen.add_argument("--out-dir", default=str(DEFAULT_OUT))
    screen.add_argument("--dry-run", action="store_true")
    stage1 = sub.add_parser("stage1")
    stage1.add_argument("--out-dir", default=str(DEFAULT_OUT))
    stage2 = sub.add_parser("stage2")
    stage2.add_argument("--split", choices=("train", "validation", "holdout"),
                        default="train")
    stage2.add_argument("--out-dir", default=str(DEFAULT_OUT))
    decide = sub.add_parser("decide")
    decide.add_argument("--out-dir", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    if args.command == "screen":
        return cmd_screen(args)
    if args.command == "stage1":
        return cmd_stage1(args)
    if args.command == "stage2":
        return cmd_stage2(args)
    if args.command == "decide":
        return cmd_decide(args)
    raise SystemExit("unknown command")


if __name__ == "__main__":
    raise SystemExit(main())
