#!/usr/bin/env python3
"""Isolated two-coins adopt panel. Offline only. Does not replace root main.py."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import fingerprint_vs_pass  # noqa: E402
from tools.opponent_shelf import load_catalog, resolve_path, sha256_file  # noqa: E402
from tools.oss_arena import run_job_queue  # noqa: E402
from tools.out_of_family_panel import (  # noqa: E402
    load_jsonl,
    summarize_opponent,
    write_json,
)
from tools.package import build_file_agent, inspect, smoke  # noqa: E402
from tools.winrate_gate import classify_verdict, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg"
    / "oss_two_coins_isolated_adopt.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = (
    ROOT / "src" / "agent" / "experiments" / "results" / "oss_two_coins_isolated_adopt"
)
EXTRACT_DIR = (
    ROOT / ".research" / "open_source" / "extracted_agents" / "oss-two-coins-lb-2650"
)
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "opponents" / "oss-two-coins-lb-2650"
CONTROL_MAIN = (
    ROOT / "tests" / "fixtures" / "opponents" / "oss-shop-router-0909" / "main.py"
)
CANDIDATE_ID = "oss-two-coins-lb-2650"
CONTROL_ID = "oss-shop-router-0909"
TSCHINKEL_ID = "tschinkel-router"
AURAX7_ID = "oss-aurax7-reactive-router"
SEED_BLOCK = "4892-4939"
SPLIT_ORDER = ("train", "validation", "holdout")
FIXTURE_NAMES = (
    "main.py", "policy.py", "router.py", "settings.json", "actions.json",
)
EXPECTED_MAIN = "e61ca270c3b45b8ffdda76d1c9365537095d46e89c799edca7dab30dd7d7d977"
EXPECTED_ACTIONS = "17d503f2fd20d59f9c0f14024d1e74a8add8bb9b5561d4d908b45deecb5495ef"
EXPECTED_DIGEST = "1c5e277a2f169fdae02cb33d64b9b85dee8a72c2a7ad627635392bc04d8f3e7c"
CONTROL_DIGEST = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
H2H_ID = CONTROL_ID


def load_prereg():
    return json.loads(PREREG_PATH.read_text(encoding="utf-8"))


def seeds_for_split(name):
    spec = load_prereg()["splits"][name]
    return list(range(int(spec["lo"]), int(spec["hi"]) + 1))


def copy_fixture():
    dest = FIXTURE_DIR
    dest.mkdir(parents=True, exist_ok=True)
    for name in FIXTURE_NAMES:
        src = EXTRACT_DIR / name
        if not src.is_file():
            raise SystemExit("missing extract file %s" % src)
        shutil.copy2(src, dest / name)
    main_hash = sha256_file(dest / "main.py")
    actions_hash = sha256_file(dest / "actions.json")
    if main_hash != EXPECTED_MAIN or actions_hash != EXPECTED_ACTIONS:
        raise SystemExit("fixture hash mismatch main=%s actions=%s" % (
            main_hash, actions_hash))
    return dest


def row_by_id(catalog):
    return {row["agent_id"]: row for row in catalog.get("agents", [])}


def mark_seeds_consumed():
    path = SEED_REGISTRY
    registry = json.loads(path.read_text(encoding="utf-8"))
    if SEED_BLOCK not in registry.setdefault("do_not_reuse", []):
        registry["do_not_reuse"].append(SEED_BLOCK)
    registry.setdefault("consumed_allocations", {})["oss_two_coins_isolated_adopt"] = {
        "card": "CARD-OSS-TWO-COINS-ISOLATED-ADOPT",
        "train": {"lo": 4892, "hi": 4907},
        "validation": {"lo": 4908, "hi": 4923},
        "holdout": {"lo": 4924, "hi": 4939},
        "status": "RUNNING",
    }
    note = registry["consumed_allocations"].get("reservation_status", "")
    extra = " CARD-OSS-TWO-COINS-ISOLATED-ADOPT reserved 4892-4939."
    if extra.strip() not in note:
        registry["consumed_allocations"]["reservation_status"] = (note + extra).strip()
    path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def lock_panel():
    failures = []
    if not (EXTRACT_DIR / "main.py").is_file():
        failures.append("missing extract %s" % (EXTRACT_DIR / "main.py"))
    if not CONTROL_MAIN.is_file():
        failures.append("missing control %s" % CONTROL_MAIN)
    catalog = load_catalog()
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
        return {"status": "BLOCKED", "failures": failures}
    copy_fixture()
    tsch_path = resolve_path(tsch)
    aurax_path = resolve_path(aurax)
    document = {
        "status": "LOCKED",
        "candidate": {
            "agent_id": CANDIDATE_ID,
            "relative": str(FIXTURE_DIR / "main.py").replace("\\", "/"),
        },
        "control": {
            "agent_id": CONTROL_ID,
            "path": str(CONTROL_MAIN.relative_to(ROOT)).replace("\\", "/"),
        },
        "h2h": {"opponent_id": H2H_ID, "path": str(CONTROL_MAIN)},
        "opponents": [
            {"agent_id": TSCHINKEL_ID, "path": str(tsch_path), "required": "not_WORSE"},
            {"agent_id": AURAX7_ID, "path": str(aurax_path), "required": "not_WORSE"},
        ],
        "do_not_reuse": SEED_BLOCK,
        "seeds_consumed": False,
    }
    mark_seeds_consumed()
    document["seeds_consumed"] = True
    return document


def ensure_lock(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lock_path = out_dir / "panel_lock.json"
    if lock_path.is_file():
        document = json.loads(lock_path.read_text(encoding="utf-8"))
        if document.get("status") == "LOCKED":
            return document
    document = lock_panel()
    write_json(lock_path, document)
    return document


def planned_arena_jobs(lock, seeds, split_name):
    cand = str(Path(lock["candidate"]["relative"]))
    if not Path(cand).is_absolute():
        cand = str(ROOT / cand)
    ctrl = str(ROOT / lock["control"]["path"])
    jobs = []
    for seed in seeds:
        for seat in (0, 1):
            jobs.append({
                "player_a": CANDIDATE_ID,
                "player_b": CONTROL_ID,
                "path_a": cand,
                "path_b": ctrl,
                "seed": seed,
                "seat": seat,
                "board": "h2h-%s" % split_name,
            })
    for opponent in lock["opponents"]:
        opp_path = opponent["path"]
        for path_a, player_a in ((cand, CANDIDATE_ID), (ctrl, CONTROL_ID)):
            for seed in seeds:
                for seat in (0, 1):
                    jobs.append({
                        "player_a": player_a,
                        "player_b": opponent["agent_id"],
                        "path_a": path_a,
                        "path_b": opp_path,
                        "seed": seed,
                        "seat": seat,
                        "board": "field-%s" % split_name,
                    })
    return jobs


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


def arena_to_panel_rows(rows, split_name):
    converted = []
    for row in rows:
        if row.get("player_a") == CANDIDATE_ID and row.get("player_b") == CONTROL_ID:
            converted.append({
                "kind": "h2h",
                "opponent_id": H2H_ID,
                "role": "candidate",
                "seed": row["seed"],
                "candidate_first": int(row["seat"]) == 0,
                "our_reward": row["reward_a"],
                "opp_reward": row["reward_b"],
                "status": "DONE" if row.get("status") == "DONE" else "CRASH",
                "split": split_name,
            })
            continue
        if row.get("player_b") in (TSCHINKEL_ID, AURAX7_ID):
            role = "candidate" if row.get("player_a") == CANDIDATE_ID else "control"
            converted.append({
                "kind": "field",
                "opponent_id": row["player_b"],
                "role": role,
                "seed": row["seed"],
                "candidate_first": int(row["seat"]) == 0,
                "our_reward": row["reward_a"],
                "opp_reward": row["reward_b"],
                "status": "DONE" if row.get("status") == "DONE" else "CRASH",
                "split": split_name,
            })
    return converted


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


def cmd_identity(_args):
    copy_fixture()
    result = fingerprint_vs_pass(str(FIXTURE_DIR / "main.py"))
    write_json(DEFAULT_OUT / "identity.json", result)
    digest = result.get("digest")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result.get("status") not in ("DONE", "ACTIVE"):
        return 2
    if digest == CONTROL_DIGEST:
        print("BLOCKED: digest matches production 0909")
        return 3
    if digest != EXPECTED_DIGEST:
        print("WARNING: digest != catalog 1c5e277a")
        return 4
    return 0


def cmd_package(_args):
    copy_fixture()
    dest = ROOT / "dist" / "sub-two-coins-isolated.tar.gz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    sidecars = [str(FIXTURE_DIR / name) for name in FIXTURE_NAMES if name != "main.py"]
    build_file_agent(str(dest), str(FIXTURE_DIR / "main.py"), sidecars)
    info = inspect(str(dest))
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": 0})
    obs = json.loads(json.dumps(env.state[0].observation))
    cfg = json.loads(json.dumps(env.configuration))
    res = smoke(str(dest), obs, cfg)
    payload = {
        "archive": str(dest),
        "names": info["names"],
        "size": info["size"],
        "smoke": res,
    }
    write_json(DEFAULT_OUT / "package.json", payload)
    print(json.dumps(payload, indent=2, default=str))
    ok = (res.get("ok") and res.get("selected") == "agent"
          and res.get("argcount") == 2 and not res.get("empty")
          and not res.get("outside"))
    return 0 if ok else 1


def cmd_run(args):
    out_dir = Path(args.out_dir)
    lock = ensure_lock(out_dir)
    if lock.get("status") != "LOCKED":
        print("BLOCKED")
        for line in lock.get("failures") or []:
            print(line)
        return 2
    require_prior_pass(out_dir, args.split)
    seeds = seeds_for_split(args.split)
    jsonl_path = out_dir / ("%s_arena.jsonl" % args.split)
    jobs = planned_arena_jobs(lock, seeds, args.split)
    run_job_queue(jobs, jsonl_path, args.workers, "two-coins-%s" % args.split)
    arena_rows = load_jsonl(jsonl_path)
    panel_rows = arena_to_panel_rows(arena_rows, args.split)
    write_json(out_dir / ("%s_games.json" % args.split), panel_rows)
    summary = summarize_split(lock, panel_rows, args.split)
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


def cmd_run_all(args):
    for split in SPLIT_ORDER:
        args.split = split
        code = cmd_run(args)
        if code != 0:
            return code
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    identity = sub.add_parser("identity")
    identity.set_defaults(func=cmd_identity)
    package = sub.add_parser("package")
    package.set_defaults(func=cmd_package)
    run = sub.add_parser("run")
    run.add_argument("--split", required=True, choices=SPLIT_ORDER)
    run.add_argument("--workers", type=int, default=8)
    run.add_argument("--out-dir", default=str(DEFAULT_OUT))
    run.set_defaults(func=cmd_run)
    run_all = sub.add_parser("run-all")
    run_all.add_argument("--workers", type=int, default=8)
    run_all.add_argument("--out-dir", default=str(DEFAULT_OUT))
    run_all.set_defaults(func=cmd_run_all)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
