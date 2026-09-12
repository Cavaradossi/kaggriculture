#!/usr/bin/env python3
"""List recent public kernels and pull changed notebooks.

Scan only. Never starts arena games, never writes DAG edges, never consumes seeds.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.opponent_shelf import extract_notebook, sha256_file  # noqa: E402

RESEARCH = ROOT / ".research" / "open_source"
DEFAULT_OUT_DIR = RESEARCH
BASELINE_CSV = RESEARCH / "kernel_list_20260911T1404Z.csv"
FAMILIES = ROOT / "replay_catalog" / "references" / "oss-families.json"
DAG = ROOT / "replay_catalog" / "references" / "oss-lineage-dag.json"
PAGE_SIZE = 50
LIST_CMD = (
    sys.executable, "-m", "kaggle", "kernels", "list",
    "--sort-by", "dateRun", "--page-size", str(PAGE_SIZE), "--csv",
)


def utc_now():
    return datetime.now(timezone.utc)


def utc_stamp(moment=None):
    moment = moment or utc_now()
    return moment.strftime("%Y%m%dT%H%M%SZ")


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def run_kaggle_list():
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    result = subprocess.run(
        LIST_CMD,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout or "kaggle kernels list failed")
    return list(csv.DictReader(io.StringIO(result.stdout)))


def load_csv_rows(path):
    path = Path(path)
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def latest_delta(out_dir):
    files = sorted(Path(out_dir).glob("kernel_delta_*.json"))
    if not files:
        return None
    return json.loads(files[-1].read_text(encoding="utf-8"))


def previous_index(out_dir):
    delta = latest_delta(out_dir)
    if delta and delta.get("listed"):
        return {row["ref"]: row for row in delta["listed"] if row.get("ref")}
    rows = load_csv_rows(BASELINE_CSV)
    index = {}
    for row in rows:
        ref = row.get("ref")
        if ref:
            index[ref] = {
                "ref": ref,
                "title": row.get("title"),
                "lastRunTime": row.get("lastRunTime"),
            }
    return index


def known_notebook_hashes():
    hashes = set()
    if FAMILIES.is_file():
        families = json.loads(FAMILIES.read_text(encoding="utf-8"))
        for family in families.get("families") or []:
            for member in family.get("members") or []:
                digest = member.get("notebook_sha256")
                if digest:
                    hashes.add(digest)
    if DAG.is_file():
        dag = json.loads(DAG.read_text(encoding="utf-8"))
        for node in dag.get("nodes") or []:
            digest = node.get("notebook_sha256")
            if digest:
                hashes.add(digest)
    return hashes


def find_notebook(folder):
    matches = list(Path(folder).glob("*.ipynb"))
    return matches[0] if matches else None


def try_extract(nb_path, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    try:
        written = extract_notebook(nb_path, dest)
    except Exception as exc:
        return {"ok": False, "reason": repr(exc), "written": {}}
    main = dest / "main.py"
    has_agent = main.is_file() and "def agent" in main.read_text(
        encoding="utf-8", errors="replace")
    tapes = None
    actions = dest / "actions.json"
    if actions.is_file():
        try:
            obj = json.loads(actions.read_text(encoding="utf-8-sig"))
            if isinstance(obj, list):
                tapes = [
                    hashlib.sha256(
                        json.dumps(tape, sort_keys=True, separators=(",", ":")).encode()
                    ).hexdigest()
                    for tape in obj
                ]
        except (OSError, json.JSONDecodeError, TypeError):
            tapes = None
    return {
        "ok": has_agent,
        "reason": None if has_agent else "no_python_agent",
        "written": written,
        "tape_sha256": tapes,
    }


def pull_kernel(ref, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    command = (
        sys.executable, "-m", "kaggle", "kernels", "pull", ref,
        "-p", str(dest), "-m",
    )
    result = subprocess.run(
        command, cwd=str(ROOT), capture_output=True, text=True, env=env, check=False,
    )
    return result.returncode == 0, (result.stderr or result.stdout or "").strip()


def cmd_scan(args):
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    captured = utc_now()
    listed = run_kaggle_list()
    previous = previous_index(out_dir)
    known = known_notebook_hashes()
    new_rows = []
    changed_rows = []
    unchanged = 0
    cannot = []
    pull_root = out_dir / ("scan_pulls_" + utc_stamp(captured))
    for row in listed:
        ref = (row.get("ref") or "").strip()
        if not ref:
            continue
        last_run = row.get("lastRunTime")
        prior = previous.get(ref)
        if prior and prior.get("lastRunTime") == last_run:
            unchanged += 1
            continue
        slug = ref.replace("/", "__")
        dest = pull_root / slug
        ok, detail = pull_kernel(ref, dest)
        record = {
            "ref": ref,
            "title": row.get("title"),
            "lastRunTime": last_run,
            "prior_lastRunTime": None if not prior else prior.get("lastRunTime"),
            "pull_ok": ok,
            "pull_detail": detail,
        }
        nb = find_notebook(dest) if ok else None
        if nb is None:
            record["status"] = "cannot_extract_agent"
            record["reason"] = "pull_failed" if not ok else "no_notebook"
            cannot.append(record)
            continue
        digest = sha256_file(nb)
        record["notebook_sha256"] = digest
        extracted = try_extract(nb, dest / "decoded")
        record["extract"] = extracted
        if digest in known and prior:
            record["status"] = "hash_unchanged_after_rerun"
            unchanged += 1
            continue
        if not extracted.get("ok"):
            record["status"] = "cannot_extract_agent"
            cannot.append(record)
        elif not prior:
            record["status"] = "new"
            new_rows.append(record)
        elif digest not in known:
            record["status"] = "hash_changed"
            changed_rows.append(record)
        else:
            record["status"] = "known_hash"
            unchanged += 1
    document = {
        "kind": "oss_kernel_scan_delta",
        "captured_at": captured.isoformat(),
        "source": " ".join(LIST_CMD),
        "engine_pin": "kaggle-environments==1.32.7",
        "page_size": PAGE_SIZE,
        "listed": [
            {
                "ref": row.get("ref"),
                "title": row.get("title"),
                "lastRunTime": row.get("lastRunTime"),
            }
            for row in listed
        ],
        "new": new_rows,
        "hash_changed": changed_rows,
        "cannot_extract_agent": cannot,
        "unchanged_count": unchanged,
        "starts_games": False,
        "writes_dag_edges": False,
        "consumes_seeds": False,
        "note": "Human add-wrap / new family row is the next step. This file is gitignored.",
    }
    out = out_dir / ("kernel_delta_%s.json" % utc_stamp(captured))
    write_json(out, document)
    print(json.dumps({
        "out": str(out),
        "listed": len(listed),
        "new": len(new_rows),
        "hash_changed": len(changed_rows),
        "cannot_extract_agent": len(cannot),
        "unchanged_count": unchanged,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_register_task(_args):
    script = ROOT / "tools" / "oss_kernel_scan_task.cmd"
    command = [
        "schtasks", "/Create", "/F",
        "/TN", "KaggricultureOSSKernelScan",
        "/SC", "HOURLY", "/MO", "8",
        "/TR", str(script),
    ]
    result = subprocess.run(command, capture_output=True, check=False)
    def decode(blob):
        if not blob:
            return ""
        for encoding in ("utf-8", "gbk", "mbcs"):
            try:
                return blob.decode(encoding)
            except UnicodeDecodeError:
                continue
        return blob.decode("utf-8", errors="replace")
    text = decode(result.stdout) or decode(result.stderr)
    print(text)
    return result.returncode


def build_parser():
    parser = argparse.ArgumentParser(description="OSS kernel scan (no games)")
    sub = parser.add_subparsers(dest="command")
    scan = sub.add_parser("scan")
    scan.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    scan.set_defaults(func=cmd_scan)
    register = sub.add_parser("register-windows-task")
    register.set_defaults(func=cmd_register_task)
    parser.set_defaults(func=cmd_scan, out_dir=str(DEFAULT_OUT_DIR), command="scan")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
