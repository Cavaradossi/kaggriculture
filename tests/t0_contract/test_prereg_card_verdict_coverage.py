"""Every prereg card must carry a machine-readable verdict.

Why this guard exists
---------------------
An audit of this directory once reported 47 files with no conclusion, which was read as
"30% of experiments failed to produce a decision". Re-deriving the evidence showed the
opposite: every one of them had a conclusion — 46 cards, all recoverable. The verdict was
simply never written back into the card, so a machine query returned nothing.

The audit also under-reported its own blind spot: conclusions live in five storage forms
(`results/<card>.json`, `results/<card>/decision.json`, a renamed `results/<dir>/`, a
`replay_catalog/references/` evidence record, and `docs/history/*.md`), and it only knew
the first. `sch005_pickup_budget` had no result file at all and was reported as having no
conclusion because of that.

The failure is cheap to prevent and expensive to diagnose later, so it is asserted here
rather than checked by hand. When this test fails, run:

    python tools/card_verdict_backfill.py            # show what would be written
    python tools/card_verdict_backfill.py --apply    # write it

and then review the diff; the tool never invents a verdict, and marks a card with no
recoverable evidence as `UNRESOLVED_NO_RECORD` so the gap is visible instead of absent.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg"

# Registries and control bindings that live in the card directory but are not cards.
# Kept explicit so the coverage denominator stays honest and the exclusion set cannot
# silently grow.
NON_CARD_FILES = {
    "seed_registry",
    "CONTROL_BINDING_option_consumer_v1_q51",
}

DECISION_FIELDS = (
    "status",
    "decision",
    "verdict",
    "outcome",
    "final_disposition",
    "implementation_status",
)


def card_files():
    return sorted(p for p in PREREG.glob("*.json") if p.stem not in NON_CARD_FILES)


def test_prereg_directory_is_not_empty_and_exclusions_stay_small():
    files = card_files()
    assert len(files) >= 100, "prereg directory looks unreadable, not fixed"
    everything = {p.stem for p in PREREG.glob("*.json")}
    assert NON_CARD_FILES <= everything, "exclusion list names a file that does not exist"


def test_every_prereg_card_declares_a_verdict():
    missing = []
    for path in card_files():
        doc = json.loads(path.read_text(encoding="utf-8"))
        if not any(doc.get(f) not in (None, "") for f in DECISION_FIELDS):
            missing.append(path.stem)
    assert not missing, (
        f"{len(missing)} prereg card(s) carry no decision-bearing field: {missing}. "
        "Run `python tools/card_verdict_backfill.py --apply` and review the diff."
    )


def test_backfilled_cards_record_where_the_verdict_came_from():
    """A backfilled verdict must name its evidence.

    This is what separates "recovered a recorded conclusion" from "invented one": every
    card this repository backfilled carries `status_backfilled_from` pointing at the
    result file or archive section it was read from.
    """
    backfilled = []
    for path in card_files():
        doc = json.loads(path.read_text(encoding="utf-8"))
        if "status_backfilled_from" not in doc:
            continue
        source = doc["status_backfilled_from"]
        assert source, f"{path.stem} backfilled with an empty source"
        assert doc.get("status_backfilled_at_utc"), f"{path.stem} backfilled with no timestamp"
        backfilled.append(path.stem)
    # The backfill has happened; if this drops to zero the guard above is the only one left.
    assert len(backfilled) >= 40, f"expected the backfilled set to persist, found {len(backfilled)}"
