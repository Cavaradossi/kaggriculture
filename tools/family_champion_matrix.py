#!/usr/bin/env python3
"""Family-champion round-robin. Diagnostic only. No upload.

IsolatedFileAgent both seats. 0909 is a control seat, not the ontology.
Same-fingerprint rows are collisions, not extra families.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.king_shelf_arena import (  # noqa: E402
    append_jsonl,
    file_ok,
    load_jsonl,
    median,
    utc_now,
    write_json,
)
from tools.opponent_shelf import load_catalog  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent, run_game, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg" / "family_champion_matrix.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = (
    ROOT / "src" / "agent" / "experiments" / "results" / "family_champion_matrix"
)
CONTROL_RELATIVE = "main.py"
CONTROL_ID = "production-0909"
GURU_ID = "oss-guru-economic-policy"
TSCHINKEL_ID = "tschinkel-router"
AURAX_ID = "oss-aurax7-reactive-router"
SEED_BLOCK = "4844-4851"
SEATS = (True, False)
CONTROL_DIGEST = (
    "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
)
FAMILY_ORDER = (GURU_ID, TSCHINKEL_ID, AURAX_ID, CONTROL_ID)


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def survey_seeds(prereg=None):
    spec = (prereg or load_prereg())["splits"]["survey"]
    return seed_range(spec["lo"], spec["hi"])


def pair_id(left, right):
    a, b = sorted((left, right))
    return "%s|%s" % (a, b)


def row_key(pid, seed, a_first):
    return "%s|%s|%s" % (pid, int(seed), int(bool(a_first)))


def index_rows(rows):
    return {
        row_key(row["pair_id"], row["seed"], row["a_first"]): row
        for row in rows
    }


def digest_index(catalog):
    by_digest = {}
    for row in catalog.get("agents", []):
        digest = row.get("g0_pass_digest")
        if digest:
            by_digest.setdefault(digest, []).append(row["agent_id"])
    return by_digest


def family_label(agent_id, digest, catalog):
    if agent_id == CONTROL_ID or digest == CONTROL_DIGEST:
        return "0909-control"
    members = digest_index(catalog).get(digest, [])
    if TSCHINKEL_ID in members or agent_id == TSCHINKEL_ID:
        return "tschinkel"
    if AURAX_ID in members or agent_id == AURAX_ID:
        return "shopforge"
    if agent_id == GURU_ID:
        return "tape-shoprouter-13"
    if len(members) > 1:
        return "shared-fingerprint"
    return "distinct"


def resolve_agent(agent_id, catalog, root=ROOT):
    if agent_id == CONTROL_ID:
        path = root / CONTROL_RELATIVE
        if not path.is_file():
            return None, {
                "agent_id": agent_id,
                "reason": "missing file",
                "path": CONTROL_RELATIVE,
            }
        return {
            "agent_id": agent_id,
            "path": str(path),
            "kind": "production",
            "license_status": "ours",
            "g0_pass_digest": CONTROL_DIGEST,
            "fingerprint_family": "0909-control",
            "fingerprint_mates": [],
        }, None
    by_id = {row["agent_id"]: row for row in catalog.get("agents", [])}
    row = by_id.get(agent_id)
    if row is None:
        return None, {
            "agent_id": agent_id,
            "reason": "missing shelf row",
        }
    ok, detail, path = file_ok(row, root)
    if not ok:
        return None, {
            "agent_id": agent_id,
            "reason": detail,
            "path": row.get("path"),
            "license_status": row.get("license_status"),
        }
    digest = row.get("g0_pass_digest")
    mates = [
        other for other in digest_index(catalog).get(digest, [])
        if other != agent_id
    ]
    return {
        "agent_id": agent_id,
        "path": str(path),
        "kind": row.get("kind"),
        "license_status": row.get("license_status"),
        "g0_pass_digest": digest,
        "fingerprint_family": family_label(agent_id, digest, catalog),
        "fingerprint_mates": mates,
    }, None


def select_agents(catalog, prereg=None, root=ROOT):
    prereg = prereg or load_prereg()
    reps = prereg["family_reps"]
    wanted = [
        reps["tape_shoprouter_13"],
        reps["tschinkel"],
        reps["shopforge"],
        reps["control_seat_only"],
    ]
    playable = []
    skipped = []
    seen_digest = {}
    for agent_id in wanted:
        agent, skip = resolve_agent(agent_id, catalog, root)
        if skip is not None:
            skipped.append(skip)
            continue
        digest = agent.get("g0_pass_digest")
        prior = seen_digest.get(digest)
        if digest and prior and prior != agent_id:
            skipped.append({
                "agent_id": agent_id,
                "reason": "same_fingerprint_collision",
                "collision_with": prior,
                "g0_pass_digest": digest,
            })
            continue
        if digest:
            seen_digest[digest] = agent_id
        playable.append(agent)
    return playable, skipped


def planned_pairs(playable):
    by_id = {row["agent_id"]: row for row in playable}
    ordered = [agent_id for agent_id in FAMILY_ORDER if agent_id in by_id]
    pairs = []
    for left, right in itertools.combinations(ordered, 2):
        a_id, b_id = sorted((left, right))
        pairs.append({
            "pair_id": pair_id(a_id, b_id),
            "agent_a": by_id[a_id],
            "agent_b": by_id[b_id],
            "display": "%s vs %s" % (left, right),
        })
    return pairs


def classify_point(score, wins, losses):
    if score > 0.5 and wins > losses:
        return "still_ahead"
    if score < 0.5 and losses > wins:
        return "collapse"
    return "split"


def summarize_pair(pair, rows):
    subset = [row for row in rows if row.get("pair_id") == pair["pair_id"]]
    a_id = pair["agent_a"]["agent_id"]
    b_id = pair["agent_b"]["agent_id"]
    games_a = [
        (row["seed"], float(row["a_reward"]), float(row["b_reward"]),
         row["status"])
        for row in subset
    ]
    cluster_a = seed_cluster_summary(games_a) if games_a else {
        "n": 0, "wins": 0, "draws": 0, "losses": 0,
        "paired_score": 0.0, "ci_low": 0.0, "ci_high": 0.0, "rows": [],
    }
    games_b = [
        (row["seed"], float(row["b_reward"]), float(row["a_reward"]),
         row["status"])
        for row in subset
    ]
    cluster_b = seed_cluster_summary(games_b) if games_b else cluster_a
    margins = [
        float(row["a_reward"]) - float(row["b_reward"]) for row in subset
    ]
    crashes = sum(1 for row in subset if row.get("status") != "DONE")
    label = classify_point(
        cluster_a["paired_score"], cluster_a["wins"], cluster_a["losses"])
    return {
        "pair_id": pair["pair_id"],
        "display": pair["display"],
        "agent_a": a_id,
        "agent_b": b_id,
        "n": cluster_a["n"],
        "a_wins": cluster_a["wins"],
        "a_draws": cluster_a["draws"],
        "a_losses": cluster_a["losses"],
        "a_seed_score": cluster_a["paired_score"],
        "a_ci_low": cluster_a["ci_low"],
        "a_ci_high": cluster_a["ci_high"],
        "b_seed_score": cluster_b["paired_score"] if games_b else 0.0,
        "game_count": len(subset),
        "crashes": crashes,
        "median_margin_a_minus_b": median(margins),
        "point_estimate": label,
        "note": (
            "Wilson is descriptive only. No STRICTLY_BETTER promotion. "
            "Extra cash on a still-L is not a win."
        ),
    }


def guru_verdict(reports):
    verdicts = {}
    for report in reports:
        if GURU_ID not in (report["agent_a"], report["agent_b"]):
            continue
        other = (
            report["agent_b"] if report["agent_a"] == GURU_ID
            else report["agent_a"]
        )
        if report["agent_a"] == GURU_ID:
            label = report["point_estimate"]
            score = report["a_seed_score"]
        else:
            label = classify_point(
                report["b_seed_score"],
                report["a_losses"],
                report["a_wins"],
            )
            score = report["b_seed_score"]
        verdicts[other] = {
            "point_estimate": label,
            "guru_seed_score": score,
            "pair_id": report["pair_id"],
        }
    return verdicts


def summarize_matrix(pairs, rows, skipped, playable):
    reports = [summarize_pair(pair, rows) for pair in pairs]
    return {
        "split": "survey",
        "seeds": SEED_BLOCK,
        "playable": [row["agent_id"] for row in playable],
        "skipped": skipped,
        "pairs": reports,
        "guru_vs": guru_verdict(reports),
        "crashes": sum(item["crashes"] for item in reports),
        "license_review": "forbidden_on_this_card",
        "upload": "forbidden",
        "promotion": "forbidden",
    }


def mark_seeds_consumed(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    block = SEED_BLOCK
    if block not in document.setdefault("do_not_reuse", []):
        document["do_not_reuse"].append(block)
    document.setdefault("consumed_allocations", {})["family_champion_matrix"] = {
        "card": "CARD-FAMILY-CHAMPION-MATRIX",
        "survey": {"lo": 4844, "hi": 4851},
        "status": "SURVEY_STARTED",
        "note": "Diagnostic round-robin. Do not reuse 4844-4851.",
    }
    reserved = document.setdefault("reserved_future_blocks", {})
    reserved["family_champion_matrix"] = {
        "card": "CARD-FAMILY-CHAMPION-MATRIX",
        "branch": "exp/win/family-champion-matrix",
        "survey": {"lo": 4844, "hi": 4851},
        "status": "SURVEY_STARTED",
    }
    status = reserved.get("reservation_status", "")
    note = " CARD-FAMILY-CHAMPION-MATRIX survey 4844-4851."
    if "4844-4851" not in status:
        reserved["reservation_status"] = (status + note).strip()
    path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return document


def planned_jobs(pairs, seeds):
    jobs = []
    for pair in pairs:
        for seed in seeds:
            for a_first in SEATS:
                jobs.append({
                    "pair_id": pair["pair_id"],
                    "agent_a": pair["agent_a"]["agent_id"],
                    "agent_b": pair["agent_b"]["agent_id"],
                    "path_a": pair["agent_a"]["path"],
                    "path_b": pair["agent_b"]["path"],
                    "seed": seed,
                    "a_first": a_first,
                })
    return jobs


def run_jobs(pairs, seeds, jsonl_path):
    jobs = planned_jobs(pairs, seeds)
    done = index_rows(load_jsonl(jsonl_path))
    remaining = [
        job for job in jobs
        if row_key(job["pair_id"], job["seed"], job["a_first"]) not in done
    ]
    print("checkpoint %s done=%d remaining=%d" % (
        jsonl_path, len(done), len(remaining)))
    by_pair = {}
    for job in remaining:
        by_pair.setdefault(job["pair_id"], []).append(job)
    for pid, pair_jobs in by_pair.items():
        path_a = pair_jobs[0]["path_a"]
        path_b = pair_jobs[0]["path_b"]
        print("start pair=%s games=%d" % (pid, len(pair_jobs)))
        with IsolatedFileAgent(path_a) as agent_a, \
                IsolatedFileAgent(path_b) as agent_b:
            for job in pair_jobs:
                reset_failure = None
                for actor in (agent_a, agent_b):
                    try:
                        actor.reset()
                    except BaseException as exc:
                        reset_failure = repr(exc)
                        break
                if reset_failure:
                    a_reward, b_reward, status = 0.0, 0.0, "CRASH"
                    error = reset_failure
                else:
                    a_reward, b_reward, status = run_game(
                        agent_b, job["seed"], job["a_first"], agent_a)
                    error = None
                row = {
                    "pair_id": job["pair_id"],
                    "agent_a": job["agent_a"],
                    "agent_b": job["agent_b"],
                    "seed": job["seed"],
                    "a_first": job["a_first"],
                    "a_reward": a_reward,
                    "b_reward": b_reward,
                    "status": status,
                    "captured_at": utc_now(),
                }
                if error:
                    row["error"] = error
                append_jsonl(jsonl_path, row)
                print("%s seed=%s a_first=%s a=%.1f b=%.1f %s" % (
                    pid, job["seed"], job["a_first"],
                    a_reward, b_reward, status))
    return load_jsonl(jsonl_path)


def cmd_plan(args):
    prereg = load_prereg()
    catalog = load_catalog()
    playable, skipped = select_agents(catalog, prereg=prereg)
    pairs = planned_pairs(playable)
    seeds = survey_seeds(prereg)
    document = {
        "status": "PLANNED",
        "captured_at": utc_now(),
        "seeds": seeds,
        "playable": playable,
        "skipped": skipped,
        "pairs": [pair["display"] for pair in pairs],
        "planned_games": len(pairs) * len(seeds) * len(SEATS),
    }
    out = Path(args.out) if args.out else DEFAULT_OUT / "plan.json"
    write_json(out, document)
    print(json.dumps({
        "playable": [row["agent_id"] for row in playable],
        "skipped": skipped,
        "pairs": document["pairs"],
        "planned_games": document["planned_games"],
        "out": str(out),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_survey(args):
    prereg = load_prereg()
    catalog = load_catalog()
    playable, skipped = select_agents(catalog, prereg=prereg)
    pairs = planned_pairs(playable)
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "plan.json", {
        "status": "RUNNING",
        "captured_at": utc_now(),
        "card": prereg["card"],
        "seeds": survey_seeds(prereg),
        "playable": playable,
        "skipped": skipped,
        "pairs": [pair["display"] for pair in pairs],
    })
    if not args.skip_seed_consume:
        mark_seeds_consumed()
    jsonl_path = out_dir / "survey_games.jsonl"
    rows = run_jobs(pairs, survey_seeds(prereg), jsonl_path)
    report = summarize_matrix(pairs, rows, skipped, playable)
    report["captured_at"] = utc_now()
    report["games"] = len(rows)
    write_json(out_dir / "survey.json", report)
    print(json.dumps({
        "games": len(rows),
        "crashes": report["crashes"],
        "playable": report["playable"],
        "skipped": skipped,
        "guru_vs": report["guru_vs"],
        "out": str(out_dir / "survey.json"),
    }, indent=2, ensure_ascii=False))
    return 0 if report["crashes"] == 0 else 1


def cmd_summarize(args):
    prereg = load_prereg()
    catalog = load_catalog()
    playable, skipped = select_agents(catalog, prereg=prereg)
    pairs = planned_pairs(playable)
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    rows = load_jsonl(out_dir / "survey_games.jsonl")
    report = summarize_matrix(pairs, rows, skipped, playable)
    report["captured_at"] = utc_now()
    report["games"] = len(rows)
    write_json(out_dir / "survey.json", report)
    print(json.dumps({
        "games": len(rows),
        "crashes": report["crashes"],
        "guru_vs": report["guru_vs"],
        "out": str(out_dir / "survey.json"),
    }, indent=2, ensure_ascii=False))
    return 0 if report["crashes"] == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Family-champion round-robin (diagnostic, no upload)")
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("--out")
    survey = sub.add_parser("survey")
    survey.add_argument("--out")
    survey.add_argument("--skip-seed-consume", action="store_true")
    summarize = sub.add_parser("summarize")
    summarize.add_argument("--out")
    args = parser.parse_args(argv)
    if args.command == "plan":
        return cmd_plan(args)
    if args.command == "survey":
        return cmd_survey(args)
    if args.command == "summarize":
        return cmd_summarize(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
