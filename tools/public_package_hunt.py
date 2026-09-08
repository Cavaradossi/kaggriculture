#!/usr/bin/env python3
"""New-provenance public notebook hunt. CARD-PUBLIC-PACKAGE-HUNT.

Seed 0 vs PASS is identity, not Wilson. Never import tools.winrate_gate.
Never set NO_PROXY. Cap 10 new slugs. Do not retest the frozen 14.
"""
from __future__ import annotations

import argparse
import copy
import csv
import datetime as dt
import hashlib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from tools.file_agent_extract import (  # noqa: E402
    classify_notebook,
    write_pair,
)
from tools.kaggle_proxy import run_kaggle_proxy  # noqa: E402

CARD = "CARD-PUBLIC-PACKAGE-HUNT"
RESULT_BASENAME = "public_package_hunt"
OPEN_SOURCE_DIR = os.path.join(ROOT, ".research", "open_source")
FILE_AGENT_ROOT = os.path.join(ROOT, ".research", "file_agents")
PREREG_PATH = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg", "public_package_hunt.json")
KING_PATH = os.path.join(ROOT, "tests", "fixtures", "submissions", "king", "main.py")
TSCHINKEL_PATH = os.path.join(
    ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py")
PROBE_SEED = 0
MAX_NEW = 10
EXPECTED_KING_DIGEST = (
    "2861fa469333ad0c2274943baff88e9a73d8a1707c36cafccca9223ba3f6989d")
EXPECTED_TSCHINKEL_DIGEST = (
    "a26889f3afd25a2f5c82c2842ea893629fd892f7d659da0867c4b72c5570f775")
EXPECTED_YAMAKAWA_DIGEST = (
    "4ddb8ed7ec4e99359147ecebcc2bc458640b7ceaaa789c1d512ac74749a81ebf")
FROZEN_SLUGS = frozenset((
    "avioon/kaggriculture-apex-v7-god-emperor",
    "busyaprime/kaggriculture-800-paired-games-and-the-map-wins",
    "destbreso/97-predictable-extracting-decision-trees",
    "destbreso/x-ray-your-agent",
    "evgendvorkin/kaggriculture",
    "flexonafft/kaggriculture-adaptive-farm-intelligence",
    "flexonafft/kaggriculture-smart-farm-strategy-lab",
    "lynnsakurai/farming-score-a-mathematical-approach",
    "paiky1995/inside-the-kaggriculture-market-machine",
    "prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture",
    "thomastschinkel/kaggriculture-public-state-router-74-5-win-rate",
    "y3uanm/kaggriculture-market-impact-router-v4",
    "yamakawanin/kaggriculture-adaptive-public-state-multi-route",
    "yamakawanin/king-v4e-rc4",
))
UPLOADED_SLUGS = frozenset((
    "yamakawanin/kaggriculture-adaptive-public-state-multi-route",
))
KNOWN_DIGEST_REASONS = {
    EXPECTED_KING_DIGEST: "equals_king",
    EXPECTED_TSCHINKEL_DIGEST: "equals_tschinkel",
    EXPECTED_YAMAKAWA_DIGEST: "equals_yamakawanin_multi_route",
}


def _load_prereg():
    with open(PREREG_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _digest(actions):
    digest = hashlib.sha256()
    for action in actions:
        blob = json.dumps(action, sort_keys=True, separators=(",", ":")).encode()
        digest.update(len(blob).to_bytes(8, "big"))
        digest.update(blob)
    return digest.hexdigest()


def _action_of(row, seat):
    payload = row[seat]
    if isinstance(payload, dict):
        return payload.get("action")
    return getattr(payload, "action", None)


def _load_namespace(path):
    namespace = {"__name__": "__tape_agent__", "__file__": path}
    with open(path, encoding="utf-8") as handle:
        exec(compile(handle.read(), path, "exec"), namespace, namespace)
    if not callable(namespace.get("agent")):
        raise SystemExit("file agent %s has no callable agent" % path)
    return namespace


def _snapshot_mutables(namespace):
    snap = {}
    for key, value in namespace.items():
        if key.startswith("_") and isinstance(value, (dict, list)):
            snap[key] = copy.deepcopy(value)
    return snap


def _restore(namespace, snapshot):
    for key, value in snapshot.items():
        namespace[key] = copy.deepcopy(value)


def fingerprint_one(agent_path):
    namespace = _load_namespace(agent_path)
    snapshot = _snapshot_mutables(namespace)
    _restore(namespace, snapshot)
    try:
        env = make("kaggriculture", configuration={"seed": int(PROBE_SEED)})
        env.run([agent_path, "pass"])
    except BaseException as exc:
        return {
            "ok": False,
            "reject_reason": "safety_failure",
            "error": repr(exc),
            "probe_seed": PROBE_SEED,
            "candidate_vs_pass_digest": None,
            "candidate_reward": 0.0,
            "candidate_status": ["CRASH"],
            "candidate_steps": 0,
            "safety_ok": False,
            "equals_king": False,
            "equals_tschinkel": False,
            "equals_yamakawanin_multi_route": False,
        }
    actions = []
    for row in env.steps:
        action = _action_of(row, 0)
        if action is not None:
            actions.append(action)
    digest = _digest(actions)
    reward = float(env.state[0].reward or 0)
    status = [item.status for item in env.state]
    steps = len(env.steps)
    safety_ok = status[0] == "DONE" and reward > 3000 and steps == 720
    reason = None
    if not safety_ok:
        reason = "safety_failure"
    else:
        reason = KNOWN_DIGEST_REASONS.get(digest)
    return {
        "ok": reason is None,
        "reject_reason": reason,
        "error": None,
        "probe_seed": PROBE_SEED,
        "candidate_vs_pass_digest": digest,
        "candidate_reward": reward,
        "candidate_status": status,
        "candidate_steps": steps,
        "safety_ok": safety_ok,
        "equals_king": digest == EXPECTED_KING_DIGEST,
        "equals_tschinkel": digest == EXPECTED_TSCHINKEL_DIGEST,
        "equals_yamakawanin_multi_route": digest == EXPECTED_YAMAKAWA_DIGEST,
    }


def list_competition_kernels(search="kaggriculture", pages=3):
    rows = []
    seen = set()
    command = None
    captured_at = dt.datetime.now(dt.timezone.utc).isoformat()
    for page in range(1, pages + 1):
        args = (
            "kernels", "list", "--search", search, "--page-size", "20",
            "--page", str(page), "--csv",
        )
        command = " ".join((".venv/Scripts/kaggle.exe",) + args)
        result = run_kaggle_proxy(*args, timeout=120, check=False)
        if result.returncode != 0:
            raise SystemExit(
                "kaggle kernels list failed: %s\n%s"
                % (result.returncode, result.stderr or result.stdout))
        for row in csv.DictReader(io.StringIO(result.stdout)):
            slug = (row.get("ref") or row.get("id") or "").strip()
            if not slug or "/" not in slug or slug in seen:
                continue
            seen.add(slug)
            rows.append({
                "slug": slug,
                "title": row.get("title") or row.get("name"),
                "lastRunTime": row.get("lastRunTime") or row.get("lastRun"),
                "totalVotes": row.get("totalVotes") or row.get("votes"),
            })
    return {
        "captured_at": captured_at,
        "source": command,
        "kind": "kaggle_kernels_list",
        "rows": rows,
    }


def select_new_slugs(listed_rows, limit=MAX_NEW):
    chosen = []
    skipped_frozen = []
    for row in listed_rows:
        slug = row["slug"]
        if slug in FROZEN_SLUGS:
            skipped_frozen.append(slug)
            continue
        if slug in {item["slug"] for item in chosen}:
            continue
        chosen.append(row)
        if len(chosen) >= limit:
            break
    return chosen, skipped_frozen


def pull_kernel(slug, dest_root):
    author, name = slug.split("/", 1)
    dest = os.path.join(dest_root, "%s__%s" % (author, name))
    os.makedirs(dest, exist_ok=True)
    result = run_kaggle_proxy(
        "kernels", "pull", slug, "-p", dest, "-m", timeout=180, check=False)
    return dest, result


def find_notebook(folder):
    found = [
        os.path.join(folder, name)
        for name in os.listdir(folder)
        if name.endswith(".ipynb")
    ]
    found.sort()
    return found[0] if found else None


def file_agent_name(slug):
    return slug.replace("/", "_")


def recommend_next_slug(rows):
    ok_rows = [row for row in rows if row.get("ok")]
    ok_rows.sort(key=lambda row: row["slug"])
    if not ok_rows:
        return "NONE"
    return ok_rows[0]["slug"]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-new", type=int, default=MAX_NEW)
    parser.add_argument("--skip-pull", action="store_true")
    parser.add_argument("--slugs", default=None, help="comma slugs to force")
    args = parser.parse_args(argv)
    prereg = _load_prereg()
    listing = list_competition_kernels()
    listing_path = os.path.join(
        ROOT, "replay_catalog", "references", "public-package-hunt-listing.json")
    _write_json(listing_path, listing)
    if args.slugs:
        chosen = [{"slug": item.strip()} for item in args.slugs.split(",") if item.strip()]
        skipped_frozen = [item["slug"] for item in chosen if item["slug"] in FROZEN_SLUGS]
        chosen = [item for item in chosen if item["slug"] not in FROZEN_SLUGS][: args.max_new]
    else:
        chosen, skipped_frozen = select_new_slugs(listing["rows"], args.max_new)

    print("king seed-0 vs PASS probe", flush=True)
    king_probe = fingerprint_one(KING_PATH)
    king_digest_ok = (
        king_probe.get("candidate_vs_pass_digest") == EXPECTED_KING_DIGEST
        and king_probe.get("safety_ok")
    )
    if not king_digest_ok:
        raise SystemExit("King seed-0 fingerprint drifted: %s" % king_probe)

    rows = []
    for item in chosen:
        slug = item["slug"]
        print("hunt %s" % slug, flush=True)
        row = {
            "slug": slug,
            "ok": False,
            "reject_reason": None,
            "error": None,
            "capture_at": listing["captured_at"],
            "notebook": None,
        }
        if slug in UPLOADED_SLUGS:
            row["reject_reason"] = "equals_yamakawanin_multi_route"
            rows.append(row)
            continue
        if args.skip_pull:
            row["reject_reason"] = "skip_pull"
            rows.append(row)
            continue
        dest, pulled = pull_kernel(slug, OPEN_SOURCE_DIR)
        if pulled.returncode != 0:
            row["reject_reason"] = "pull_failed"
            row["error"] = (pulled.stderr or pulled.stdout or "")[:500]
            rows.append(row)
            continue
        notebook = find_notebook(dest)
        if notebook is None:
            row["reject_reason"] = "skip_no_agent"
            row["error"] = "no notebook after pull"
            rows.append(row)
            continue
        row["notebook"] = notebook.replace("\\", "/")
        classified = classify_notebook(notebook)
        row["extract_kind"] = classified.get("extract_kind")
        row["source_sha256"] = classified.get("source_sha256")
        if classified.get("skip_reason"):
            row["reject_reason"] = classified["skip_reason"]
            row["error"] = classified.get("error")
            rows.append(row)
            continue
        name = file_agent_name(slug)
        source = classified["source"]
        write_pair(name, source, source)
        agent_path = os.path.join(FILE_AGENT_ROOT, name, "main.py")
        row["file_agent"] = name
        probe = fingerprint_one(agent_path)
        row.update({
            "candidate_vs_pass_digest": probe.get("candidate_vs_pass_digest"),
            "candidate_reward": probe.get("candidate_reward"),
            "candidate_status": probe.get("candidate_status"),
            "candidate_steps": probe.get("candidate_steps"),
            "safety_ok": probe.get("safety_ok"),
            "equals_king": probe.get("equals_king"),
            "equals_tschinkel": probe.get("equals_tschinkel"),
            "equals_yamakawanin_multi_route": probe.get(
                "equals_yamakawanin_multi_route"),
            "ok": probe.get("ok"),
            "reject_reason": probe.get("reject_reason"),
            "error": probe.get("error"),
        })
        rows.append(row)

    recommended = "NONE" if not king_digest_ok else recommend_next_slug(rows)
    scan = {
        "card": CARD,
        "prereg_id": prereg.get("id"),
        "captured_at": listing["captured_at"],
        "source": listing["source"],
        "kind": "public_package_hunt_scan",
        "listing_path": listing_path.replace("\\", "/"),
        "max_new": args.max_new,
        "n_listed": len(listing["rows"]),
        "n_skipped_frozen": len(skipped_frozen),
        "skipped_frozen": skipped_frozen,
        "n_pulled": len(chosen),
        "king_digest_ok": king_digest_ok,
        "king_probe": king_probe,
        "expected_king_seed0_digest": EXPECTED_KING_DIGEST,
        "recommended_next_slug": recommended,
        "rows": rows,
        "wilson_seeds_consumed": False,
        "upload": False,
    }
    result_dir = os.path.join(
        ROOT, "src", "agent", "experiments", "results", RESULT_BASENAME)
    _write_json(os.path.join(result_dir, "scan.json"), scan)
    decision = {
        "card": CARD,
        "status": "DECIDED",
        "king_digest_ok": king_digest_ok,
        "n_ok": sum(1 for row in rows if row.get("ok")),
        "n_rows": len(rows),
        "ok_slugs": [row["slug"] for row in rows if row.get("ok")],
        "recommended_next_slug": recommended,
        "open_production_card_here": False,
        "portfolio": (
            "HANDOFF_WHOLE_PACKAGE" if recommended != "NONE" else "JOIN_WINDOW"
        ),
        "reason": "named_slug" if recommended != "NONE" else "none",
        "upload": False,
        "wilson_seeds_consumed": False,
    }
    _write_json(os.path.join(result_dir, "decision.json"), decision)
    prereg["status"] = "DECIDED"
    prereg["scan_result"] = {
        "recommended_next_slug": recommended,
        "n_ok": decision["n_ok"],
        "n_rows": decision["n_rows"],
        "king_digest_ok": king_digest_ok,
        "wilson_seeds_consumed": False,
    }
    _write_json(PREREG_PATH, prereg)
    print(json.dumps(decision, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
