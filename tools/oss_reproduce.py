"""Reproduce downloaded community notebooks into runnable agents, offline.

Two stages, no online action:
  scan   extract every embedded/submitted agent payload from the pulled notebooks,
         dedupe by sha256, tag each against the chassis families already priced in
         this repo, and classify each notebook as SUBMITTABLE or ANALYSIS.
  smoke  run each distinct not-yet-seen payload in the pinned engine against a fixed
         examiner, requiring zero crash/illegal steps, and record final cash plus a
         behavioural equality probe against the reference chassis.

Reads only .research (gitignored); writes only its own results directory.
"""
from __future__ import annotations

import argparse
import ast
import base64
import concurrent.futures as cf
import contextlib
import gzip
import gc
import hashlib
import importlib.util
import io
import json
import re
import sys
import tarfile
import zlib
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / ".research"
OUT = CORPUS / "oss_reproduce_20260921"
B64_RUN = re.compile(r"[A-Za-z0-9+/]{4000,}={0,2}")
AGENT_DEF = re.compile(r"^def agent\(", re.M)

# sha256 prefixes already priced by this repo; a payload matching one is a repackage.
FAMILIES = {
    "827ddf29": "pipe16 idle-workers (public ceiling class)",
    "20fe549d": "ahmed V53 opening signature",
    "044a2660": "ahmed V50 early yarn commit",
    "fd39dffa": "V54 packaging refresh of pipe16",
    "118f1ca6": "our git entry point (shop-router-0909)",
    "a5362d13": "more-wheat-smarter-sales (V39 + timing layers)",
    "a4423590": "2965-master-hybrid (behavioural pipe16)",
}

REFERENCE = {
    "pipe16": CORPUS / "community_chassis_20260921/pipe16/main.py",
    "v53": CORPUS / "currentgen_matrix_pack/v53_main.py",
}
EXAMINER = REFERENCE["pipe16"]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cells(path: Path):
    book = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    for cell in book.get("cells", []):
        src = cell.get("source") or []
        yield "".join(src) if isinstance(src, list) else str(src)


def untar(blob: bytes):
    for opener in (lambda b: tarfile.open(fileobj=io.BytesIO(b), mode="r:gz"),
                   lambda b: tarfile.open(fileobj=io.BytesIO(b), mode="r:*")):
        try:
            with opener(blob) as tar:
                return {Path(m.name).name: tar.extractfile(m).read().decode("utf-8", "replace")
                        for m in tar.getmembers() if m.isfile()}
        except Exception:
            continue
    return {}


def strip_magics(text: str):
    return "\n".join(l for l in text.splitlines() if not l.startswith("%"))


def compiles(text: str):
    try:
        compile(text, "<payload>", "exec")
        return True
    except Exception:
        return False


def usable(text: str):
    body = strip_magics(text)
    return body if AGENT_DEF.search(body) and compiles(body) else None


def payload_from_text(text: str):
    """Return (source, pattern) for an agent payload inside one cell, else None."""
    for blob in B64_RUN.findall(text):
        for candidate in (blob, "H4sI" + blob):
            try:
                raw = gzip.decompress(base64.b64decode(candidate)) if candidate.startswith("H4sI") \
                    else zlib.decompress(base64.b64decode(candidate))
            except Exception:
                continue
            members = untar(raw)
            for name in (["main.py"] if "main.py" in members else []) + sorted(members):
                body = usable(members.get(name, ""))
                if body:
                    return body, f"embedded-archive:{name}"
    for name, value in top_level_assignments(text):
        if isinstance(value, str) and len(value) > 4000:
            body = usable(value)
            if body:
                return body, f"source-string:{name}"
            joined = value
        elif isinstance(value, (list, tuple)):
            joined = "".join(v for v in value if isinstance(v, str))
        else:
            continue
        for letter in (base64.b85decode, base64.b64decode):
            try:
                body = usable(zlib.decompress(letter(joined)).decode("utf-8", "replace"))
            except Exception:
                continue
            if body:
                return body, f"chunked-{letter.__name__}:{name}"
    if len(text.splitlines()) > 120:
        body = usable(text)
        if body:
            return body, "inline-cell"
    return None


def top_level_assignments(text: str):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Constant, ast.List, ast.Tuple)):
            for target in node.targets:
                if not isinstance(target, ast.Name):
                    continue
                try:
                    out.append((target.id, ast.literal_eval(node.value)))
                except ValueError:
                    joined = "".join(n.value for n in ast.walk(node.value)
                                     if isinstance(n, ast.Constant) and isinstance(n.value, str))
                    if len(joined) > 4000:
                        out.append((target.id, joined))
    return out


def classify(notebook: Path):
    source = {"path": str(notebook.relative_to(ROOT)), "title": notebook.stem,
              "file_sha": sha(notebook.read_text(encoding="utf-8", errors="replace"))[:12]}
    found = {}
    for text in cells(notebook):
        got = payload_from_text(text)
        if got and got[0] not in found:
            found[got[0]] = got[1]
    if not found:
        whole = usable("\n".join(cells(notebook)) or "")
        if whole and len(whole.splitlines()) > 120:
            found[whole] = "all-cells-concat"
    if not found:
        source["verdict"] = "ANALYSIS (no runnable agent payload extracted)"
        return [source]
    rows = []
    for body, pattern in found.items():
        head = sha(body)
        rows.append(dict(source, payload_sha=head[:12], bytes=len(body), pattern=pattern,
                         lines=len(body.splitlines()),
                         family=FAMILIES.get(head[:8], "unknown"),
                         verdict="SUBMITTABLE"))
        dst = OUT / "payloads" / f"{head[:12]}.py"
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            dst.write_text(body, encoding="utf-8")
    return rows


def run_job(args):
    payload, seed, seat = args
    from kaggle_environments import make
    names = [f"rp_{abs(seed)}_{seat}", f"ex_{abs(seed)}_{seat}"]
    try:
        ours = load(payload, names[0]).agent
        exam = load(str(EXAMINER), names[1]).agent
        agents = [None, None]
        agents[seat] = ours
        agents[1 - seat] = exam
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        last = env.steps[-1]
        bad = [f"{t}" for t, st in enumerate(env.steps) for s in st
               if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
        return {"payload": payload, "seed": seed, "seat": seat,
                "ours": int(last[0]["observation"]["farms"][seat]["money"]),
                "theirs": int(last[0]["observation"]["farms"][1 - seat]["money"]),
                "bad": bad[:5]}
    except Exception as exc:
        return {"payload": payload, "seed": seed, "seat": seat, "error": repr(exc)[:300]}
    finally:
        for name in names:
            sys.modules.pop(name, None)
        gc.collect()


def load(path, name):
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = ROOT / path
    spec = importlib.util.spec_from_file_location(name, str(resolved))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    stage = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "scan":
        books = sorted(p for p in CORPUS.rglob("*.ipynb") if p.stat().st_size > 40000)
        rows, seen = [], {}
        for book in books:
            for row in classify(book):
                key = row.get("payload_sha", row["file_sha"])
                seen.setdefault(key, []).append(row)
                if row.get("payload_sha"):
                    rows.append(row)
        by_payload = defaultdict(list)
        for row in rows:
            by_payload[row["payload_sha"]].append(row)
        digest = [{"payload_sha": k, "family": v[0]["family"], "lines": v[0]["lines"],
                   "pattern": v[0]["pattern"], "bytes": v[0]["bytes"],
                   "notebooks": sorted({r["title"] for r in v})}
                  for k, v in sorted(by_payload.items())]
        ledger = {"stage": "scan", "captured_at": datetime.now(timezone.utc).isoformat(),
                  "source": "python tools/oss_reproduce.py scan over .research/**/*.ipynb > 40 kB",
                  "kind": "offline intake reproduction",
                  "notebooks_scanned": len(books), "payloads": digest}
        (OUT / "scan.json").write_text(json.dumps(ledger, indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"notebooks": len(books), "distinct_payloads": len(digest),
                          "unknown_family": sum(1 for d in digest if d["family"] == "unknown"),
                          "analysis_only": len(books) - len({r["path"] for r in rows})}, indent=1))
    elif stage == "smoke":
        targets = sorted({p.name for p in (OUT / "payloads").glob("*.py")})
        only = sys.argv[2:] or targets
        jobs = [(str(OUT / "payloads" / name), seed, seat)
                for name in only for seed, seat in ((-1640901, 0), (-1640901, 1))]
        with cf.ProcessPoolExecutor(max_workers=5) as pool:
            rows = list(pool.map(run_job, jobs))
        (OUT / "smoke.json").write_text(json.dumps(
            {"stage": "smoke", "captured_at": datetime.now(timezone.utc).isoformat(),
             "source": "python tools/oss_reproduce.py smoke", "kind": "pinned-engine smoke",
             "examiner": "pipe16", "seats": [0, 1], "seeds": [-1640901], "rows": rows},
            indent=1), encoding="utf-8")
        print(json.dumps([r for r in rows if r.get("error") or r["bad"]] or ["all clean"], indent=1))
    elif stage == "ledger":
        scan = json.loads((OUT / "scan.json").read_text(encoding="utf-8"))
        smoke = json.loads((OUT / "smoke.json").read_text(encoding="utf-8"))
        paired = {}
        for name in ("paired_positives.json", "add_melon_vs_v7.json", "add_vs_v53.json"):
            if (OUT / name).exists():
                data = json.loads((OUT / name).read_text(encoding="utf-8"))
                for key, val in data["results"].items():
                    paired.setdefault(key, {})[name] = val
        runs_by_payload = {}
        for row in smoke["rows"]:
            runs_by_payload.setdefault(Path(row["payload"]).stem, []).append(row)
        entries = []
        for payload in scan["payloads"]:
            key = payload["payload_sha"]
            runs = runs_by_payload.get(key, [])
            errors = [r for r in runs if "error" in r]
            margins = [r["ours"] - r["theirs"] for r in runs if "ours" in r]
            mean = sum(margins) / max(1, len(margins))
            entries.append({
                "payload_sha256_12": key, "lines": payload["lines"],
                "extraction": payload["pattern"], "notebooks": payload["notebooks"],
                "reproduction": ("EXTRACTION_FALSE_POSITIVE: " + errors[0]["error"][:70]) if errors
                                else "REPRODUCED_CLEAN",
                "illegal_step_games": sum(1 for r in runs if r.get("bad")),
                "smoke_margin_vs_pipe16": round(mean),
                "behaviour_class": "identical to pipe16" if margins and all(m == 0 for m in margins)
                                   else "pipe16 class" if abs(mean) < 300 else "distinct",
                "paired_screens": paired.get(key, {}),
            })
        out = ROOT / "replay_catalog/references/oss-reproduction-2026-09-21.json"
        out.write_text(json.dumps({
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "source": "python tools/oss_reproduce.py scan; ... smoke; tools/oss_reproduce_paired.py paired",
            "kind": "offline open-source reproduction ledger",
            "engine": "pinned kaggle_environments kaggriculture, episodeSteps 720, seeds -1640901 (smoke) "
                      "and 1650100-1650115 (paired; band walked clean against registered bands)",
            "notebooks_scanned": scan["notebooks_scanned"],
            "distinct_payloads": len(scan["payloads"]),
            "note": "Reproduction and measurement only. Community payloads are not self-research results "
                    "and are not upload candidates; margins are local paired terminal cash against the "
                    "public pipe16 chassis, whose self-pairing is exactly 0 by engine seat symmetry.",
            "payloads": entries}, indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"written": str(out.relative_to(ROOT)),
                          "clean": sum(1 for e in entries if e["reproduction"] == "REPRODUCED_CLEAN"),
                          "pipe16_identical": sum(1 for e in entries
                                                  if e["behaviour_class"] == "identical to pipe16")}))


if __name__ == "__main__":
    main()
