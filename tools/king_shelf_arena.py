#!/usr/bin/env python3
"""Production King versus every loadable opponent-shelf row.

Offline only. Absolute per-seed W/D/L for root main.py (buy 30 / sell 25)
against IsolatedFileAgent opponents. This is not a paired gate versus another
King, and it does not authorize upload or package adoption.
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

from tools.opponent_shelf import load_catalog, resolve_path, sha256_file  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, cvar10, run_game, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg" / "king_shelf_arena.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = ROOT / "src" / "agent" / "experiments" / "results" / "king_shelf_arena"
CONTROL_RELATIVE = "main.py"
SKIP_IDS = ("king-buy30",)
SEED_BLOCK = "4400-4411"
SEATS = (True, False)
KING_ID = "king-buy30"
TSCHINKEL_ID = "tschinkel-router"


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def survey_seeds(prereg=None):
    spec = (prereg or load_prereg())["splits"]["survey"]
    return seed_range(spec["lo"], spec["hi"])


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def append_jsonl(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def game_key(opponent_id, seed, candidate_first):
    return (opponent_id, int(seed), bool(candidate_first))


def index_games(rows):
    return {
        game_key(row["opponent_id"], row["seed"], row["candidate_first"]): row
        for row in rows
    }


def digest_index(catalog):
    by_digest = {}
    for row in catalog.get("agents", []):
        digest = row.get("g0_pass_digest")
        if not digest:
            continue
        by_digest.setdefault(digest, []).append(row["agent_id"])
    return by_digest


def fingerprint_family(row, catalog):
    digest = row.get("g0_pass_digest")
    members = digest_index(catalog).get(digest, [])
    if KING_ID in members:
        return "king-fingerprint"
    if TSCHINKEL_ID in members:
        return "tschinkel-fingerprint"
    if len(members) > 1:
        return "shared-fingerprint"
    return "distinct"


def file_ok(row, root=ROOT):
    path = resolve_path(row, root)
    if not path.is_file():
        return False, "missing file", path
    expected = row.get("source_sha256")
    if expected and sha256_file(path) != expected:
        return False, "hash drift", path
    return True, str(path), path


def select_opponents(catalog, root=ROOT, include_untracked=True):
    playable = []
    skipped = []
    for row in catalog.get("agents", []):
        agent_id = row.get("agent_id")
        if agent_id in SKIP_IDS:
            skipped.append({
                "agent_id": agent_id,
                "reason": "skip_self",
                "license_status": row.get("license_status"),
            })
            continue
        if row.get("kind") == "research_untracked" and not include_untracked:
            skipped.append({
                "agent_id": agent_id,
                "reason": "untracked_disabled",
                "license_status": row.get("license_status"),
            })
            continue
        ok, detail, path = file_ok(row, root)
        if not ok:
            skipped.append({
                "agent_id": agent_id,
                "reason": detail,
                "license_status": row.get("license_status"),
                "path": row.get("path"),
            })
            continue
        playable.append({
            "agent_id": agent_id,
            "path": str(path),
            "kind": row.get("kind"),
            "license_status": row.get("license_status"),
            "g0_pass_digest": row.get("g0_pass_digest"),
            "fingerprint_family": fingerprint_family(row, catalog),
            "fingerprint_mates": [
                other for other in digest_index(catalog).get(
                    row.get("g0_pass_digest"), [])
                if other != agent_id
            ],
        })
    return playable, skipped


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def summarize_opponent(opponent, rows):
    ours = [row for row in rows if row["opponent_id"] == opponent["agent_id"]]
    games = [
        (row["seed"], float(row["our_reward"]), float(row["opp_reward"]),
         row["status"])
        for row in ours
    ]
    clusters = seed_cluster_summary(games) if games else {
        "n": 0, "wins": 0, "draws": 0, "losses": 0,
        "paired_score": 0.0, "ci_low": 0.0, "ci_high": 0.0,
        "cluster_rule": "per_game_wdl_mean_by_seed", "rows": [],
    }
    margins = [float(row["our_reward"]) - float(row["opp_reward"]) for row in ours]
    rewards = [float(row["our_reward"]) for row in ours]
    exact_ties = sum(
        1 for row in ours
        if float(row["our_reward"]) == float(row["opp_reward"])
    )
    crashes = sum(1 for row in ours if row.get("status") != "DONE")
    score = clusters["paired_score"]
    return {
        "opponent_id": opponent["agent_id"],
        "license_status": opponent.get("license_status"),
        "fingerprint_family": opponent.get("fingerprint_family"),
        "fingerprint_mates": opponent.get("fingerprint_mates", []),
        "kind": opponent.get("kind"),
        "n": clusters["n"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "king_seed_score": score,
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "cluster_rule": clusters["cluster_rule"],
        "game_count": len(ours),
        "exact_cash_ties": exact_ties,
        "crashes": crashes,
        "mean_margin": (sum(margins) / len(margins)) if margins else 0.0,
        "median_margin": median(margins),
        "gap_lt_100_share": (
            sum(1 for margin in margins if abs(margin) < 100) / len(margins)
            if margins else 0.0
        ),
        "mean_king_reward": (sum(rewards) / len(rewards)) if rewards else 0.0,
        "cvar10_king_reward": cvar10(rewards) if rewards else 0.0,
        "point_estimate_opponent_ahead": bool(games) and score < 0.5,
        "note": (
            "king_seed_score is absolute King vs this opponent. "
            "It is not paired_cluster_value versus another King."
        ),
    }


def summarize_arena(opponents, rows, skipped):
    reports = [summarize_opponent(opponent, rows) for opponent in opponents]
    reports.sort(key=lambda item: (
        item["king_seed_score"],
        item["opponent_id"],
    ))
    license_review = [
        {
            "opponent_id": item["opponent_id"],
            "license_status": item["license_status"],
            "fingerprint_family": item["fingerprint_family"],
            "king_seed_score": item["king_seed_score"],
        }
        for item in reports
        if item["point_estimate_opponent_ahead"]
        and item["fingerprint_family"] not in (
            "king-fingerprint", "tschinkel-fingerprint")
        and item["license_status"] != "ours"
    ]
    return {
        "split": "survey",
        "control": CONTROL_RELATIVE,
        "opening": "buy 30 / sell 25",
        "seeds": SEED_BLOCK,
        "skipped": skipped,
        "opponents": reports,
        "license_review_candidates": license_review,
        "crashes": sum(item["crashes"] for item in reports),
    }


def mark_seeds_consumed(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    block = SEED_BLOCK
    if block not in document.setdefault("do_not_reuse", []):
        document["do_not_reuse"].append(block)
    document.setdefault("consumed_allocations", {})["king_shelf_arena"] = {
        "card": "CARD-KING-SHELF-ARENA",
        "survey": {"lo": 4400, "hi": 4411},
        "status": "SURVEY_STARTED",
        "note": "Diagnostic arena. Do not reuse 4400-4411.",
    }
    reserved = document.setdefault("reserved_future_blocks", {})
    reserved["king_shelf_arena"] = {
        "card": "CARD-KING-SHELF-ARENA",
        "branch": "exp/win/king-shelf-arena",
        "survey": {"lo": 4400, "hi": 4411},
        "status": "SURVEY_STARTED",
    }
    status = reserved.get("reservation_status", "")
    note = " 4400-4411 reserved by CARD-KING-SHELF-ARENA survey."
    if "4400-4411" not in status:
        reserved["reservation_status"] = (status + note).strip()
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return document


def planned_jobs(opponents, seeds):
    jobs = []
    for opponent in opponents:
        for seed in seeds:
            for candidate_first in SEATS:
                jobs.append({
                    "opponent_id": opponent["agent_id"],
                    "opponent_path": opponent["path"],
                    "seed": seed,
                    "candidate_first": candidate_first,
                })
    return jobs


def run_jobs(opponents, seeds, jsonl_path, control_path):
    jobs = planned_jobs(opponents, seeds)
    done = index_games(load_jsonl(jsonl_path))
    remaining = [
        job for job in jobs
        if game_key(job["opponent_id"], job["seed"],
                    job["candidate_first"]) not in done
    ]
    print("checkpoint %s done=%d remaining=%d" % (
        jsonl_path, len(done), len(remaining)))
    by_opponent = {}
    for job in remaining:
        by_opponent.setdefault(job["opponent_id"], []).append(job)
    for opponent_id, pair_jobs in by_opponent.items():
        opp_path = pair_jobs[0]["opponent_path"]
        print("start opponent=%s games=%d" % (opponent_id, len(pair_jobs)))
        with IsolatedFileAgent(str(control_path)) as king, \
                IsolatedFileAgent(opp_path) as opp:
            for job in pair_jobs:
                reset_failure = None
                for actor in (king, opp):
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
                        opp, job["seed"], job["candidate_first"], king)
                    error = None
                row = {
                    "opponent_id": opponent_id,
                    "seed": job["seed"],
                    "candidate_first": job["candidate_first"],
                    "our_reward": our_reward,
                    "opp_reward": opp_reward,
                    "status": status,
                }
                if error:
                    row["error"] = error
                append_jsonl(jsonl_path, row)
                print("%s seed=%s seat0=%s king=%.1f opp=%.1f %s" % (
                    opponent_id, job["seed"], job["candidate_first"],
                    our_reward, opp_reward, status))
    return load_jsonl(jsonl_path)


def cmd_plan(args):
    catalog = load_catalog()
    include = not args.git_only
    playable, skipped = select_opponents(
        catalog, include_untracked=include)
    document = {
        "status": "PLANNED",
        "captured_at": utc_now(),
        "include_untracked": include,
        "control": str(ROOT / CONTROL_RELATIVE),
        "seeds": survey_seeds(),
        "playable": playable,
        "skipped": skipped,
        "planned_games": len(playable) * len(survey_seeds()) * len(SEATS),
    }
    out = Path(args.out) if args.out else DEFAULT_OUT / "plan.json"
    write_json(out, document)
    print(json.dumps({
        "playable": [row["agent_id"] for row in playable],
        "skipped": skipped,
        "planned_games": document["planned_games"],
        "out": str(out),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_survey(args):
    prereg = load_prereg()
    catalog = load_catalog()
    include = not args.git_only
    playable, skipped = select_opponents(
        catalog, include_untracked=include)
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    lock_path = out_dir / "plan.json"
    write_json(lock_path, {
        "status": "RUNNING",
        "captured_at": utc_now(),
        "card": prereg["card"],
        "include_untracked": include,
        "control": str(ROOT / CONTROL_RELATIVE),
        "seeds": survey_seeds(prereg),
        "playable": playable,
        "skipped": skipped,
    })
    if not args.skip_seed_consume:
        mark_seeds_consumed()
    jsonl_path = out_dir / "survey_games.jsonl"
    rows = run_jobs(
        playable, survey_seeds(prereg), jsonl_path, ROOT / CONTROL_RELATIVE)
    report = summarize_arena(playable, rows, skipped)
    report["captured_at"] = utc_now()
    report["games"] = len(rows)
    write_json(out_dir / "survey.json", report)
    print(json.dumps({
        "games": len(rows),
        "crashes": report["crashes"],
        "playable": len(playable),
        "skipped": len(skipped),
        "license_review_candidates": [
            item["opponent_id"] for item in report["license_review_candidates"]
        ],
        "out": str(out_dir / "survey.json"),
    }, indent=2, ensure_ascii=False))
    return 0 if report["crashes"] == 0 else 1


def build_parser():
    parser = argparse.ArgumentParser(
        description="King versus opponent-shelf arena (diagnostic, no upload)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("--git-only", action="store_true")
    plan.add_argument("--out", default=None)
    plan.set_defaults(func=cmd_plan)
    survey = sub.add_parser("survey")
    survey.add_argument("--git-only", action="store_true")
    survey.add_argument("--out", default=None)
    survey.add_argument("--skip-seed-consume", action="store_true")
    survey.set_defaults(func=cmd_survey)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
