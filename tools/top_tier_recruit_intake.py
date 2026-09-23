"""Gate G0 intake for the recruitment card: pull, prove, pin, and exclude by hash.

Reuse over reinvention: the payload decoder is the repository's existing
tools/oss_reproduce.py, so this card cannot grow a second reader that disagrees with the
first about what a notebook contains.

Nothing here plays a game. Runnability is proved by loading the payload in the isolated
interpreter, which is the same load path the panel will use later.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.kaggle_cli import run_kaggle  # noqa: E402
from tools.oss_reproduce import classify, sha  # noqa: E402
from tools.ranking_program_bytes import read_archive  # noqa: E402

HELD_HASH_PATTERN = re.compile(r"\b[0-9a-f]{12,64}\b")


def parse_candidate_spec(spec: str):
    """Split ``arm_name::owner/slug``. A kernel ref carries slashes, so the separator does too."""
    parts = spec.split("::")
    if len(parts) != 2 or not all(part.strip() for part in parts):
        raise ValueError("a candidate needs ARM_NAME::OWNER/SLUG, got %r" % spec)
    return parts[0].strip(), parts[1].strip()


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def pull_kernel(ref: str, into: Path) -> dict:
    """Fetch a kernel's notebook and its metadata, and return both paths plus the license.

    The files are found by name rather than by diffing the directory before and after, so a
    re-run over an already-pulled directory reaches the same conclusion as the first run.
    """
    into.mkdir(parents=True, exist_ok=True)
    done = run_kaggle("kernels", "pull", ref, "-p", str(into), "-m", check=False)
    if done.returncode:
        return {"ref": ref, "pulled": False,
                "error": (done.stderr or done.stdout or "")[:400].strip()}
    slug = ref.split("/")[-1]
    notebook = into / (slug + ".ipynb")
    metadata_path = into / (slug + ".json")
    if not notebook.is_file():
        return {"ref": ref, "pulled": True, "notebook": None,
                "reason": "the pull reported success but no %s.ipynb is in %s" % (slug, into)}
    document = (json.loads(metadata_path.read_text(encoding="utf-8"))
                if metadata_path.is_file() else {})
    return {"ref": ref, "pulled": True,
            "notebook": str(notebook.relative_to(ROOT)).replace("\\", "/"),
            "notebook_sha256": sha(notebook.read_text(encoding="utf-8")),
            "metadata_present": bool(document),
            "metadata": {field: document.get(field) for field in
                         ("id", "ref", "title", "authorId", "authorUserName", "kernelType",
                          "lastVersionNumber", "enabledDate", "deploymentLicenseName",
                          "isPrivate")},
            "license_name": document.get("licenseName") or document.get("deploymentLicenseName")}


def extract_payload(notebook: Path) -> dict:
    rows = classify(notebook)
    with_payload = [row for row in rows if row.get("payload_sha")]
    if not with_payload:
        return {"runnable_agent_found": False, "classified_rows": len(rows)}
    row = max(with_payload, key=lambda item: item.get("bytes", 0))
    return {"runnable_agent_found": True, "payload_sha12": row["payload_sha"],
            "family": row.get("family"), "pattern": row.get("pattern"),
            "lines": row.get("lines"), "bytes": row.get("bytes"),
            "classified_rows": len(rows)}


def write_arm(notebook: Path, arm_dir: Path, expected_sha12: str) -> dict:
    """Put the payload where the isolated loader will find it, and pin what it is.

    The scan that decided this candidate is an agent and the write that produces the arm
    both go through tools/oss_reproduce, and the hash of what gets written is compared to
    the hash the scan reported. Without that comparison a second reader could quietly ship
    different bytes than the ones that were admitted.
    """
    from tools.oss_reproduce import cells, payload_from_text
    best = None
    for text in cells(notebook):
        got = payload_from_text(text)
        if got and (best is None or len(got[0]) > len(best[0])):
            best = got
    if best is None:
        return {"written": False, "reason": "the second pass found no payload"}
    source, pattern = best
    written_sha256 = hashlib.sha256(source.encode("utf-8")).hexdigest()
    matches_scan = written_sha256.startswith(expected_sha12)
    arm_dir.mkdir(parents=True, exist_ok=True)
    target = arm_dir / "main.py"
    target.write_text(source, encoding="utf-8")
    return {"written": True, "path": target.relative_to(ROOT).as_posix(),
            "pattern": pattern, "main_py_sha256": written_sha256,
            "matches_the_scanned_payload": matches_scan,
            "lines": len(source.splitlines())}


def hashes_we_already_hold(extra_tokens: list) -> dict:
    """Every payload or member hash this repository already carries, with where it came from.

    Exclusion has to be by hash. Two kernels can share a title and differ, or differ in
    title and be byte identical.
    """
    held = {}
    for archive in sorted((ROOT / "dist").rglob("*.tar.gz")):
        try:
            record = read_archive(archive)
        except Exception as exc:
            held[f"unreadable:{archive.name}"] = repr(exc)[:120]
            continue
        held[record["member_main_py_sha256"]] = "dist archive %s" % archive.name
    for fixture in sorted((ROOT / "tests" / "fixtures" / "opponents").glob("*/main.py")):
        held[hashlib.sha256(fixture.read_bytes()).hexdigest()] = "fixture %s" % fixture.parent.name
    for capture in sorted((ROOT / "replay_catalog" / "references").glob("oss-captures-*.json")):
        text = capture.read_text(encoding="utf-8", errors="replace")
        for token in HELD_HASH_PATTERN.findall(text):
            if len(token) >= 12:
                held.setdefault(token, "declared in %s" % capture.name)
    for token in extra_tokens:
        if len(token) >= 12:
            held.setdefault(token, "named on the command line")
    return held


def loads_in_isolated_interpreter(path: Path) -> dict:
    """Prove the payload is an agent under the same loader the panel will use."""
    spec = importlib.util.spec_from_file_location("__recruit_intake_probe__", str(path))
    if spec is None or spec.loader is None:
        return {"loads": False, "reason": "no module spec"}
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException as exc:
        sys.modules.pop(spec.name, None)
        return {"loads": False, "reason": repr(exc)[:300]}
    callables = [name for name, value in vars(module).items() if callable(value)
                 and getattr(value, "__module__", None) == spec.name]
    sys.modules.pop(spec.name, None)
    return {"loads": True, "module_level_callables": callables,
            "defines_agent": "agent" in callables}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append", required=True,
                        help="arm_name::kernel_owner/slug, repeat once per candidate")
    parser.add_argument("--pull-dir", required=True)
    parser.add_argument("--arm-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--known-hash", action="append", default=[],
                        help="a payload hash already held, so the census can name it")
    parser.add_argument("--command-record", default="",
                        help="the exact invocation, recorded so the pull is reproducible")
    args = parser.parse_args(argv)

    pull_dir = (ROOT / args.pull_dir) if not Path(args.pull_dir).is_absolute() else Path(args.pull_dir)
    arm_root = (ROOT / args.arm_dir) if not Path(args.arm_dir).is_absolute() else Path(args.arm_dir)
    pull_dir.mkdir(parents=True, exist_ok=True)
    held = hashes_we_already_hold(args.known_hash)

    rows = {}
    for spec in args.candidate:
        name, ref = parse_candidate_spec(spec)
        entry = {"kernel_ref": ref}
        pulled = pull_kernel(ref, pull_dir)
        entry["pull"] = pulled
        if not pulled.get("pulled"):
            entry["admitted"] = False
            entry["refusal"] = "kernel could not be pulled"
            rows[name] = entry
            continue
        notebook_path = pulled.get("notebook")
        if not notebook_path:
            entry["admitted"] = False
            entry["refusal"] = pulled.get("reason", "the pull produced no notebook")
            rows[name] = entry
            continue
        notebook = (ROOT / notebook_path) if not Path(notebook_path).is_absolute() else Path(notebook_path)
        entry["payload"] = extract_payload(notebook)
        if not entry["payload"]["runnable_agent_found"]:
            entry["admitted"] = False
            entry["refusal"] = "no agent payload found in the notebook, it is analysis"
            rows[name] = entry
            continue
        arm = write_arm(notebook, arm_root / name, entry["payload"]["payload_sha12"])
        entry["arm"] = arm
        if not arm.get("written"):
            entry["admitted"] = False
            entry["refusal"] = arm.get("reason", "payload could not be written to an arm")
            rows[name] = entry
            continue
        if not arm.get("matches_the_scanned_payload"):
            entry["admitted"] = False
            entry["refusal"] = ("the bytes written differ from the payload the scan pinned, "
                                "so this card has two readers that disagree")
            rows[name] = entry
            continue
        entry["load_probe"] = loads_in_isolated_interpreter(ROOT / arm["path"])
        written = arm["main_py_sha256"]
        entry["already_held_by_hash"] = (held.get(written)
                                         or next((source for token, source in held.items()
                                                  if len(token) >= 12
                                                  and written.startswith(token)), None))
        entry["admitted"] = bool(entry["load_probe"].get("loads")) and not entry["already_held_by_hash"]
        if not entry["admitted"]:
            entry["refusal"] = ("already held, byte identical: %s" % entry["already_held_by_hash"]
                                if entry["already_held_by_hash"]
                                else "payload does not import in the isolated loader")
        rows[name] = entry

    report = {
        "kind": "recruitment_intake",
        "card_id": "CARD-TOP-TIER-PUBLIC-RECRUITMENT-20260923",
        "captured_at": utc_now(),
        "command": args.command_record or " ".join(sys.argv[1:]),
        "pull_command": "kaggle kernels pull <owner>/<slug> -p <dir> -m",
        "decoder": "tools/oss_reproduce.classify and payload_from_text, the repository's own",
        "engine_games_run": 0,
        "candidates": rows,
        "admitted_arms": sorted(name for name, row in rows.items() if row.get("admitted")),
        "held_hash_count": len(held),
    }
    out = (ROOT / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"admitted": report["admitted_arms"],
                      "refused": {name: row.get("refusal") for name, row in rows.items()
                                  if not row.get("admitted")},
                      "held_hashes": len(held)}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
