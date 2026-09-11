#!/usr/bin/env python3
"""Same-day isolated Guru challenger smoke and package. Offline only.

Root production stays shop-router-0909. This tool never writes root main.py.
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

from tools.opponent_shelf import sha256_file  # noqa: E402
from tools.out_of_family_panel import append_jsonl, load_jsonl, write_json  # noqa: E402
from tools.package import build_from_dir, inspect  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, run_game, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg"
    / "guru_isolated_challenger.json"
)
DEFAULT_OUT = (
    ROOT / "src" / "agent" / "experiments" / "results"
    / "guru_isolated_challenger"
)
GURU_DIR = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "oss-guru-economic-policy"
)
GURU_MAIN = GURU_DIR / "main.py"
GURU_ACTIONS = GURU_DIR / "actions.json"
CONTROL_MAIN = ROOT / "main.py"
TSCHINKEL_MAIN = ROOT / "tests" / "fixtures" / "submissions" / "tschinkel" / "main.py"
EXPECTED_MAIN = "02b1fee4b0e48027d4d3baeeb99518346f4fc5a14724cdb202d09a3425b15a79"
EXPECTED_ACTIONS = "17d503f2fd20d59f9c0f14024d1e74a8add8bb9b5561d4d908b45deecb5495ef"
CONTROL_DIGEST = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
GURU_DIGEST = "e5528af1aaa601fb94decf7b66ec0f5b286c49bb1a98e01a442627fa07d03043"
OPP_0909 = "production-0909"
OPP_TSCHINKEL = "tschinkel-router"
SEATS = (True, False)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def smoke_seeds(prereg=None):
    spec = (prereg or load_prereg())["splits"]["smoke"]
    return list(range(int(spec["lo"]), int(spec["hi"]) + 1))


def row_key(opponent_id, seed, candidate_first):
    return "%s|%s|%s" % (opponent_id, seed, int(bool(candidate_first)))


def index_rows(rows):
    return {
        row_key(row["opponent_id"], row["seed"], row["candidate_first"]): row
        for row in rows
    }


def check_identity():
    if not GURU_MAIN.is_file() or not GURU_ACTIONS.is_file():
        return {
            "status": "missing_extract",
            "path": str(GURU_MAIN),
            "actions": str(GURU_ACTIONS),
        }
    main_hash = sha256_file(GURU_MAIN)
    actions_hash = sha256_file(GURU_ACTIONS)
    match = main_hash == EXPECTED_MAIN and actions_hash == EXPECTED_ACTIONS
    distinct = GURU_DIGEST != CONTROL_DIGEST
    status = "ok" if match and distinct else "hash_mismatch"
    if not match:
        status = "hash_mismatch"
    elif not distinct:
        status = "not_distinct"
    return {
        "status": status,
        "path": str(GURU_MAIN.relative_to(ROOT).as_posix()),
        "main_sha256": main_hash,
        "actions_sha256": actions_hash,
        "expected_main": EXPECTED_MAIN,
        "expected_actions": EXPECTED_ACTIONS,
        "g0_pass_digest": GURU_DIGEST,
        "control_g0_pass_digest": CONTROL_DIGEST,
        "distinct_from_0909": distinct,
        "checked_at": utc_now(),
    }


def summarize_match(rows, opponent_id):
    subset = [row for row in rows if row.get("opponent_id") == opponent_id]
    crashes = sum(1 for row in subset if row.get("status") != "DONE")
    games = [
        (row["seed"], row["our_reward"], row["opp_reward"], row["status"])
        for row in subset
    ]
    cluster = seed_cluster_summary(games) if games else {
        "n": 0, "wins": 0, "draws": 0, "losses": 0,
        "paired_score": 0.0, "ci_low": 0.0, "ci_high": 1.0, "rows": [],
    }
    report = dict(cluster)
    report["opponent_id"] = opponent_id
    report["games"] = len(subset)
    report["crashes"] = crashes
    return report


def smoke_pass(report):
    identity = report.get("identity") or {}
    vs_0909 = report.get("vs_0909") or {}
    vs_tschinkel = report.get("vs_tschinkel") or {}
    if identity.get("status") != "ok":
        return False
    if vs_0909.get("crashes") or vs_tschinkel.get("crashes"):
        return False
    if vs_0909.get("n", 0) <= 0 or vs_tschinkel.get("n", 0) <= 0:
        return False
    if vs_0909.get("paired_score", 0) <= 0.5:
        return False
    if vs_tschinkel.get("paired_score", 1) < 0.5:
        return False
    return True


def fail_reason(report):
    identity = report.get("identity") or {}
    if identity.get("status") != "ok":
        return identity.get("status") or "identity_failed"
    vs_0909 = report.get("vs_0909") or {}
    vs_tschinkel = report.get("vs_tschinkel") or {}
    if vs_0909.get("crashes") or vs_tschinkel.get("crashes"):
        return "crash"
    if vs_0909.get("n", 0) <= 0 or vs_tschinkel.get("n", 0) <= 0:
        return "incomplete"
    if vs_0909.get("paired_score", 0) <= 0.5:
        return "lost_to_0909"
    if vs_tschinkel.get("paired_score", 1) < 0.5:
        return "collapsed_vs_tschinkel"
    return None


def _play_pair(candidate_path, opponent_path, opponent_id, seeds, jsonl_path):
    seen = index_rows(load_jsonl(jsonl_path))
    jobs = []
    for seed in seeds:
        for first in SEATS:
            if row_key(opponent_id, seed, first) not in seen:
                jobs.append((seed, first))
    if not jobs:
        return
    with IsolatedFileAgent(str(candidate_path)) as candidate, \
            IsolatedFileAgent(str(opponent_path)) as opponent:
        for seed, first in jobs:
            reset_failure = None
            for actor in (candidate, opponent):
                try:
                    actor.reset()
                except BaseException as exc:
                    reset_failure = repr(exc)
                    break
            if reset_failure:
                our, opp, status = 0.0, 0.0, "CRASH"
            else:
                our, opp, status = run_game(opponent, seed, first, candidate)
            row = {
                "opponent_id": opponent_id,
                "seed": seed,
                "candidate_first": first,
                "our_reward": our,
                "opp_reward": opp,
                "status": status,
                "captured_at": utc_now(),
            }
            append_jsonl(jsonl_path, row)


def build_report(prereg, rows, identity, packaged=None):
    vs_0909 = summarize_match(rows, OPP_0909)
    vs_tschinkel = summarize_match(rows, OPP_TSCHINKEL)
    report = {
        "id": prereg["id"],
        "card": prereg["card"],
        "captured_at": utc_now(),
        "identity": identity,
        "vs_0909": vs_0909,
        "vs_tschinkel": vs_tschinkel,
        "passed": False,
        "package": packaged,
        "root_main_unchanged": True,
    }
    report["passed"] = smoke_pass(report)
    report["fail_reason"] = fail_reason(report)
    report["decision"] = (
        "DECIDED_ACCEPT_PACKAGE" if report["passed"] else "DECIDED_REJECT"
    )
    return report


def cmd_smoke(args):
    prereg = load_prereg()
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "smoke_games.jsonl"
    identity = check_identity()
    write_json(out_dir / "identity.json", identity)
    if identity["status"] != "ok":
        report = build_report(prereg, [], identity)
        write_json(out_dir / "decision.json", report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 1
    seeds = smoke_seeds(prereg)
    _play_pair(GURU_MAIN, CONTROL_MAIN, OPP_0909, seeds, jsonl_path)
    _play_pair(GURU_MAIN, TSCHINKEL_MAIN, OPP_TSCHINKEL, seeds, jsonl_path)
    rows = load_jsonl(jsonl_path)
    report = build_report(prereg, rows, identity)
    write_json(out_dir / "survey.json", {
        "vs_0909": report["vs_0909"],
        "vs_tschinkel": report["vs_tschinkel"],
        "passed": report["passed"],
        "fail_reason": report["fail_reason"],
    })
    write_json(out_dir / "decision.json", report)
    print(json.dumps({
        "passed": report["passed"],
        "fail_reason": report["fail_reason"],
        "vs_0909": {
            "n": report["vs_0909"]["n"],
            "wins": report["vs_0909"]["wins"],
            "draws": report["vs_0909"]["draws"],
            "losses": report["vs_0909"]["losses"],
            "paired_score": report["vs_0909"]["paired_score"],
            "crashes": report["vs_0909"]["crashes"],
        },
        "vs_tschinkel": {
            "n": report["vs_tschinkel"]["n"],
            "wins": report["vs_tschinkel"]["wins"],
            "draws": report["vs_tschinkel"]["draws"],
            "losses": report["vs_tschinkel"]["losses"],
            "paired_score": report["vs_tschinkel"]["paired_score"],
            "crashes": report["vs_tschinkel"]["crashes"],
        },
    }, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


def cmd_package(args):
    identity = check_identity()
    if identity["status"] != "ok":
        print(json.dumps(identity, indent=2, ensure_ascii=False))
        return 1
    dest = Path(args.out) if args.out else ROOT / "dist" / "sub-guru-isolated-challenger.tar.gz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    build_from_dir(str(dest), str(GURU_DIR))
    info = inspect(str(dest))
    report = {
        "archive": str(dest),
        "identity": identity,
        "members": info["names"],
        "has_root_main": info["has_root_main"],
        "size": info["size"],
        "root_main_unchanged": True,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not info["has_root_main"] or "actions.json" not in info["names"]:
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Isolated Guru challenger smoke/package")
    sub = parser.add_subparsers(dest="command", required=True)
    smoke = sub.add_parser("smoke")
    smoke.add_argument("--out")
    pkg = sub.add_parser("package")
    pkg.add_argument("-o", "--out")
    args = parser.parse_args(argv)
    if args.command == "smoke":
        return cmd_smoke(args)
    if args.command == "package":
        return cmd_package(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
