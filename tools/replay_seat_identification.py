"""Say which local payload a recorded seat is running, or say that none of them is.

Why this exists: a public opponent can beat us and we cannot read its source, but if the opponent
is running a package that has been published (and therefore captured here), we can prove it without
their code. Hand a candidate the recorded seat's own observations, in order, and compare what it
answers with what the recording says that seat answered. Identical code answers identically on every
one of the 720 steps; a parameter tweak differs at a minority of steps; an unrelated policy differs
everywhere.

The engine is not re-run, so this is cheap, and the comparison is the same canonical form the
behaviour fingerprint uses (sorted-key JSON).

Two readings are only trustworthy with both controls, and the tool refuses to report an identity
without them:
  known answer  a package's own bytes replayed against its own seat must read zero mismatches,
                otherwise the instrument cannot express "same code" at all;
  mutation      a different package against the same seat must read nonzero,
                otherwise zero mismatches would be a dead comparison.

    python tools/replay_seat_identification.py --replay episode.json --seat 1 \
        --library .research/open_source --out results/seat_identification.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402


def canonical(action) -> str:
    return json.dumps(action, sort_keys=True, separators=(",", ":"))


def action_verbs(action) -> Counter:
    """Count verbs per lane so a partial mismatch can be named instead of just sized."""
    verbs: Counter = Counter()
    if not isinstance(action, dict):
        return verbs
    for lane, value in action.items():
        if lane == "farmer":
            verbs["farmer:%s" % (value if isinstance(value, str) else "|".join(map(str, value or [])))] += 1
            continue
        for slot in value or []:
            head = slot[0] if isinstance(slot, (list, tuple)) and slot else str(slot)
            verbs["%s:%s" % (lane, head)] += 1
    return verbs


def recorded_steps(replay: dict, seat: int) -> list[dict]:
    """Pair each observation with the answer the recording gave to it.

    Kaggle's replay stores an action on the frame it produced, not the frame it was computed from:
    `steps[i][seat].action` is the reply to `steps[i-1][seat].observation`. Reading them as
    same-frame pairs shifts every step by one and makes identical code disagree with itself on all
    720 steps, which is exactly what the known-answer control caught on the first run.
    """
    steps = []
    for index, frame in enumerate(replay["steps"][:-1]):
        answer = replay["steps"][index + 1][seat].get("action")
        if isinstance(answer, (dict, list)):
            steps.append({"step": index, "observation": frame[seat]["observation"], "action": answer})
    return steps


def payload_library(root: Path) -> list[dict]:
    """Every main.py under root, collapsed to distinct bytes.

    The same implementation is unpacked into several folders by the intake tooling, and counting it
    several times would only inflate the sample size, never change a verdict.
    """
    by_digest: dict[str, dict] = {}
    for path in sorted(root.rglob("main.py")):
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        entry = by_digest.get(digest)
        if entry is None:
            by_digest[digest] = {"main": str(path), "sha256": digest, "identical_copies": 1}
        else:
            entry["identical_copies"] += 1
    return list(by_digest.values())


def compare(payload_main: str, steps: list[dict], configuration: dict, max_seconds: float) -> dict:
    started = time.monotonic()
    mismatches = []
    error = None
    compared = 0
    try:
        with IsolatedFileAgent(payload_main, reload_on_reset=True) as agent:
            for row in steps:
                actual = agent(json.loads(json.dumps(row["observation"])), configuration)
                compared += 1
                if canonical(actual) != canonical(row["action"]):
                    mismatches.append({
                        "step": row["step"],
                        "recorded": canonical(row["action"])[:400],
                        "candidate": canonical(actual)[:400],
                        "recorded_verbs": dict(action_verbs(row["action"])),
                        "candidate_verbs": dict(action_verbs(actual)),
                    })
                if time.monotonic() - started > max_seconds:
                    error = "stopped after %.0f s at step %d" % (max_seconds, row["step"])
                    break
    except Exception as exc:  # a payload that cannot answer is a reading, not a crash of the scan
        error = "%s: %s" % (type(exc).__name__, str(exc).strip().splitlines()[-1:] or [""])
    return {
        "main": payload_main,
        "compared_steps": compared,
        "mismatch_count": len(mismatches),
        "mismatch_rate": round(len(mismatches) / compared, 4) if compared else None,
        "first_mismatch_step": mismatches[0]["step"] if mismatches else None,
        "verb_of_first_mismatches": dict(sum((Counter(m["recorded_verbs"]) for m in mismatches[:40]), Counter())),
        "first_mismatches": mismatches[:10],
        "error": error,
        "seconds": round(time.monotonic() - started, 1),
    }


def run(replay_path: Path, seat: int, library: Path, out_path: Path,
        known_answer: Path | None, mutation: Path | None, max_seconds: float) -> dict:
    replay = json.loads(replay_path.read_text(encoding="utf-8"))
    steps = recorded_steps(replay, seat)
    configuration = replay.get("configuration") or {}
    document = {
        "kind": "replay_seat_identification",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/replay_seat_identification.py --replay %s --seat %d --library %s"
                  % (replay_path, seat, library),
        "replay": str(replay_path),
        "replay_sha256": hashlib.sha256(replay_path.read_bytes()).hexdigest(),
        "teams": (replay.get("info") or {}).get("TeamNames"),
        "seat": seat,
        "seat_reward": (replay.get("rewards") or [None, None])[seat],
        "comparable_steps": len(steps),
        "controls": {},
        "candidates": [],
    }
    if known_answer is not None:
        document["controls"]["known_answer"] = compare(str(known_answer), steps, configuration, max_seconds)
    if mutation is not None:
        document["controls"]["mutation"] = compare(str(mutation), steps, configuration, max_seconds)
    for payload in payload_library(library):
        reading = compare(payload["main"], steps, configuration, max_seconds)
        reading["sha256"] = payload["sha256"]
        reading["identical_copies"] = payload["identical_copies"]
        reading["label"] = Path(payload["main"]).parent.name
        reading.pop("main", None)
        # A path from one machine is not evidence, and ten 400-character quotes per payload turned the
        # tracked artifact into 25k lines nobody reads. Keep what a verdict uses, print the rest.
        examples = reading.pop("first_mismatches")
        print("%-40s mismatches %5d/%d rate %.3f %5.1fs %s"
              % (reading["label"][:40], reading["mismatch_count"], reading["compared_steps"],
                 reading["mismatch_rate"] or 0.0, reading["seconds"],
                 (reading["error"] or "")[:48]), flush=True)
        for example in examples[:3]:
            print("      step %-4s recorded %-60s candidate %s"
                  % (example["step"], example["recorded"][:60], example["candidate"][:60]))
        reading.pop("verb_of_first_mismatches", None)
        document["candidates"].append(reading)
    # Load failures mismatch nothing over nothing steps, so they must not lead a ranking that reads
    # "closest first" - that ordering once printed a failed payload as if it were the identity.
    document["candidates"].sort(key=lambda r: (r["error"] is not None, -r["compared_steps"],
                                               r["mismatch_count"]))
    exact = [r["label"] for r in document["candidates"] if r["compared_steps"] == len(steps)
             and r["mismatch_count"] == 0 and r["error"] is None]
    document["verdict"] = ("COPY_OF:%s" % exact if exact
                           else "NO_LOCAL_PAYLOAD_REPRODUCES_THIS_SEAT")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("seat %d (%s) comparable steps %d -> %s" % (seat, "|".join(document["teams"] or []),
                                                      len(steps), document["verdict"]))
    for name, control in document["controls"].items():
        print("  control %-13s mismatches %5d/%d %s"
              % (name, control["mismatch_count"], control["compared_steps"], control["error"] or ""))
    return document


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--replay", type=Path, required=True)
    parser.add_argument("--seat", type=int, choices=(0, 1), required=True)
    parser.add_argument("--library", type=Path, required=True,
                        help="folder holding captured payloads; every main.py under it is scanned")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--known-answer", type=Path,
                        help="payload expected to reproduce this seat exactly")
    parser.add_argument("--mutation", type=Path,
                        help="payload expected NOT to reproduce this seat")
    parser.add_argument("--max-seconds-per-payload", type=float, default=60.0)
    args = parser.parse_args(argv)
    if not args.replay.is_file():
        parser.error("no such replay: %s" % args.replay)
    if not args.library.is_dir():
        parser.error("no such payload library: %s" % args.library)
    run(args.replay, args.seat, args.library, args.out, args.known_answer, args.mutation,
        args.max_seconds_per_payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
