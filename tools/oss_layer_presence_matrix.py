"""Which mechanism layers does a candidate parent already carry, and does it actually call them?

Why this exists: CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926 may only transplant a layer that the
parent does not already carry, and a layer the parent carries but never calls is a different
opportunity from one it calls on every turn. The 2026-09-25 lesson is that judging a layer inert from
the built-in PASS opponent was wrong, so this tool reads source and reports facts, it never judges
strength. It runs with zero engine episodes.

Anchor sets come from the donor source itself: a layer's own function names, located by searching the
donor for definitions whose names carry the mechanism's own vocabulary. Our inventory labels
(_R51_WAREHOUSE_CLOSE and friends) are ours, not the donor's, so they are never used as anchors -
grep them in any captured package and you get zero hits, which would have looked like "absent
everywhere".

Reads only. Fails closed when a named source file is missing rather than reporting an absence.

Run:  python tools/oss_layer_presence_matrix.py --out <path.json>
          [--capture-root <dir with the extracted open-source packages>]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Located with:  grep -nE "^(def|class) .*(<vocabulary>)" <donor>/main.py
LAYERS = {
    "warehouse_close": {
        "inventory_label": "_R51_WAREHOUSE_CLOSE",
        "donor": "extracted_agents/ahmedberatozer__kaggriculture-v43-recovering-lost-harvests",
        "anchors": ["_r51_close_warehouse"],
    },
    "wheat_replenishment": {
        "inventory_label": "_R95_REPLENISHMENT",
        "donor": "extracted_agents/ahmedberatozer__kaggriculture-v43-recovering-lost-harvests",
        "anchors": ["_r95_replenish", "_r97_market_stock"],
    },
    "terminal_dominance_certificate": {
        "inventory_label": "PIPE7_TERMINAL_DOMINANCE_CERTIFICATE",
        "donor": "extracted_agents/nathanjacob__kaggriculture-pipe-7-wheat-microstructure",
        "anchors": ["_shadow_terminal"],
    },
    "funded_sale_timing_and_worker": {
        "inventory_label": "_V49_FUNDED_SALE_TIMING_AND_WORKER",
        "donor": "extracted_agents/ahmedberatozer__kaggriculture-v49-funded-sale-timing-and-worker",
        "anchors": ["_e346_funded", "_v219_worker", "_v233_worker"],
    },
}

# The recoverable parents this card may ride on. A parent we already treat as a frozen examiner is
# pinned by the sha256 of its entry bytes, so the matrix cannot quietly measure the wrong file.
PARENTS = {
    "v53": {"path": "extracted_agents/ahmedberatozer__kaggriculture-v53-opening-signature"},
    "pipe18": {"path": "extracted_20260922_refresh/pipe18/capture-static",
               "entry_sha256_12": "a4a563c66ea8"},
    "v45": {"path": "extracted_agents/ahmedberatozer__kaggriculture-v45-first-turn-wheat-round-trip"},
    "v50": {"path": "extracted_agents/ahmedberatozer__kaggriculture-v50-early-yarn-commit"},
    # No byte pin for this one: the hash remembered from the 2026-09-25 examiner list matches no file
    # in this checkout, so the matrix records the measured hash instead of claiming an identity.
    "melon": {"path": "extracted_agents/goodpjw2008__kaggriculture-melon-threshold-squeeze-2749"},
}


def source_of(root: Path, package: str) -> Path:
    """The package's own entry source, preferring the plain capture over a sub-capture."""
    plain = root / package / "main.py"
    if plain.is_file():
        return plain
    candidates = sorted((root / package).rglob("main.py"))
    if not candidates:
        raise FileNotFoundError("no main.py under %s" % (root / package))
    return candidates[0]


def occurrences(text: str, anchor: str) -> dict:
    """Every mention of one identifier, split into its definition and the calls that reach it."""
    pattern = re.compile(r"\b%s\b" % re.escape(anchor))
    lines = [line for line in text.splitlines() if pattern.search(line)]
    definitions = [line for line in lines if re.match(r"\s*(def|class)\s+%s\b" % re.escape(anchor), line)]
    return {"mentions": len(lines), "definitions": len(definitions), "call_sites": len(lines) - len(definitions)}


def classify(anchors: dict) -> str:
    """Carried-and-called, carried-but-never-called, partly present, or absent."""
    wired = [name for name, hit in anchors.items() if hit["definitions"] and hit["call_sites"]]
    defined_only = [name for name, hit in anchors.items() if hit["definitions"] and not hit["call_sites"]]
    mentioned = [name for name, hit in anchors.items() if hit["mentions"]]
    if wired and len(wired) == len(anchors):
        return "CARRIED_AND_CALLED"
    if wired:
        return "PARTLY_CARRIED"
    if defined_only:
        return "CARRIED_DEAD_CODE"
    if mentioned:
        return "MENTIONED_ONLY"
    return "ABSENT"


def load_sources(root: Path) -> dict:
    """Read every donor and parent entry once, checking the pinned bytes of the frozen examiners."""
    named = {label: spec["path"] for label, spec in PARENTS.items()}
    named.update({layer["donor"]: layer["donor"] for layer in LAYERS.values()})
    sources = {}
    for label, package in named.items():
        path = source_of(root, package)
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        pin = PARENTS.get(label, {}).get("entry_sha256_12")
        if pin and not digest.startswith(pin):
            raise ValueError("pinned bytes do not match %s: file %s starts %s" % (label, path, digest[:12]))
        sources[label] = {"path": str(path), "sha256": digest, "pinned_sha256_12": pin,
                          "lines": raw.count(b"\n") + 1, "text": raw.decode("utf-8", "replace")}
    return sources


def build_matrix(root: Path) -> dict:
    sources = load_sources(root)
    rows = []
    for layer_name, layer in sorted(LAYERS.items()):
        donor = layer["donor"]
        donor_anchors = {anchor: occurrences(sources[donor]["text"], anchor) for anchor in layer["anchors"]}
        row = {"layer": layer_name, "inventory_label": layer["inventory_label"], "donor": donor,
               "donor_anchors": donor_anchors, "donor_verdict": classify(donor_anchors), "parents": {}}
        for parent in sorted(PARENTS):
            if parent == donor:
                continue
            anchors = {anchor: occurrences(sources[parent]["text"], anchor) for anchor in layer["anchors"]}
            verdict = classify(anchors)
            row["parents"][parent] = {
                "verdict": verdict,
                "anchors": anchors,
                "eligible_to_transplant": verdict in ("ABSENT", "MENTIONED_ONLY"),
                "carried_but_unwired": verdict == "CARRIED_DEAD_CODE",
            }
        rows.append(row)
    return {"kind": "oss_layer_presence_matrix",
            "card": "CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "source": "python tools/oss_layer_presence_matrix.py --out <this file>",
            "engine_episodes_used": 0,
            "anchor_rule": "word-boundary identifier counts in each package's own main.py; a definition "
                           "line and a call line are counted apart, because a parent that defines a layer "
                           "and never calls it is a different opportunity from one that calls it",
            "not_measured": "strength of any layer, whether the parent's own code already achieves the "
                            "same effect under other names, and anything about the live leaderboard",
            "sources": {label: {key: value for key, value in entry.items() if key != "text"}
                        for label, entry in sorted(sources.items())},
            "rows": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--capture-root", default=str(ROOT / ".research" / "open_source"),
                        help="the extracted open-source tree; every listed path is relative to it")
    args = parser.parse_args(argv)
    root = Path(args.capture_root)
    if not root.is_dir():
        print("capture root missing, refusing to report absences: %s" % root, file=sys.stderr)
        return 1
    try:
        matrix = build_matrix(root)
    except FileNotFoundError as error:
        print("fail closed: %s" % error, file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(matrix, indent=1), encoding="utf-8")
    for row in matrix["rows"]:
        print("%-32s donor %-14s | %s" % (row["layer"], row["donor_verdict"],
              "  ".join("%s:%s%s" % (parent.split("__")[-1][:26], verdict["verdict"],
                                     "->ELIGIBLE" if verdict["eligible_to_transplant"] else
                                     ("->UNWIRED" if verdict["carried_but_unwired"] else ""))
                        for parent, verdict in sorted(row["parents"].items()))))
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
