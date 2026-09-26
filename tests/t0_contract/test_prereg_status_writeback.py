"""A status written back into a preregistration must stay traceable to the verdict its citation records.

The 2026-09-24 bulk back-fill stamped a `status` plus a `decision_ref` into 47 preregistration files.
Most cite a results artifact that really says the same thing; some cite an archive entry that records a
*different* verdict, and a few cite nothing. Only the traceable ones were landed, and this guard is what
keeps the rest from being added later without evidence.

The citation is not always JSON: several cards were archived into `docs/history/*.md` before the registry
existed, and some artifacts keep their verdict in a nested field (`decision.verdict`) rather than a
top-level `status`. Entry labels are matched by shape, not by a Chinese literal, because those bytes do
not survive a shell heredoc on this platform.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg"

ENTRY = re.compile(r"<!-- BEGIN ORIGINAL eh-\d+ -->.*?<!-- END ORIGINAL eh-\d+ -->", re.S)


def backfilled():
    out = []
    for path in sorted(PREREG.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        if "status_backfilled_at_utc" in doc:
            out.append((path, doc))
    return out


def string_values(node, path=""):
    """Every string in a nested document, with the field path that holds it."""
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, str):
                yield "%s.%s" % (path, key), value
            else:
                for pair in string_values(value, "%s.%s" % (path, key)):
                    yield pair
    elif isinstance(node, list):
        for index, value in enumerate(node):
            for pair in string_values(value, "%s[%d]" % (path, index)):
                yield pair


def archive_entries(body, stem):
    """The archive blocks that carry this card in their own evidence line, not a passing mention."""
    hyphen = stem.replace("_", "-")
    return [entry for entry in ENTRY.findall(body)
            if "prereg/%s.json" % stem in entry or "prereg/%s.json" % hyphen in entry]


def cites_a_json_artifact(doc):
    return not str(doc.get("decision_ref", "")).endswith(".md")


def resolve_citation(ref):
    """A citation is either repo-root-relative or relative to the experiments directory.

    The first form is what the older cards use (`docs/history/foundation.md`,
    `replay_catalog/references/<artifact>.json`), the second is what this year's cards write. Trying the
    repo root first means a moved artifact reads as missing rather than silently resolving somewhere else.
    """
    direct = ROOT / ref
    if direct.is_file():
        return direct
    return ROOT / "src" / "agent" / "experiments" / ref


def test_there_is_something_for_this_guard_to_check():
    assert backfilled(), "no card carries a status write-back, so this guard proves nothing"


def test_both_citation_forms_resolve():
    """The known answer: one card cites the archive, one cites a nested verdict in a reference file."""
    docs = [doc for _, doc in backfilled() if str(doc.get("decision_ref", "")).startswith("docs/")]
    refs = [doc for _, doc in backfilled()
            if str(doc.get("decision_ref", "")).startswith("replay_catalog/")]
    assert docs and refs, "no card exercises a repo-root-relative citation, so this rule is unchecked"
    for doc in (docs[0], refs[0]):
        assert resolve_citation(doc["decision_ref"]).is_file(), doc["decision_ref"]


@pytest.mark.parametrize("path,doc", backfilled(), ids=[p.name for p, _ in backfilled()])
def test_a_backfilled_status_matches_the_verdict_its_citation_records(path, doc):
    ref = doc.get("decision_ref")
    claimed = doc["status"]
    assert ref, "%s records a status without naming the artifact it came from" % path.name
    target = resolve_citation(ref)
    assert target.is_file(), "%s cites %s, which no longer exists" % (path.name, ref)
    body = target.read_text(encoding="utf-8")
    if ref.endswith(".md"):
        entries = archive_entries(body, path.stem)
        assert entries, "%s cites %s, which holds no entry naming that card" % (path.name, ref)
        assert any(claimed in entry for entry in entries), (
            "%s says %r, but its archived entry records a different verdict" % (path.name, claimed))
        return
    try:
        artifact = json.loads(body)
    except json.JSONDecodeError:
        pytest.fail("%s cites %s, which is not readable JSON any more" % (path.name, ref))
    values = {value for _, value in string_values(artifact)}
    assert claimed == artifact.get("status") or claimed in values, (
        "%s says %r but %s records %s" % (path.name, claimed, ref,
                                          sorted(v for v in values if v.isupper())[:4]))
