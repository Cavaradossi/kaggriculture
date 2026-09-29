"""Which payloads does the ladder run a different callable from `module.agent`, and how many cache rows
were produced before the entry rule was pinned?

Two questions this answers, both raised by the 2026-09-28 correction (a 513-cluster gate-passing edge
+664 against v53 became +255 = undifferentiated once the positional entry rule was applied):

1. `audit` - for each payload, the name of the callable Kaggle would run (last module-level callable) versus
   the name `module.agent`. A delegating wrapper (`return agent(...)`) is harmless, an independent
   implementation is not, and only the byte-level comparison says which case a payload is in.
2. `coverage` - for a pair and seed band, how many rows carry the `entry` field written by `oss_ladder.one()`
   since the fix. Rows without it predate the field, so mixing them with post-fix rows inside one triangle is
   the mistake that produced the wrong number; the gate refuses to report a mixed band as clean.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or Path(__file__).resolve().parents[1])
CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(CODE_ROOT))

from tools import oss_ladder  # noqa: E402
from kaggle_environments.agent import get_last_callable  # noqa: E402


def payload_files(payloads):
    """One (key, target) per payload file, where the key is the ladder's own handle for it.

    The key used to be `path.stem[:12]`. Measured 2026-09-29: four payloads staged on 09-26 share the
    first twelve characters of their names (`arrivals20260926_*`), so the truncated key made four
    different files indistinguishable in the report and unjoinable against cache rows, which are named
    by the full stem. The content hash is reported beside the key instead: identical bytes are then
    visible as copies without the file name carrying identity.
    """
    out = []
    for path in sorted(Path(payloads).glob("*")):
        if path.is_file() and path.suffix == ".py":
            out.append((path.stem, path))
        elif path.is_dir() and (path / "main.py").exists():
            out.append((path.name, path / "main.py"))
    return out


def entry_pair(target):
    """(name Kaggle runs, name of module.agent, status) for one payload file.

    Both halves can legitimately fail. `get_last_callable` execs the source, so a payload that imports a
    module absent from this environment raises InvalidArgument here - and would raise the same way inside
    `oss_ladder.one()`, which is worth knowing rather than crashing the sweep over. Status is `ok` only when
    both names resolved; anything else is reported as needing a human, never as "no difference".
    """
    raw = target.read_text(encoding="utf-8")
    try:
        positional = get_last_callable(raw, path=str(target))
        positional_name = getattr(positional, "__name__", "?")
        positional_error = None
    except Exception as exc:
        positional_name, positional_error = None, "%s: %s" % (type(exc).__name__, str(exc)[:120])

    named_name, exec_error = None, None
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location("ladder_entry_audit_probe", str(target))
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
        finally:
            sys.modules.pop(spec.name, None)
        named_name = getattr(module, "agent", None).__name__ if hasattr(module, "agent") else None
    except Exception as exc:
        exec_error = "%s: %s" % (type(exc).__name__, str(exc)[:120])

    if positional_error or exec_error:
        status = "needs_human_review"
    else:
        status = "ok"
    return {"positional_entry": positional_name, "module_agent": named_name, "status": status,
            "positional_error": positional_error, "exec_error": exec_error}


def audit(payloads, stems=None):
    rows = []
    for stem, path in payload_files(payloads):
        if stems and stem not in stems:
            continue
        got = entry_pair(path)
        rows.append({"payload": stem,
                     "content_sha12": hashlib.sha256(path.read_bytes()).hexdigest()[:12],
                     **got,
                     "differs_from_agent": bool(got["status"] == "ok" and got["positional_entry"]
                                                != got["module_agent"])})
    return rows


def coverage(cache, left, right, lo, hi):
    counts = Counter()
    for path in Path(cache).glob("*.json"):
        parts = path.stem.split("__")
        if len(parts) < 4 or not parts[2].isdigit():
            continue
        if not ({parts[0], parts[1]} == {left, right}):
            continue
        if not (lo <= int(parts[2]) <= hi):
            continue
        row = json.loads(path.read_text(encoding="utf-8"))
        if row.get("error"):
            counts["error_rows"] += 1
            continue
        entry = row.get("entry")
        if not entry:
            counts["rows_without_entry_field"] += 1
        else:
            counts["rows_with_entry_field"] += 1
            counts["entry_names:" + ",".join(sorted(entry.values()))] += 1
    return dict(counts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=("audit", "coverage"))
    ap.add_argument("--payloads", default=str(oss_ladder.PAYLOADS))
    ap.add_argument("--stems", default="", help="audit: comma list of payload stems, default all")
    ap.add_argument("--cache", default=str(oss_ladder.CACHE))
    ap.add_argument("--left", default="")
    ap.add_argument("--right", default="")
    ap.add_argument("--seed-band", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.stage == "audit":
        stems = {s.strip() for s in args.stems.split(",") if s.strip()} or None
        rows = audit(args.payloads, stems)
        differing = [r for r in rows if r["differs_from_agent"]]
        review = [r for r in rows if r["status"] != "ok"]
        document = {"kind": "ladder_entry_audit", "stage": "audit",
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "source": "python tools/ladder_entry_audit.py " + " ".join(sys.argv[1:]),
                    "payloads_checked": len(rows),
                    "differing_from_module_agent": [
                        {"payload": r["payload"], "positional_entry": r["positional_entry"],
                         "module_agent": r["module_agent"]} for r in differing],
                    "needs_human_review": [{"payload": r["payload"], "error": r["positional_error"]
                                            or r["exec_error"]} for r in review],
                    "counts": {"differing": len(differing), "needs_human_review": len(review)},
                    "rows": rows}
    else:
        lo, hi = (int(x) for x in args.seed_band.split("-"))
        document = {"kind": "ladder_entry_audit", "stage": "coverage",
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "source": "python tools/ladder_entry_audit.py " + " ".join(sys.argv[1:]),
                    "pair": [args.left, args.right], "seed_band": args.seed_band,
                    "counts": coverage(args.cache, args.left, args.right, lo, hi)}
        counts = document["counts"]
        document["mixed_band"] = bool(counts.get("rows_without_entry_field")
                                      and counts.get("rows_with_entry_field"))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in document.items() if k != "rows"}, ensure_ascii=False)[:900])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
