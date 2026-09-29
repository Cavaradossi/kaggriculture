"""Backfill the verdict of prereg cards whose conclusion was never written into the card.

Why this exists
---------------
An audit of `src/agent/experiments/prereg/*.json` found 47 files with no
decision-bearing field. That was read as "30% of experiments have no conclusion".
Re-deriving the evidence showed the opposite: of the 157 cards in the directory, 46
carried no decision field, and all 46 had a conclusion on disk or in the archive. It was
simply never linked back into the card file, so a machine query returned "no verdict".

Root cause of the audit error, worth recording: the conclusion lives in **five**
storage forms, and an audit that knows only one of them silently reports a much
worse picture than reality.

  1. `results/<card>.json`                      -- flat JSON, `status` / `decision`
  2. `results/<card>/decision.json`             -- directory form, `verdict`
  3. `results/<other-name>/decision.json`       -- same card, renamed directory
  4. `replay_catalog/references/<slug>.json`    -- captured-evidence record; names its own
                                                   card in a `preregistration` field
  5. `docs/history/*.md`                        -- append-only archive entry

Form 4 was missed by the second sweep too: `sch005_pickup_budget` has no result file at
all, only a reference record, and so was reported as having no verdict.

This tool resolves each card from those sources and writes the verdict into the card,
recording which source it came from. The list above is a taxonomy of storage forms, not the
resolution order (see `resolve` for that). It never invents a verdict: a card with no
evidence is marked `UNRESOLVED_NO_RECORD` and listed for the operator.

Usage
-----
    python tools/card_verdict_backfill.py --check    # report only, exit 1 if any card lacks a status
    python tools/card_verdict_backfill.py            # dry run, print what would change
    python tools/card_verdict_backfill.py --apply    # write the verdicts into the cards
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results"
REFERENCES = ROOT / "replay_catalog" / "references"
HISTORY = ROOT / "docs" / "history"

# A field that answers "what happened to this card". If any is present and non-empty the
# card is already resolvable and this tool leaves it alone.
DECISION_FIELDS = (
    "status",
    "decision",
    "verdict",
    "outcome",
    "final_disposition",
    "implementation_status",
)

# Files in the prereg directory that are not experiment cards: they are registries or
# control bindings that cards point at. Listed explicitly (never skipped silently) so the
# coverage denominator stays honest.
NON_CARD_FILES = {
    "seed_registry": "seed allocation registry, not a card",
    "CONTROL_BINDING_option_consumer_v1_q51": "control binding referenced by a card, not a card",
}

# Cards whose result directory does not share the card name.
RESULT_DIR_ALIASES = {
    "final_route_selector_648_20260921": "final_route_selector_20260921",
    "shaped_day_potential_ppo_20260921": "shaped_horizon_ppo_20260921",
}

# Cards resolved from the append-only archive or from a result file that the card itself
# does not name. Each entry carries the exact place the verdict was read from; nothing here
# is inferred from context.
#
# These are checked **before** the captured-evidence records, deliberately. Three of these
# cards also have a `replay_catalog/references/` record whose own field reads differently
# (`bb_multiworker_crop_grid` = `WORSE` vs the archive's `DECIDED_REJECT_TRAIN_GATE`;
# `opening_book` / `opening_book_prefix` = their train-gate verdicts vs the archive's
# production disposition). The job here is to fill gaps, not to re-adjudicate a conclusion
# that was already recorded, so a measurement record never overwrites one. The record
# stays reachable from the card through the archive entry's own source.
ARCHIVE_VERDICTS = {
    "bb_multiworker_crop_grid": (
        "DECIDED_REJECT_TRAIN_GATE",
        "docs/history/planning.md",
        "Imported blackbox crop lanes: no survivor (2026-08-15); 0/8 clusters, Wilson95 [0.000, 0.324]",
    ),
    "demand_conditioned_strawberry": (
        "DECIDED_REJECT_TRAIN_GATE",
        "docs/history/foundation.md",
        "train gate not passed 2026-09-03; branch executed, may not be re-run, thresholds may not be retuned",
    ),
    "e6_opp": (
        "ablation closed",
        "docs/history/foundation.md",
        "E6 行（同一份档案，`experiments/prereg/e6_opp.json` + 84 局）：经验规则未通过\"每类对手有正收益、无负配对\"的晋级门禁；"
        "tracker 保留观测，消费者生产默认关闭",
    ),
    "reverify_survivor": (
        "DECIDED_NO_SURVIVOR_NO_WRONGLY_KILLED_CANDIDATE",
        "docs/history/foundation.md",
        "all three suspected-wrongly-killed candidates below STRICTLY_BETTER; production strategy.json unchanged",
    ),
    "reverify_option_consumer_v1_q51": (
        "DECIDED_UNREGISTERED_POSTHOC_NOT_UPLOADABLE",
        "docs/history/planning.md",
        "Q51 prereg was ex-post; cannot authorise promotion or holdout",
    ),
    "reverify_option_consumer_v1_fixed": (
        "DECIDED_PROTOCOL_FIX_LANDED_HARNESS_NOT_RUN",
        "docs/history/planning.md",
        "repaired harness recorded own+opp reward and stated incumbent head-to-head as the authoritative read; not run at decision time",
    ),
    "opening_book": (
        "FAIL_HOLDOUT",
        "src/agent/experiments/results/e1_rescue/decision.json",
        "candidates.opening_book_false.holdout.cvar_prereg: the executable Wilson gate passed on train/validation/holdout "
        "but E1's prereg CVaR10 clause failed on holdout (33929.0 vs control 45562.0), so the record decides "
        "\"NO_PROMOTE. ... Production opening_book stays true.\"",
    ),
    "opening_book_prefix": (
        "DRAFT",
        "src/agent/experiments/prereg/opening_book_retirement_gate.json",
        "the gate card this lane names as its prior evidence still reads status=DRAFT, so the retirement was never decided; "
        "E1 (`results/e1_rescue/decision.json`) leaves production opening_book true",
    ),
}

# Cards with no recoverable verdict anywhere. Marked explicitly so the gap is visible
# instead of absent.
UNRESOLVED_VERDICT = "UNRESOLVED_NO_RECORD"

ENTRY_BLOCK = re.compile(r"<!-- BEGIN ORIGINAL eh-\d+ -->.*?<!-- END ORIGINAL eh-\d+ -->", re.S)
VERDICT_LINE = re.compile(r"\*\*决策\*\*：(.{0,220})")
VERDICT_TOKEN = re.compile(r"`([A-Z][A-Z0-9_./ ]{3,90})`")


def archive_verbatim_verdict(md_ref, card):
    """The verdict wording `docs/history/*.md` itself uses for this card, or None.

    `ARCHIVE_VERDICTS` hand-wrote tokens such as `DECIDED_REJECT_TRAIN_GATE` where the cited entry
    actually reads `NO_SURVIVOR_FOR_IMPORTED_BLACKBOX_CROP_LANES`, and `DECIDED_ACCEPT_FOUNDATION_PASS`
    where it reads `FOUNDATION_PASS`. Measured 2026-09-27: applying those labels made
    `test_prereg_status_writeback` refuse 5 of 9 rows, because a restyled conclusion is an invented
    conclusion. The archive's own string is read here and used unchanged; when an entry states no
    verdict token the card stays unresolved instead of being given one.
    """
    path = ROOT / md_ref
    if not path.is_file():
        return None
    body = path.read_text(encoding="utf-8")
    hyphen = card.replace("_", "-")
    for entry in ENTRY_BLOCK.findall(body):
        if "prereg/%s.json" % card not in entry and "prereg/%s.json" % hyphen not in entry:
            continue
        line = VERDICT_LINE.search(entry)
        if not line:
            continue
        # The archive's own convention is `- **决策**：\`<VERDICT>\`。` followed by prose that may
        # backtick other terms (`STRICTLY_BETTER`, a gate name). Requiring a single token rejected
        # five cards whose verdict is plainly written; the first token is the verdict, the rest are
        # the sentence, and `test_prereg_status_writeback` re-checks containment independently.
        tokens = [token.strip() for token in VERDICT_TOKEN.findall(line.group(1))]
        if tokens:
            return tokens[0]
    return None



def entry_names_the_card(md_ref, card, label):
    """Is `label` written byte-for-byte in an archive entry that names this card?

    `verbatim_in_source` asks the same question later; this is the version that runs while a
    verdict is still being chosen. The e6_opp case needs it: the archive records that lane's
    disposition in a table row, so the token extractor in `archive_verbatim_verdict` has nothing
    to find, and without this fallback a card whose conclusion is plainly on the page would be
    stamped `UNRESOLVED_NO_RECORD`.
    """
    path = ROOT / md_ref
    if not path.is_file():
        return False
    body = path.read_text(encoding="utf-8")
    hyphen = card.replace("_", "-")
    return any(label in entry for entry in ENTRY_BLOCK.findall(body)
               if "prereg/%s.json" % card in entry or "prereg/%s.json" % hyphen in entry)


def detect_indent(text: str) -> int:
    """Reuse the file's own indentation so a backfill does not reformat the whole card."""
    m = re.search(r"^\{\n( +)", text)
    return len(m.group(1)) if m else 1


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def verdict_in(obj):
    """Return (field, value) for the first decision-bearing field present, else None.

    Verdicts are not always at the top level: some records nest them under `result`
    (measured: `prereg/option_consumer_v2.json` carries
    `result.decision = "REJECTED_TRAIN_GATE + ARCHIVED_COOLDOWN"`) or inside `decision`
    itself (measured: `results/e5_land.json` carries `decision.status =
    "closed-reactive-paired-ab"`). Searching only the top level silently re-classifies
    those as "no verdict", which is the exact failure this tool exists to stop.
    """
    if not isinstance(obj, dict):
        return None
    for field in ("verdict", "status", "decision", "outcome", "final_disposition"):
        value = obj.get(field)
        if not value:
            continue
        if isinstance(value, dict):
            nested = verdict_in(value)
            if nested:
                return f"{field}.{nested[0]}", nested[1]
            continue
        return field, value
    for container in ("result", "summary", "prereg_extra"):
        nested = verdict_in(obj.get(container))
        if nested:
            return f"{container}.{nested[0]}", nested[1]
    return None


def summarise(value, limit: int = 220) -> str:
    if isinstance(value, str):
        return value[:limit]
    return json.dumps(value, ensure_ascii=False, sort_keys=True)[:limit]


# Gate rows, in reading order, as (evidence-record key, shorthand). A card's result file is
# normally `{status, train_gate: {summary: {...}}, validation_gate: {...}, holdout_gate: {...},
# decision: {...}}`, so the measured numbers sit one level down. Reading only the top level is
# what made 35 of the 46 backfilled cards fall back to a truncated JSON dump of the whole
# record. Reference records use the shorter keys, hence both spellings.
GATE_ROWS = (
    ("train_gate", "train"),
    ("validation_gate", "validation"),
    ("holdout_gate", "holdout"),
)
_COUNT_SHORT = {"wins": "w", "draws": "d", "losses": "l"}
_GATE_NUMBERS = (
    "n_clusters", "paired_score", "ci_low", "ci_high",
    "mean_reward", "min_reward", "candidate_mean_reward", "control_mean_reward",
    "crashes", "verdict",
)

# Keys that are identifiers or schema bookkeeping, never evidence.
_DIGEST_SKIP = {"id", "schema_version", "campaign", "prereg", "preregistration", "source_commit"}

# Identity/path fields. They matter for auditing but they are long, and in file order they
# come before the numbers: on `bb-multiworker-crop-grid-001-train-vs-champion.json` taking
# the first scalars in order produced `candidate=<path> | opponent=<path> | n=8 | wins=0`
# and dropped `losses=8` / `ci_high=0.324`. The measurements are emitted first instead.
_DIGEST_PATHY = {"candidate", "opponent", "evidence", "source", "mode", "worktree", "agent"}
_DIGEST_ORDER = (
    "verdict", "n_clusters", "n", "wins", "draws", "losses", "win_rate",
    "paired_score", "ci_low", "ci_high", "mean_reward", "min_reward", "crashes",
)


def _compact_gate(gate: dict) -> str:
    summary = gate.get("summary")
    if not isinstance(summary, dict):
        # Captured-evidence records keep the counts flat in the gate object itself
        # (`{"train": {"n_clusters": 8, "wins": 1, ...}}`), not under `summary`.
        summary = gate
    bits = [f"{_COUNT_SHORT[k]}={summary[k]}" for k in _COUNT_SHORT if k in summary]
    for key in _GATE_NUMBERS:
        if key not in summary:
            continue
        value = summary[key]
        if key in ("ci_low", "ci_high") and isinstance(value, float):
            value = round(value, 3)
        bits.append(f"{key}={value}")
    if bits:
        return " ".join(str(b) for b in bits)

    status = gate.get("status")
    reason = gate.get("reason") or gate.get("note") or ""
    if status:
        return f"status={status}" + (f" ({summarise(reason, 90)})" if reason else "")
    return summarise(gate, 140)


def _flat_evidence(record, limit: int = 10) -> list[str]:
    """Fallback for records with no gate rows: measurements first, then prose.

    Measured on `results/e4_l2b.json`, a screening record whose only outputs are
    `baseline_terminal_value` / `candidate_count` / `feasible_count` / `interpretation`.
    Dumping the whole record as JSON there is technically evidence but unreadable. Only the
    record's own fields are used: recursing would pull config parameters such as `buy_land`
    out of `top_candidates[0].params` and present them as findings.
    """
    ordered = [
        f"{key}={summarise(record[key], 80)}"
        for key in _DIGEST_ORDER
        if key in record and not isinstance(record[key], (dict, list, tuple))
    ]
    for key, value in record.items():
        if key in _DIGEST_ORDER or key in _DIGEST_SKIP or key in _DIGEST_PATHY:
            continue
        if isinstance(value, (dict, list, tuple)) or value in (None, "", [], {}):
            continue
        if isinstance(value, str) and len(value) > 60:
            continue
        ordered.append(f"{key}={summarise(value, 80)}")

    prose = [
        f"{key}={summarise(value, 180)}"
        for key, value in record.items()
        if isinstance(value, str) and len(value) > 60 and key not in _DIGEST_SKIP
    ]
    return ordered[:limit] + prose[:1]


def evidence_summary(record) -> str:
    """Compose a readable one-line summary of the record that carries the verdict."""
    if not isinstance(record, dict):
        return summarise(record)

    parts = []
    for full_key, short_key in GATE_ROWS:
        gate = record.get(full_key) or record.get(short_key)
        if isinstance(gate, dict):
            parts.append(f"{short_key}: {_compact_gate(gate)}")

    if not parts:
        gate = record.get("clusters")
        if isinstance(gate, dict):
            parts.append(f"clusters: {_compact_gate(gate)}")

    if not parts:
        parts.extend(_flat_evidence(record))

    if not parts:
        return summarise(record)

    decision = record.get("decision")
    if isinstance(decision, dict):
        reason = decision.get("reason") or decision.get("summary") or decision.get("action")
        if reason:
            parts.append(summarise(reason, 200))
    elif isinstance(decision, str) and decision:
        parts.append(decision)

    return " | ".join(parts)[:600]


def load_cards() -> list[tuple[str, dict]]:
    cards = []
    for path in sorted(PREREG.glob("*.json")):
        try:
            doc = read_json(path)
        except json.JSONDecodeError:
            continue
        if isinstance(doc, dict):
            cards.append((path.stem, doc))
    return cards


def unresolved_cards() -> list[tuple[str, dict]]:
    out = []
    for name, doc in load_cards():
        if name in NON_CARD_FILES:
            continue
        if any(doc.get(f) not in (None, "") for f in DECISION_FIELDS):
            continue
        out.append((name, doc))
    return out


def _reference_evidence() -> dict[str, list[Path]]:
    """Index the captured-evidence records that name their own prereg card.

    A record under `replay_catalog/references/` carries a `preregistration` field pointing
    at the card, which makes the match exact instead of guessed.
    """
    index: dict[str, list[Path]] = {}
    for path in sorted(REFERENCES.glob("*.json")):
        try:
            record = read_json(path)
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(record, dict):
            continue
        declared = record.get("preregistration")
        if isinstance(declared, str) and declared:
            index.setdefault(Path(declared).stem, []).append(path)
    return index


_REFERENCE_INDEX: dict[str, list[Path]] | None = None


def reference_evidence(name: str) -> list[Path]:
    """Captured-evidence records for one card: those that declare it, then slug matches.

    The slug form (`<card name, underscores as hyphens>`, optionally followed by `-001`
    and a free-text suffix) catches records whose `preregistration` field was dropped. It
    is anchored so `opening_book` does not pick up `opening-book-prefix-001`.
    """
    global _REFERENCE_INDEX
    if _REFERENCE_INDEX is None:
        _REFERENCE_INDEX = _reference_evidence()

    found = list(_REFERENCE_INDEX.get(name, ()))
    pattern = re.compile(rf"^{re.escape(name.replace('_', '-'))}(-\d{{3}}(-.*)?)?$")
    for path in sorted(REFERENCES.glob("*.json")):
        if path not in found and pattern.match(path.stem):
            found.append(path)
    return found


def resolve(name: str, doc: dict):
    """Resolve one card's verdict. Returns (status, decision_ref, source, summary) or None.

    Priority: `results/<name>.json` -> `results/<name>_NNN.json` -> `results/<dir>/decision.json`
    (including the renamed directories in `RESULT_DIR_ALIASES`) -> `ARCHIVE_VERDICTS` ->
    captured-evidence records under `replay_catalog/references/` -> a decision-bearing field
    already inside the card. Archive beats the evidence records so that no already-recorded
    conclusion changes.
    """
    flat = RESULTS / f"{name}.json"
    if flat.exists():
        record = read_json(flat)
        found = verdict_in(record)
        if found:
            field, value = found
            return (
                value if isinstance(value, str) else summarise(value, 120),
                str(flat.relative_to(ROOT)).replace("\\", "/"),
                f"results/{name}.json field `{field}`",
                evidence_summary(record),
            )

    # Numbered result files (`<card>_001.json`) are the same card: measured on
    # `day_option_compiler`, whose `FOUNDATION_PASS` sits in `results/day_option_compiler_001.json`
    # while this resolver only looked for `results/day_option_compiler.json`.
    for numbered in sorted(RESULTS.glob("%s_[0-9][0-9][0-9].json" % name)):
        record = read_json(numbered)
        found = verdict_in(record)
        if found:
            field, value = found
            return (
                value if isinstance(value, str) else summarise(value, 120),
                str(numbered.relative_to(ROOT)).replace("\\", "/"),
                "results/%s field `%s`" % (numbered.name, field),
                evidence_summary(record),
            )

    for dirname in (name, RESULT_DIR_ALIASES.get(name)):
        if not dirname:
            continue
        decision = RESULTS / dirname / "decision.json"
        if decision.exists():
            record = read_json(decision)
            found = verdict_in(record)
            if found:
                field, value = found
                return (
                    value if isinstance(value, str) else summarise(value, 120),
                    str(decision.relative_to(ROOT)).replace("\\", "/"),
                    f"results/{dirname}/decision.json field `{field}`",
                    evidence_summary(record),
                )

    if name in ARCHIVE_VERDICTS:
        status, source, summary = ARCHIVE_VERDICTS[name]
        if source.endswith(".md"):
            verbatim = archive_verbatim_verdict(source, name)
            if verbatim is None and entry_names_the_card(source, name, status):
                # The archive records its dispositions in table prose rather than in a backticked
                # 决策 line, so the token extractor finds nothing. A label quoted byte-for-byte from
                # the entry that names this card is still a quote, not a restyling.
                verbatim = status
            if verbatim is None:
                return (
                    UNRESOLVED_VERDICT, source,
                    "archive %s states no single verdict token for this card" % source,
                    "The hand-written label %r is not what the archive says, and the archived entry "
                    "records either nothing verdict-shaped or more than one candidate. Left "
                    "unresolved rather than restyled: %s" % (status, summary),
                )
            if verbatim != status:
                summary = ("backfill table said %r; the archive entry says %r and the archive wins. %s"
                           % (status, verbatim, summary))
            status = verbatim
        return status, source, f"archive {source}", summary

    for path in reference_evidence(name):
        try:
            record = read_json(path)
        except (json.JSONDecodeError, OSError):
            continue
        found = verdict_in(record)
        if found:
            field, value = found
            return (
                value if isinstance(value, str) else summarise(value, 120),
                str(path.relative_to(ROOT)).replace("\\", "/"),
                f"replay_catalog/references/{path.name} field `{field}`",
                evidence_summary(record),
            )

    # Last resort: the verdict is already inside the card, just not in a field an audit
    # looks for. Measured: `prereg/option_consumer_v2.json` carries
    # `result.decision = "REJECTED_TRAIN_GATE + ARCHIVED_COOLDOWN"`. Promoting it to a
    # top-level field is what makes the card machine-queryable.
    found = verdict_in(doc)
    if found:
        field, value = found
        return (
            value if isinstance(value, str) else summarise(value, 120),
            str((PREREG / ("%s.json" % name)).relative_to(ROOT)).replace("\\", "/"),
            f"own field `{field}`",
            summarise(value),
        )

    return None


def build_plan():
    plan, unresolved = [], []
    for name, doc in unresolved_cards():
        found = resolve(name, doc)
        if found is None:
            unresolved.append(name)
            found = (
                UNRESOLVED_VERDICT,
                "",
                "no verdict found in results flat, results directory, result-dir alias, "
                "replay_catalog/references, or docs/history",
                "No recorded conclusion was recoverable from any known evidence source. "
                "Marked unresolved so the gap is visible; not a negative result.",
            )
        status, ref, source, summary = found
        plan.append(
            {
                "name": name,
                "path": PREREG / f"{name}.json",
                "status": status,
                "decision_ref": ref,
                "source": source,
                "summary": summary,
                "doc": doc,
            }
        )
    return plan, unresolved


def verbatim_in_source(entry):
    """Does the cited artifact really say this string? `test_prereg_status_writeback` asks the same
    question, so asking it here turns the tool from a label writer into a label reporter.

    Measured 2026-09-27: five of the nine `ARCHIVE_VERDICTS` labels are restylings of what the
    archive says (`DECIDED_REJECT_TRAIN_GATE` for `NO_SURVIVOR_FOR_IMPORTED_BLACKBOX_CROP_LANES`),
    and applying them made the writeback test refuse 5 of 9 rows. A verdict that cannot be quoted
    from its own source is not backfilled.
    """
    status, ref = entry["status"], entry["decision_ref"]
    if not ref:
        return False
    path = ROOT / ref
    if not path.is_file():
        return False
    body = path.read_text(encoding="utf-8")
    if ref.endswith(".md"):
        hyphen = entry["name"].replace("_", "-")
        entries = [e for e in ENTRY_BLOCK.findall(body)
                   if "prereg/%s.json" % entry["name"] in e or "prereg/%s.json" % hyphen in e]
        return any(status in e for e in entries)
    return status in body


def insert_top_level_keys(text: str, payload) -> str:
    """Insert top-level keys into the raw card text, leaving every other byte alone.

    Round-tripping through `json.dumps` reformats the whole card: every inline array is
    expanded onto its own line. Measured cost of doing that to 45 cards was +2917/-1737
    lines for a change that adds five keys, which makes the diff unreviewable and hides
    whether anything else moved. The insertion is therefore done textually, at the root
    closing brace.
    """
    stripped = text.rstrip()
    if not stripped.endswith("}"):
        raise ValueError("card does not end with a top-level object brace")
    head = stripped[:-1].rstrip()
    pad = " " * detect_indent(text)
    lines = ",\n".join(
        f"{pad}{json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}"
        for key, value in payload
    )
    body = head + ("\n" if head.endswith("{") else ",\n") + lines
    return body + "\n}" + text[len(stripped):]


def apply_entry(entry) -> None:
    path = entry["path"]
    text = path.read_text(encoding="utf-8")
    try:
        doc = json.loads(text)
    except json.JSONDecodeError:
        return
    if not isinstance(doc, dict):
        return

    if any(doc.get(f) not in (None, "") for f in DECISION_FIELDS):
        return  # already resolved; idempotent

    payload = [
        ("status", entry["status"]),
        (
            "decision",
            {
                "status": entry["status"],
                "summary": entry["summary"],
                "recorded_without_a_run_by_this_card": True,
            },
        ),
    ]
    if entry["decision_ref"]:
        payload.append(("decision_ref", entry["decision_ref"]))
    payload.append(("status_backfilled_at_utc", datetime.now(timezone.utc).isoformat()))
    payload.append(("status_backfilled_from", entry["source"]))

    path.write_text(insert_top_level_keys(text, payload), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="write the verdicts into the card files")
    ap.add_argument("--check", action="store_true", help="report coverage and exit non-zero if any card lacks a status")
    args = ap.parse_args(argv)

    plan, unresolved = build_plan()
    # Only a verdict that can be quoted from its own source is written. Anything else is reported
    # as needing a human, because `status` is what the whole audit chain reads.
    quotable, needs_human = [], []
    for entry in plan:
        (quotable if verbatim_in_source(entry) else needs_human).append(entry)
    plan = quotable
    all_cards = [n for n, _ in load_cards() if n not in NON_CARD_FILES]
    resolved_before = len(all_cards) - len(quotable) - len(needs_human)

    print(f"prereg files                : {len(load_cards())}")
    print(f"excluded as non-card        : {len(NON_CARD_FILES)}  ({', '.join(sorted(NON_CARD_FILES))})")
    print(f"cards already carrying a verdict: {resolved_before}")
    print(f"cards backfilled by this plan   : {len(quotable) - len(unresolved)}")
    print(f"cards with no recoverable record: {len(unresolved)}  ({', '.join(unresolved) if unresolved else 'none'})")
    print(f"cards whose label the archive does not contain verbatim: {len(needs_human)}")
    print()

    for entry in plan:
        print(f"  {entry['name']:44s} {entry['status'][:58]}")
        print(f"      from {entry['source']}")
    for entry in needs_human:
        print(f"  NO QUOTABLE VERDICT {entry['name']:26s} cited {entry['decision_ref'] or '(nothing)'} "
              f"does not contain {entry['status'][:44]!r}; left without a status so the coverage "
              f"test reports the gap instead of a fabricated verdict")

    if args.check:
        # Guard: no card may be left without a decision-bearing field. The backfilled file
        # contents on disk are what counts, so re-read rather than trusting the plan.
        missing = [name for name, doc in load_cards()
                   if name not in NON_CARD_FILES
                   and not any(doc.get(f) not in (None, "") for f in DECISION_FIELDS)]
        print()
        print(f"check: {len(missing)} of {len(all_cards)} card(s) without a decision field")
        for name in missing:
            print(f"   {name}")
        return 1 if missing else 0

    if args.apply:
        for entry in plan:
            apply_entry(entry)
        print()
        print(f"applied {len(plan)} verdict(s)")
    else:
        print()
        print("dry run; pass --apply to write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
