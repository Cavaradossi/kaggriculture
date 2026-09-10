#!/usr/bin/env python3
"""Out-of-family paired panel: buy-32/hold-5 versus production buy-30.

Offline only. Both seats are IsolatedFileAgent file paths. Candidate versus
each locked opponent and control versus the same opponent share seeds and
seats. The promotion event is whether the candidate's per-seed W/D/L mean
beats the control's, not whether the candidate's absolute win rate versus
that opponent exceeds 0.5.

Do not import root main.py as a seat callable.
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

from tools.opponent_shelf import (  # noqa: E402
    extract_all,
    load_catalog,
    resolve_path,
    sha256_file,
)
from tools.winrate_gate import (  # noqa: E402
    IsolatedFileAgent,
    classify_verdict,
    cvar10,
    run_game,
    seed_cluster_summary,
)

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg"
    / "buy32_hold5_out_of_family_panel.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = (
    ROOT / "src" / "agent" / "experiments" / "results"
    / "buy32_hold5_out_of_family_panel"
)
REQUIRED_OPPONENT = "tschinkel-router"
SECOND_CHOICE_ORDER = ("oss-shop-router-0909", "oss-seven-turn-rescue")
DIGEST_EXCLUDE_IDS = (
    "king-buy30",
    "tschinkel-router",
    "q32-buy32-hold5",
    "buy16-hold0",
)
FORBIDDEN_OPPONENTS = ("king-buy30", "buy16-hold0")
CANDIDATE_ID = "q32-buy32-hold5"
CONTROL_RELATIVE = "main.py"
UPLOAD_CONSIDERATION_DEADLINE = datetime(2026, 9, 23, 23, 59, 0, tzinfo=timezone.utc)
SEED_BLOCK = "4206-4397"
SPLITS = {
    "train": (4206, 4269),
    "validation": (4270, 4333),
    "holdout": (4334, 4397),
}
SPLIT_ORDER = ("train", "validation", "holdout")
ROLES = ("candidate", "control")
SEATS = (True, False)


def load_prereg(path=None):
    target = Path(path or PREREG_PATH)
    return json.loads(target.read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def seeds_for_split(name, prereg=None):
    document = prereg or load_prereg()
    spec = document["splits"][name]
    return seed_range(spec["lo"], spec["hi"])


def row_by_id(catalog):
    return {row["agent_id"]: row for row in catalog.get("agents", [])}


def excluded_digests(catalog):
    by_id = row_by_id(catalog)
    out = set()
    for agent_id in DIGEST_EXCLUDE_IDS:
        row = by_id.get(agent_id)
        if row and row.get("g0_pass_digest"):
            out.add(row["g0_pass_digest"])
    return out


def file_ok(row, root=ROOT):
    path = resolve_path(row, root)
    if not path.is_file():
        return False, "missing file"
    expected = row.get("source_sha256")
    if expected and sha256_file(path) != expected:
        return False, "hash drift"
    return True, str(path)


def select_second_opponent(catalog, root=ROOT):
    by_id = row_by_id(catalog)
    blocked = excluded_digests(catalog)
    reasons = []
    for agent_id in SECOND_CHOICE_ORDER:
        row = by_id.get(agent_id)
        if row is None:
            reasons.append("%s not in shelf" % agent_id)
            continue
        if agent_id in FORBIDDEN_OPPONENTS:
            reasons.append("%s forbidden" % agent_id)
            continue
        digest = row.get("g0_pass_digest")
        if not digest:
            reasons.append("%s missing g0_pass_digest" % agent_id)
            continue
        if digest in blocked:
            reasons.append("%s digest collides with excluded identity" % agent_id)
            continue
        ok, detail = file_ok(row, root)
        if not ok:
            reasons.append("%s %s" % (agent_id, detail))
            continue
        return row, reasons
    return None, reasons


def lock_panel(catalog=None, root=ROOT, consume_seeds=False, now=None):
    catalog = catalog if catalog is not None else load_catalog()
    by_id = row_by_id(catalog)
    failures = []
    required = by_id.get(REQUIRED_OPPONENT)
    if required is None:
        failures.append("required opponent missing from shelf: %s" % REQUIRED_OPPONENT)
    else:
        ok, detail = file_ok(required, root)
        if not ok:
            failures.append("%s %s" % (REQUIRED_OPPONENT, detail))
        digest = required.get("g0_pass_digest")
        if not digest:
            failures.append("%s missing g0_pass_digest" % REQUIRED_OPPONENT)
    candidate = by_id.get(CANDIDATE_ID)
    if candidate is None:
        failures.append("candidate missing from shelf: %s" % CANDIDATE_ID)
    else:
        ok, detail = file_ok(candidate, root)
        if not ok:
            failures.append("%s %s" % (CANDIDATE_ID, detail))
    control_path = root / CONTROL_RELATIVE
    if not control_path.is_file():
        failures.append("control missing: %s" % control_path)
    second, second_reasons = select_second_opponent(catalog, root)
    if second is None:
        failures.append("no second out-of-family opponent")
        failures.extend(second_reasons)
    if failures:
        return {
            "status": "BLOCKED",
            "failures": failures,
            "second_choice_reasons": second_reasons,
            "locked_at": None,
            "opponents": [],
            "seeds_consumed": False,
        }
    required_digest = required["g0_pass_digest"]
    second_digest = second["g0_pass_digest"]
    if required_digest == second_digest:
        return {
            "status": "BLOCKED",
            "failures": ["second opponent digest equals tschinkel-router"],
            "second_choice_reasons": second_reasons,
            "locked_at": None,
            "opponents": [],
            "seeds_consumed": False,
        }
    locked_at = (now or datetime.now(timezone.utc)).isoformat()
    document = {
        "status": "LOCKED",
        "locked_at": locked_at,
        "failures": [],
        "second_choice_reasons": second_reasons,
        "candidate": {
            "agent_id": CANDIDATE_ID,
            "path": candidate["path"],
            "source_sha256": candidate["source_sha256"],
            "g0_pass_digest": candidate.get("g0_pass_digest"),
            "opening": "buy 32 / hold 5",
        },
        "control": {
            "path": CONTROL_RELATIVE,
            "opening": "buy 30 / sell 25",
            "loader": "IsolatedFileAgent",
        },
        "opponents": [
            {
                "agent_id": required["agent_id"],
                "path": required["path"],
                "source_sha256": required["source_sha256"],
                "g0_pass_digest": required_digest,
                "kind": required.get("kind"),
            },
            {
                "agent_id": second["agent_id"],
                "path": second["path"],
                "source_sha256": second["source_sha256"],
                "g0_pass_digest": second_digest,
                "kind": second.get("kind"),
            },
        ],
        "seeds_consumed": False,
        "do_not_reuse": SEED_BLOCK,
    }
    if consume_seeds:
        mark_seeds_consumed(SEED_REGISTRY)
        document["seeds_consumed"] = True
    return document


def mark_seeds_consumed(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    registry = json.loads(path.read_text(encoding="utf-8"))
    if SEED_BLOCK not in registry.setdefault("do_not_reuse", []):
        registry["do_not_reuse"].append(SEED_BLOCK)
    consumed = registry.setdefault("consumed_allocations", {})
    consumed["buy32_hold5_out_of_family_panel"] = {
        "card": "CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL",
        "train": {"lo": 4206, "hi": 4269},
        "validation": {"lo": 4270, "hi": 4333, "unread_until_train_pass": True},
        "holdout": {"lo": 4334, "hi": 4397, "sealed": True},
        "status": "PANEL_LOCKED_SEEDS_RESERVED",
        "note": "Reserved after panel lock. Later unread splits stay closed.",
    }
    reserved = registry.setdefault("reserved_future_blocks", {})
    reserved["buy32_hold5_out_of_family_panel"] = {
        "card": "CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL",
        "branch": "exp/win/buy32-hold5-out-of-family-panel",
        "train": {"lo": 4206, "hi": 4269},
        "validation": {"lo": 4270, "hi": 4333, "unread_until_train_pass": True},
        "holdout": {"lo": 4334, "hi": 4397, "sealed": True},
        "status": "PANEL_LOCKED_SEEDS_RESERVED",
    }
    note = reserved.get("reservation_status", "")
    extra = " 4206-4397 reserved by CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL after panel lock."
    if extra.strip() not in note:
        reserved["reservation_status"] = (note + extra).strip()
    path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return registry


def game_key(opponent_id, role, seed, candidate_first):
    return "%s|%s|%s|%s" % (opponent_id, role, seed, int(bool(candidate_first)))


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


def index_games(rows):
    return {
        game_key(row["opponent_id"], row["role"], row["seed"],
                 row["candidate_first"]): row
        for row in rows
    }


def planned_jobs(lock, seeds):
    jobs = []
    for opponent in lock["opponents"]:
        for role in ROLES:
            for seed in seeds:
                for candidate_first in SEATS:
                    jobs.append({
                        "opponent_id": opponent["agent_id"],
                        "opponent_path": opponent["path"],
                        "role": role,
                        "seed": seed,
                        "candidate_first": candidate_first,
                    })
    return jobs


def games_to_tuples(rows):
    return [
        (row["seed"], float(row["our_reward"]), float(row["opp_reward"]),
         row["status"])
        for row in rows
    ]


def paired_cluster_value(candidate_outcome, control_outcome):
    if candidate_outcome > control_outcome:
        return 1.0
    if candidate_outcome < control_outcome:
        return 0.0
    return 0.5


def paired_games_from_outcomes(candidate_rows, control_rows):
    control_by_seed = {row["cluster"]: row["outcome"] for row in control_rows}
    games = []
    for row in candidate_rows:
        seed = row["cluster"]
        if seed not in control_by_seed:
            continue
        value = paired_cluster_value(row["outcome"], control_by_seed[seed])
        if value == 1.0:
            games.append((seed, 1.0, 0.0, "DONE"))
        elif value == 0.0:
            games.append((seed, 0.0, 1.0, "DONE"))
        else:
            games.append((seed, 1.0, 1.0, "DONE"))
    return games


def side_report(rows):
    tuples = games_to_tuples(rows)
    clusters = seed_cluster_summary(tuples)
    rewards = [row["our_reward"] for row in rows]
    crashes = sum(1 for row in rows if row.get("status") != "DONE")
    return {
        "n": clusters["n"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "cluster_rule": clusters["cluster_rule"],
        "mean_reward": (sum(rewards) / len(rewards)) if rewards else 0.0,
        "min_reward": min(rewards) if rewards else 0.0,
        "cvar10": cvar10(rewards),
        "crashes": crashes,
        "game_count": len(rows),
        "rows": clusters["rows"],
    }


def summarize_opponent(opponent_id, rows):
    candidate_rows = [row for row in rows
                      if row["opponent_id"] == opponent_id
                      and row["role"] == "candidate"]
    control_rows = [row for row in rows
                    if row["opponent_id"] == opponent_id
                    and row["role"] == "control"]
    candidate = side_report(candidate_rows)
    control = side_report(control_rows)
    crashes = candidate["crashes"] + control["crashes"]
    paired = seed_cluster_summary(
        paired_games_from_outcomes(candidate["rows"], control["rows"])
    )
    verdict = classify_verdict(
        paired["ci_low"], paired["ci_high"],
        candidate["mean_reward"], candidate["min_reward"],
        crashes, gate_policy="winrate_primary",
        cvar=candidate["cvar10"], baseline_cvar=control["cvar10"],
    )
    return {
        "opponent_id": opponent_id,
        "verdict": verdict,
        "gate_policy": "winrate_primary",
        "paired": {
            "n": paired["n"],
            "wins": paired["wins"],
            "draws": paired["draws"],
            "losses": paired["losses"],
            "paired_score": paired["paired_score"],
            "ci_low": paired["ci_low"],
            "ci_high": paired["ci_high"],
            "cluster_rule": paired["cluster_rule"],
            "rows": paired["rows"],
        },
        "candidate_vs_opponent": candidate,
        "control_vs_opponent": control,
        "crashes": crashes,
    }


def panel_verdict(opponent_reports):
    if not opponent_reports:
        return "INCONCLUSIVE"
    verdicts = [report["verdict"] for report in opponent_reports]
    if all(verdict == "STRICTLY_BETTER" for verdict in verdicts):
        return "STRICTLY_BETTER"
    if any(str(verdict).startswith("WORSE") for verdict in verdicts):
        return "WORSE"
    return "INCONCLUSIVE"


def panel_passed(opponent_reports):
    return bool(opponent_reports) and all(
        report["verdict"] == "STRICTLY_BETTER" for report in opponent_reports
    )


def summarize_split(lock, rows, split_name):
    reports = [
        summarize_opponent(opponent["agent_id"], rows)
        for opponent in lock["opponents"]
    ]
    passed = panel_passed(reports)
    return {
        "split": split_name,
        "panel_passed": passed,
        "panel_verdict": "STRICTLY_BETTER" if passed else panel_verdict(reports),
        "opponents": reports,
    }


def calendar_decision(passed, now=None):
    if not passed:
        return "DECIDED_REJECT"
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    if current <= UPLOAD_CONSIDERATION_DEADLINE:
        return "ELIGIBLE_FOR_UPLOAD_CONSIDERATION"
    return "ELIGIBLE_TOO_LATE"


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def resolve_agent_path(relative, root=ROOT):
    path = Path(relative)
    return path if path.is_absolute() else root / relative


def run_jobs(lock, seeds, jsonl_path, root=ROOT):
    jobs = planned_jobs(lock, seeds)
    done = index_games(load_jsonl(jsonl_path))
    remaining = [job for job in jobs
                 if game_key(job["opponent_id"], job["role"], job["seed"],
                             job["candidate_first"]) not in done]
    print("checkpoint %s done=%d remaining=%d" % (
        jsonl_path, len(done), len(remaining)))
    candidate_path = str(resolve_agent_path(lock["candidate"]["path"], root))
    control_path = str(resolve_agent_path(lock["control"]["path"], root))
    by_pair = {}
    for job in remaining:
        by_pair.setdefault((job["opponent_id"], job["role"]), []).append(job)
    for (opponent_id, role), pair_jobs in by_pair.items():
        our_path = candidate_path if role == "candidate" else control_path
        opp_path = str(resolve_agent_path(pair_jobs[0]["opponent_path"], root))
        print("start opponent=%s role=%s games=%d" % (
            opponent_id, role, len(pair_jobs)))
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
                    our_reward, opp_reward, status))
    return load_jsonl(jsonl_path)


def try_extract_second_opponents():
    """Write gitignored extract files. Do not save catalog identity fields."""
    catalog = load_catalog()
    by_id = row_by_id(catalog)
    needed = False
    for agent_id in SECOND_CHOICE_ORDER:
        row = by_id.get(agent_id)
        if row is None or not resolve_path(row).is_file():
            needed = True
            break
    if not needed:
        return
    try:
        extract_all(catalog)
    except OSError:
        return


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
    if catalog is None:
        try_extract_second_opponents()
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
        "opponents": [row.get("agent_id") for row in document.get("opponents", [])],
        "failures": document.get("failures"),
        "seeds_consumed": document.get("seeds_consumed"),
    }, indent=2, ensure_ascii=False))
    return 0 if document.get("status") == "LOCKED" else 1


def cmd_run(args):
    out_dir = Path(args.out_dir)
    lock = ensure_lock(out_dir, consume_seeds=True)
    if lock.get("status") != "LOCKED":
        write_json(out_dir / "panel_lock.json", lock)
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
    print("split=%s panel_passed=%s verdict=%s" % (
        args.split, summary["panel_passed"], summary["panel_verdict"]))
    for report in summary["opponents"]:
        paired = report["paired"]
        print("opponent=%s verdict=%s paired=%.3f Wilson=[%.3f,%.3f] crashes=%s" % (
            report["opponent_id"], report["verdict"], paired["paired_score"],
            paired["ci_low"], paired["ci_high"], report["crashes"]))
    return 0 if summary["panel_passed"] else 1


def cmd_summarize(args):
    out_dir = Path(args.out_dir)
    lock_path = out_dir / "panel_lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    rows = load_jsonl(out_dir / ("%s_games.jsonl" % args.split))
    summary = summarize_split(lock, rows, args.split)
    write_json(out_dir / ("%s.json" % args.split), summary)
    print(json.dumps({
        "split": summary["split"],
        "panel_passed": summary["panel_passed"],
        "panel_verdict": summary["panel_verdict"],
        "opponents": [
            {
                "opponent_id": report["opponent_id"],
                "verdict": report["verdict"],
                "paired_score": report["paired"]["paired_score"],
                "ci_low": report["paired"]["ci_low"],
                "ci_high": report["paired"]["ci_high"],
            }
            for report in summary["opponents"]
        ],
    }, indent=2))
    return 0 if summary["panel_passed"] else 1


def cmd_decide(args):
    out_dir = Path(args.out_dir)
    lock = json.loads((out_dir / "panel_lock.json").read_text(encoding="utf-8"))
    reports = {}
    for name in SPLIT_ORDER:
        path = out_dir / ("%s.json" % name)
        reports[name] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    train = reports["train"]
    if lock.get("status") != "LOCKED":
        decision = "BLOCKED"
        holdout_passed = False
    elif not train or not train.get("panel_passed"):
        decision = "DECIDED_REJECT"
        holdout_passed = False
    elif not reports["validation"] or not reports["validation"].get("panel_passed"):
        decision = "DECIDED_REJECT"
        holdout_passed = False
    elif not reports["holdout"] or not reports["holdout"].get("panel_passed"):
        decision = "DECIDED_REJECT"
        holdout_passed = False
    else:
        holdout_passed = True
        decision = calendar_decision(True)
    document = {
        "experiment_id": "BUY32-HOLD5-OUT-OF-FAMILY-PANEL-001",
        "card": "CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL",
        "class": "PRODUCTION_CANDIDATE",
        "decision": decision,
        "upload": False,
        "root_main_py_changed": False,
        "opening_wheat_changed": False,
        "panel_lock": {
            "status": lock.get("status"),
            "opponents": [row.get("agent_id") for row in lock.get("opponents", [])],
        },
        "splits": {
            name: None if report is None else {
                "panel_passed": report.get("panel_passed"),
                "panel_verdict": report.get("panel_verdict"),
                "opponents": [
                    {
                        "opponent_id": item["opponent_id"],
                        "verdict": item["verdict"],
                        "paired_score": item["paired"]["paired_score"],
                        "ci_low": item["paired"]["ci_low"],
                        "ci_high": item["paired"]["ci_high"],
                    }
                    for item in report.get("opponents", [])
                ],
            }
            for name, report in reports.items()
        },
        "holdout_passed": holdout_passed,
        "not_authorized": [
            "copy buy-32/hold-5 into root main.py",
            "package",
            "submission_guard",
            "upload",
        ],
    }
    write_json(out_dir / "decision.json", document)
    print(json.dumps({"decision": decision, "upload": False}, indent=2))
    return 0


def build_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    sub = parser.add_subparsers(dest="command", required=True)
    lock_p = sub.add_parser("lock")
    lock_p.add_argument("--dry-run", action="store_true")
    lock_p.set_defaults(func=cmd_lock)
    run_p = sub.add_parser("run")
    run_p.add_argument("--split", choices=SPLIT_ORDER, default="train")
    run_p.set_defaults(func=cmd_run)
    sum_p = sub.add_parser("summarize")
    sum_p.add_argument("--split", choices=SPLIT_ORDER, required=True)
    sum_p.set_defaults(func=cmd_summarize)
    dec_p = sub.add_parser("decide")
    dec_p.set_defaults(func=cmd_decide)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
