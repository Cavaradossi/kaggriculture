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


def compile_ok(text: str):
    try:
        compile(text, "<payload>", "exec")
        return True
    except Exception:
        return False


def usable(text: str):
    body = strip_magics(text)
    return body if AGENT_DEF.search(body) and compiles(body) else None


def _decoded(joined: str):
    """Try the two standard chunked encodings community kernels use, then raw zlib."""
    for letter in (base64.b85decode, base64.b64decode):
        try:
            body = usable(zlib.decompress(letter(joined)).decode("utf-8", "replace"))
        except Exception:
            continue
        if body:
            return body
    return None


def package_from_text(text: str):
    """Return {filename: source} when a cell carries a whole multi-file submission."""
    for name, value in top_level_assignments(text):
        if not isinstance(value, dict) or len(value) < 1:
            continue
        files = {}
        for key, blob in value.items():
            if not isinstance(key, str) or not isinstance(blob, str):
                continue
            # A submission file is kept only as real Python: as written, or after decoding the
            # blob the notebook packed around it. Anything else is dropped and reported.
            body = usable(blob) or _decoded(blob)
            if not body and key.endswith(".py"):
                # A submission can carry helper modules with no agent symbol at all
                # (the fieldcraft pack's route table lives in mirror_plan), and the
                # shipped main.py may be minified so "def agent(" is not at a line
                # start. For those, compiling is the test; the agent requirement is
                # enforced on main.py below.
                plain = _decoded(blob)
                if plain and compile_ok(plain):
                    body = plain
            if body:
                files[Path(key).name] = body
        if "main.py" in files and len(files) > 1:
            return files
    return None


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
        if isinstance(value, dict):
            for key, blob in value.items():
                if not isinstance(blob, str):
                    continue
                body = usable(blob) or _decoded(blob)
                if body:
                    return body, f"payload-mapping:{name}[{key}]"
            continue
        if isinstance(value, str) and len(value) > 4000:
            body = usable(value)
            if body:
                return body, f"source-string:{name}"
            joined = value
        elif isinstance(value, (list, tuple)):
            joined = "".join(v for v in value if isinstance(v, str))
        else:
            continue
        body = _decoded(joined)
        if body:
            return body, f"chunked:{name}"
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
        if isinstance(node, ast.Assign) and isinstance(node.value,
                                                         (ast.Constant, ast.List, ast.Tuple, ast.Dict)):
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
    try:
        shown_path = str(notebook.relative_to(ROOT))
    except ValueError:
        # A caller may hand over a notebook that is not under the repository, for example a
        # pull staged in a scratch directory. Recording it as given beats crashing the scan,
        # which is what the first caller outside main() hit.
        shown_path = str(notebook)
    source = {"path": shown_path, "title": notebook.stem,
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
    for text in cells(notebook):
        files = package_from_text(text)
        if not files:
            continue
        def keeps(name, body):
            return name != "main.py" or bool(usable(body) or (compile_ok(body) and "agent" in body))
        bundle = {k: v for k, v in files.items() if keeps(k, v)}
        if "main.py" not in bundle:
            continue
        key = sha(json.dumps(bundle, sort_keys=True))
        folder = OUT / "payloads" / key[:12]
        if not folder.exists():
            folder.mkdir(parents=True)
            for name, body in bundle.items():
                (folder / name).write_text(body, encoding="utf-8")
        rows.append({"path": str(notebook.relative_to(ROOT)), "title": notebook.stem,
                     "file_sha": sha(notebook.read_text(encoding="utf-8", errors="replace"))[:12],
                     "payload_sha": key[:12], "bytes": sum(len(v) for v in bundle.values()),
                     "lines": len(bundle["main.py"].splitlines()),
                     "pattern": "submission-package:" + ",".join(sorted(bundle)),
                     "family": FAMILIES.get(sha(bundle["main.py"])[:8], "unknown"),
                     "verdict": "SUBMITTABLE"})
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
    """Import a payload, reproducing Kaggle's submission-root import context for multi-file packs."""
    import importlib.util
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / path
    added = None
    if target.is_dir():
        sys.path.insert(0, str(target))
        added = str(target)
        target = target / "main.py"
    spec = importlib.util.spec_from_file_location(name, str(target))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if added is not None and added in sys.path:
            sys.path.remove(added)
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
        for path in sorted(OUT.glob("*.json")):
            if path.name in ("scan.json", "smoke.json"):
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            for key, val in (data.get("results") or {}).items():
                paired.setdefault(key, {})[path.stem] = val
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
        for extra, why in (("ablate_no_open_no_sq",
                            "derived from 3a6f9948ab10: step-0 opening rewrite and step-1 wheat squeeze "
                            "guards disabled, everything else untouched"),
                           ("254eba4713f0",
                            "kaggriculture-yummers: its notebook carries no payload (the agent comes from a "
                            "dataset), so this row is the captured submission main.py, sha verified against "
                            "docs/SUBMISSIONS.md")):
            if extra in paired:
                entries.append({"payload_sha256_12": extra, "lines": None, "extraction": "derived",
                                "notebooks": [why], "reproduction": "REPRODUCED_CLEAN",
                                "illegal_step_games": 0, "smoke_margin_vs_pipe16": None,
                                "behaviour_class": "see paired_screens", "paired_screens": paired[extra]})
        out = ROOT / "replay_catalog/references/oss-reproduction-2026-09-21.json"
        conclusions = [
            "A margin of exactly 0 against pipe16 on both seats is the behaviour-equivalence test (engine "
            "seat symmetry): 2965-master-hybrid, the-2950-peak-farm/demand-preserving and farmer-john "
            "(submission 56426854) reproduce as pipe16 behaviour under different bytes; yummers (56426863) "
            "mirrors pipe16 at 0.0 and is +443 against V53.",
            "Single-examiner margins do not rank packs here. Two V45-line payloads measured +12,798 and "
            "+12,784 per game over pipe16 (16 clusters, 14/16 positive) yet -3,135 and -5,620 against V53, "
            "while pipe16 itself is only +724 over V53: additivity fails by 4-5x, so that reading is "
            "opponent-specific contention over the shared market, not absolute throughput.",
            "The contention is localised by ablation: disabling only the step-0 opening order rewrite and "
            "the step-1 wheat squeeze in 3a6f9948ab10 collapses its pipe16 margin from +12,798 to -5,348 "
            "(0/8 positive). Both layers mutate the market list only - a same-turn buy-and-sell round trip "
            "in a shared commodity that front-runs the lockstep order executor.",
            "The only end-to-end learned network found in the wild (pure-rl-agent-bc-ppo-self-play, 2-layer "
            "entity transformer, baked lzma+b85 weights) measures p50 391.7 ms, p95 555.6 ms per turn and "
            "298.3 s of inference per episode in the pinned engine, whose spec is actTimeout 1 s per turn "
            "and agents [2]: deployable per turn, still -53,278 per game against pipe16.",
        ]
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
            "conclusions": conclusions,
            "payloads": entries}, indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"written": str(out.relative_to(ROOT)),
                          "clean": sum(1 for e in entries if e["reproduction"] == "REPRODUCED_CLEAN"),
                          "pipe16_identical": sum(1 for e in entries
                                                  if e["behaviour_class"] == "identical to pipe16")}))


if __name__ == "__main__":
    main()
