"""A status written back into a preregistration must stay traceable to the artifact it cites.

The 2026-09-24 bulk back-fill put a `status` into dozens of preregistration files. Most cited a results
artifact that exists and says the same thing; a minority cited nothing at all, and those were not landed.
This guard is what keeps the difference from quietly disappearing again: a card may carry a back-filled
status only while its citation still resolves and still agrees.
"""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg"


def backfilled():
    out = []
    for path in sorted(PREREG.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if "status_backfilled_at_utc" in doc:
            out.append((path, doc))
    return out


def test_there_is_something_for_this_guard_to_check():
    assert backfilled(), "no card carries a status write-back, so this guard proves nothing"


@pytest.mark.parametrize("path,doc", backfilled(),
                         ids=[path.name for path, _ in backfilled()])
def test_a_backfilled_status_names_an_artifact_that_agrees(path, doc):
    ref = doc.get("decision_ref")
    assert ref, "%s records a status without naming the artifact it came from" % path.name
    target = ROOT / ref if ref.startswith("src/") else ROOT / "src" / "agent" / "experiments" / ref
    assert target.is_file(), "%s cites %s, which no longer exists" % (path.name, ref)
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        pytest.fail("%s cites %s, which is not readable JSON any more" % (path.name, ref))
    claimed = doc["status"]
    assert claimed == data.get("status") or claimed in json.dumps(data), (
        "%s says %r but %s does not" % (path.name, claimed, ref))
