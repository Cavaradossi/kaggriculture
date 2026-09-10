#!/usr/bin/env python3
"""Isolated 0909 adopt panel. Offline only. Root replacement is a later record step."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.opponent_shelf import load_catalog, resolve_path, sha256_file  # noqa: E402
from tools.out_of_family_panel import (  # noqa: E402
    append_jsonl,
    game_key,
    index_games,
    load_jsonl,
    summarize_opponent,
    write_json,
)
from tools.winrate_gate import IsolatedFileAgent, classify_verdict, run_game, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg" / "oss_0909_isolated_adopt.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = ROOT / "src" / "agent" / "experiments" / "results" / "oss_0909_isolated_adopt"
LICENSE_PATH = DEFAULT_OUT / "license_review.json"
EXTRACT_MAIN = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "oss-shop-router-0909" / "main.py"
)
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "opponents" / "oss-shop-router-0909"
H2H_ID = "king-buy30"
TSCHINKEL_ID = "tschinkel-router"
AURAX7_ID = "oss-aurax7-reactive-router"
CONTROL_RELATIVE = "tests/fixtures/opponents/king-buy30-sell25/main.py"
SEED_BLOCK = "4412-4603"
SPLITS = {
    "train": (4412, 4475),
    "validation": (4476, 4539),
    "holdout": (4540, 4603),
}
SPLIT_ORDER = ("train", "validation", "holdout")
SEATS = (True, False)
ROLES = ("candidate", "control")
EXPECTED_MAIN = "f7acb3fbab058eb019500552d792d2aaa8e400aea983cfc66cb232d799fc675a"
EXPECTED_ACTIONS = "978925b8f2e1496390dbcddd328ec069dd9ec9856d1589a7a62b748d0d0ea8b9"
EXPECTED_LICENSE = "3ddf9be5c28fe27dad143a5dc76eea25222ad1dd68934a047064e56ed2fa40c5"


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def seeds_for_split(name, prereg=None):
    spec = (prereg or load_prereg())["splits"][name]
    return seed_range(spec["lo"], spec["hi"])


def load_license():
    if not LICENSE_PATH.is_file():
        return None
    return json.loads(LICENSE_PATH.read_text(encoding="utf-8"))


def copy_fixture():
    dest = FIXTURE_DIR
    dest.mkdir(parents=True, exist_ok=True)
    src_dir = EXTRACT_MAIN.parent
    for name in ("main.py", "actions.json", "LICENSE.txt"):
        shutil.copy2(src_dir / name, dest / name)
    main_hash = sha256_file(dest / "main.py")
    actions_hash = sha256_file(dest / "actions.json")
    license_hash = sha256_file(dest / "LICENSE.txt")
    if main_hash != EXPECTED_MAIN or actions_hash != EXPECTED_ACTIONS:
        raise SystemExit("fixture hash mismatch main=%s actions=%s" % (
            main_hash, actions_hash))
    if license_hash != EXPECTED_LICENSE:
        raise SystemExit("LICENSE.txt hash mismatch %s" % license_hash)
    return dest


def row_by_id(catalog):
    return {row["agent_id"]: row for row in catalog.get("agents", [])}


def mark_seeds_consumed(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    registry = json.loads(path.read_text(encoding="utf-8"))
    if SEED_BLOCK not in registry.setdefault("do_not_reuse", []):
        registry["do_not_reuse"].append(SEED_BLOCK)
    consumed = registry.setdefault("consumed_allocations", {})
    consumed["oss_0909_isolated_adopt"] = {
        "card": "CARD-OSS-0909-ISOLATED-ADOPT",
        "train": {"lo": 4412, "hi": 4475},
        "validation": {"lo": 4476, "hi": 4539, "unread_until_train_pass": True},
        "holdout": {"lo": 4540, "hi": 4603, "sealed": True},
        "status": "PANEL_LOCKED_SEEDS_RESERVED",
    }
    reserved = registry.setdefault("reserved_future_blocks", {})
    reserved["oss_0909_isolated_adopt"] = {
        "card": "CARD-OSS-0909-ISOLATED-ADOPT",
        "branch": "exp/win/oss-0909-isolated-adopt",
        "train": {"lo": 4412, "hi": 4475},
        "validation": {"lo": 4476, "hi": 4539, "unread_until_train_pass": True},
        "holdout": {"lo": 4540, "hi": 4603, "sealed": True},
        "status": "PANEL_LOCKED_SEEDS_RESERVED",
    }
    note = reserved.get("reservation_status", "")
    extra = (" CARD-OSS-0909-ISOLATED-ADOPT reserved 4412-4603 after license "
             "PASS and panel lock.")
    if extra.strip() not in note:
        reserved["reservation_status"] = (note + extra).strip()
    path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return registry


def lock_panel(catalog=None, consume_seeds=True):
    failures = []
    license_doc = load_license()
    if not license_doc or license_doc.get("verdict") != "PASS_FOR_ISOLATED_COPY":
        failures.append("license review is not PASS_FOR_ISOLATED_COPY")
    if not EXTRACT_MAIN.is_file():
        failures.append("missing extract %s" % EXTRACT_MAIN)
    catalog = catalog or load_catalog()
    by_id = row_by_id(catalog)
    tsch = by_id.get(TSCHINKEL_ID)
    aurax = by_id.get(AURAX7_ID)
    if tsch is None:
        failures.append("missing tschinkel-router")
    if aurax is None:
        failures.append("missing oss-aurax7-reactive-router")
    else:
        aurax_path = resolve_path(aurax)
        if not aurax_path.is_file():
            failures.append("missing aurax7 extract %s" % aurax_path)
    if failures:
        return {"status": "BLOCKED", "failures": failures, "opponents": []}
    copy_fixture()
    document = {
        "status": "LOCKED",
        "locked_at": datetime.now(timezone.utc).isoformat(),
        "candidate": {
            "agent_id": "oss-shop-router-0909",
            "path": str(FIXTURE_DIR / "main.py").replace("\\", "/"),
            "relative": "tests/fixtures/opponents/oss-shop-router-0909/main.py",
        },
        "control": {
            "path": CONTROL_RELATIVE,
            "opening": "buy 30 / sell 25",
        },
        "h2h": {"opponent_id": H2H_ID, "path": CONTROL_RELATIVE},
        "opponents": [
            {
                "agent_id": TSCHINKEL_ID,
                "path": tsch["path"],
                "required": "not_WORSE",
            },
            {
                "agent_id": AURAX7_ID,
                "path": aurax["path"],
                "required": "STRICTLY_BETTER",
            },
        ],
        "seeds_consumed": False,
        "do_not_reuse": SEED_BLOCK,
    }
    if consume_seeds:
        mark_seeds_consumed()
        document["seeds_consumed"] = True
    return document


def planned_jobs(lock, seeds):
    jobs = []
    for seed in seeds:
        for candidate_first in SEATS:
            jobs.append({
                "kind": "h2h",
                "opponent_id": H2H_ID,
                "opponent_path": CONTROL_RELATIVE,
                "role": "candidate",
                "seed": seed,
                "candidate_first": candidate_first,
            })
    for opponent in lock["opponents"]:
        for role in ROLES:
            for seed in seeds:
                for candidate_first in SEATS:
                    jobs.append({
                        "kind": "field",
                        "opponent_id": opponent["agent_id"],
                        "opponent_path": opponent["path"],
                        "role": role,
                        "seed": seed,
                        "candidate_first": candidate_first,
                    })
    return jobs


def resolve_agent_path(relative, root=ROOT):
    path = Path(relative)
    return path if path.is_absolute() else root / relative


def run_jobs(lock, seeds, jsonl_path, root=ROOT):
    jobs = planned_jobs(lock, seeds)
    done = index_games(load_jsonl(jsonl_path))
    remaining = [
        job for job in jobs
        if game_key(job["opponent_id"], job["role"], job["seed"],
                    job["candidate_first"]) not in done
    ]
    print("checkpoint %s done=%d remaining=%d" % (
        jsonl_path, len(done), len(remaining)))
    candidate_path = str(resolve_agent_path(lock["candidate"]["relative"], root))
    control_path = str(resolve_agent_path(lock["control"]["path"], root))
    grouped = {}
    for job in remaining:
        if job["kind"] == "h2h":
            key = ("h2h", H2H_ID, "candidate")
        else:
            key = ("field", job["opponent_id"], job["role"])
        grouped.setdefault(key, []).append(job)
    for (kind, opponent_id, role), pair_jobs in grouped.items():
        if kind == "h2h":
            our_path, opp_path = candidate_path, control_path
        else:
            our_path = candidate_path if role == "candidate" else control_path
            opp_path = str(resolve_agent_path(pair_jobs[0]["opponent_path"], root))
        print("start kind=%s opponent=%s role=%s games=%d" % (
            kind, opponent_id, role, len(pair_jobs)))
        with IsolatedFileAgent(our_path) as ours, IsolatedFileAgent(opp_path) as opp:
            for job in pair_jobs:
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
                row = {
                    "kind": job["kind"],
                    "opponent_id": opponent_id,
                    "role": role,
                    "seed": job["seed"],
                    "candidate_first": job["candidate_first"],
                    "our_reward": our_reward,
                    "opp_reward": opp_reward,
                    "status": status,
                }
                if error:
                    row["error"] = error
                append_jsonl(jsonl_path, row)
                print("%s %s seed=%s seat0=%s our=%.1f opp=%.1f %s" % (
                    opponent_id, role, job["seed"], job["candidate_first"],
                    our_reward, opp_reward, status), flush=True)
    return load_jsonl(jsonl_path)


def summarize_h2h(rows):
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
        "required": "STRICTLY_BETTER",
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


def gate_ok(report):
    required = report.get("required")
    verdict = str(report.get("verdict") or "")
    if required == "STRICTLY_BETTER":
        return verdict == "STRICTLY_BETTER"
    if required == "not_WORSE":
        return not verdict.startswith("WORSE")
    return False


def summarize_split(lock, rows, split_name):
    h2h = summarize_h2h(rows)
    field = []
    for opponent in lock["opponents"]:
        report = summarize_opponent(opponent["agent_id"], rows)
        report["required"] = opponent["required"]
        field.append(report)
    passed = gate_ok(h2h) and all(gate_ok(report) for report in field)
    return {
        "split": split_name,
        "panel_passed": passed,
        "h2h": h2h,
        "opponents": field,
    }


def ensure_lock(out_dir, catalog=None, consume_seeds=True):
    out_dir = Path(out_dir)
    lock_path = out_dir / "panel_lock.json"
    if lock_path.is_file():
        document = json.loads(lock_path.read_text(encoding="utf-8"))
        if document.get("status") == "LOCKED":
            if consume_seeds and not document.get("seeds_consumed"):
                mark_seeds_consumed()
                document["seeds_consumed"] = True
                write_json(lock_path, document)
            return document
    document = lock_panel(catalog=catalog, consume_seeds=consume_seeds)
    write_json(lock_path, document)
    return document


def require_prior_pass(out_dir, split_name):
    index = SPLIT_ORDER.index(split_name)
    if index == 0:
        return None
    previous = SPLIT_ORDER[index - 1]
    path = Path(out_dir) / ("%s.json" % previous)
    if not path.is_file():
        raise SystemExit("refusing %s: missing %s.json" % (split_name, previous))
    report = json.loads(path.read_text(encoding="utf-8"))
    if not report.get("panel_passed"):
        raise SystemExit("refusing %s: %s panel did not pass" % (
            split_name, previous))
    return report


def cmd_lock(args):
    document = ensure_lock(args.out_dir, consume_seeds=not args.dry_run)
    print(json.dumps({
        "status": document.get("status"),
        "failures": document.get("failures"),
        "seeds_consumed": document.get("seeds_consumed"),
    }, indent=2, ensure_ascii=False))
    return 0 if document.get("status") == "LOCKED" else 1


def cmd_run(args):
    out_dir = Path(args.out_dir)
    lock = ensure_lock(out_dir, consume_seeds=True)
    if lock.get("status") != "LOCKED":
        print("BLOCKED")
        for line in lock.get("failures") or []:
            print(line)
        return 2
    require_prior_pass(out_dir, args.split)
    seeds = seeds_for_split(args.split)
    jsonl_path = out_dir / ("%s_games.jsonl" % args.split)
    rows = run_jobs(lock, seeds, jsonl_path)
    expected = planned_jobs(lock, seeds)
    if len(index_games(rows)) < len(expected):
        print("incomplete checkpoint")
        return 3
    summary = summarize_split(lock, rows, args.split)
    write_json(out_dir / ("%s.json" % args.split), summary)
    print("split=%s panel_passed=%s" % (args.split, summary["panel_passed"]))
    print("h2h verdict=%s paired=%.3f Wilson=[%.3f,%.3f]" % (
        summary["h2h"]["verdict"], summary["h2h"]["paired"]["paired_score"],
        summary["h2h"]["paired"]["ci_low"], summary["h2h"]["paired"]["ci_high"]))
    for report in summary["opponents"]:
        paired = report["paired"]
        print("opponent=%s required=%s verdict=%s paired=%.3f" % (
            report["opponent_id"], report["required"], report["verdict"],
            paired["paired_score"]))
    return 0 if summary["panel_passed"] else 1


def cmd_install(args):
    dest = copy_fixture()
    print("installed", dest)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    lock = sub.add_parser("lock")
    lock.add_argument("--out-dir", default=str(DEFAULT_OUT))
    lock.add_argument("--dry-run", action="store_true")
    run = sub.add_parser("run")
    run.add_argument("--split", choices=SPLIT_ORDER, default="train")
    run.add_argument("--out-dir", default=str(DEFAULT_OUT))
    sub.add_parser("install")
    args = parser.parse_args(argv)
    if args.command == "lock":
        return cmd_lock(args)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "install":
        return cmd_install(args)
    raise SystemExit("unknown command")


if __name__ == "__main__":
    raise SystemExit(main())
