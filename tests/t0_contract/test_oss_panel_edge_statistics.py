"""The panel gate has to be computed, not narrated.

These cases pin the two-part test (|median| over the resolution floor AND over twice the standard
error), the mirror-seat cluster rule inherited from the ladder, and the provenance fields the
external-evidence record must carry to be citable at all.
"""
import json
from pathlib import Path

from tools.audit_open_source import assert_external_evidence
from tools.oss_panel_edge_statistics import edge_table, parse_band, subject_tally

BAND = parse_band("260906200-260906201")


def rows(seed, winner, loser, margin):
    """One pair played on both mirrored seats, in the shape the ladder cache stores it.

    ``cash`` is seat-ordered, so the mirrored row swaps the two entries; that is the rule
    ``oss_ladder.cluster_margins`` exists so that card drivers do not re-derive it.
    """
    return [
        {"seed": seed, "left": winner, "right": loser, "seat": 0,
         "cash": [100000 + margin, 100000], "bad": False, "error": None},
        {"seed": seed, "left": winner, "right": loser, "seat": 1,
         "cash": [100000, 100000 + margin], "bad": False, "error": None},
    ]


def table_for(margins):
    played = []
    for seed, margin in sorted(margins.items()):
        played += rows(seed, "strong", "weak", margin)
    return edge_table(played, BAND)


def test_an_edge_needs_both_the_floor_and_twice_the_standard_error():
    steady = table_for({260906200: 600, 260906201: 620})
    assert len(steady) == 1
    assert steady[0]["clusters"] == 2
    assert steady[0]["winner"] == "strong"
    assert steady[0]["resolves_at_floor"] is True

    scattered = table_for({260906200: 4000, 260906201: -2000})
    assert scattered[0]["median_margin_left_minus_right"] == 1000.0
    assert scattered[0]["cluster_sd"] > 0
    assert 2 * scattered[0]["standard_error"] > 1000.0
    assert scattered[0]["resolves_at_floor"] is False
    assert scattered[0]["winner"] is None
    assert scattered[0]["verdict"] == "UNDIFFERENTIATED_BY_THIS_PANEL"

    under_floor = table_for({260906200: 200, 260906201: 240})
    assert under_floor[0]["winner"] is None


def test_a_seat_mirror_pair_counts_as_one_cluster_not_two():
    mirrored = table_for({260906200: 900})
    assert mirrored[0]["games"] == 2
    assert mirrored[0]["clusters"] == 1
    assert mirrored[0]["verdict"] == "TOO_FEW_CLUSTERS_TO_JUDGE"


def test_a_cycle_needs_all_three_edges_decided_and_is_reported_once():
    from tools.oss_panel_edge_statistics import find_cycles

    def edge(winner, loser):
        return {"identity": sorted([winner, loser]), "winner": winner}

    undecided = {"identity": ["melon", "v53"], "winner": None}
    triangle = find_cycles([edge("v53", "melon"), edge("melon", "pipe18"),
                            edge("pipe18", "v53"), undecided])
    assert len(triangle) == 1
    assert set(triangle[0]["objects"]) == {"v53", "melon", "pipe18"}
    assert {e["winner"] for e in triangle[0]["edges"]} == {"v53", "melon", "pipe18"}

    # One undifferentiated edge breaks the cycle: it is not reported as a ranking either way.
    broken = find_cycles([edge("v53", "melon"), undecided, edge("pipe18", "v53")])
    assert broken == []
    assert find_cycles([edge("a", "b"), edge("b", "c"), edge("c", "a"),
                        edge("x", "y"), edge("y", "x")]) == find_cycles(
        [edge("a", "b"), edge("b", "c"), edge("c", "a")])

    # A node on the cycle may beat other objects too. Real shape of band 260927020-260927027:
    # melon beat twelve objects, so a detector that keeps one loser per winner lost the
    # melon->this-2965 edge and reported "cycles: 0" for a panel that is cyclic.
    crowded = [edge("melon", "this2965"), edge("this2965", "shepherds"),
               edge("shepherds", "melon")]
    for extra in ("v45", "v53", "v57", "pipe18", "population"):
        crowded.append(edge("melon", extra))
        crowded.append(edge("this2965", extra))
    assert len(crowded) == 13
    found = find_cycles(crowded)
    assert len(found) == 1, found
    assert set(found[0]["objects"]) == {"melon", "this2965", "shepherds"}
    assert find_cycles([edge("a", "b"), edge("b", "c"), edge("c", "a"), edge("a", "d"),
                        edge("d", "b")]) == [{"objects": ["a", "b", "c"], "edges": [
        {"winner": "a", "loses_to": "b"}, {"winner": "b", "loses_to": "c"},
        {"winner": "c", "loses_to": "a"}]}]


def test_subject_tally_separates_wins_from_edges_the_panel_cannot_resolve():
    played = rows(260906200, "a", "b", 1000) + rows(260906201, "a", "b", 1200)
    played += rows(260906200, "c", "b", 8500) + rows(260906201, "c", "b", 8520)
    table = edge_table(played, BAND)
    tally = subject_tally(table, ["a", "b", "c"])
    assert tally["a"] == {
        "edges": 1, "wins": 1, "losses": 0, "undifferentiated": 0,
        "wins_against": ["b"], "loses_against": [],
        "wins_every_edge_it_resolved": True,
        "wins_every_edge_including_undifferentiated": True}
    assert tally["c"]["wins"] == 1 and tally["c"]["loses_against"] == []
    assert tally["b"] == {
        "edges": 2, "wins": 0, "losses": 2, "undifferentiated": 0,
        "wins_against": [], "loses_against": ["a", "c"],
        "wins_every_edge_it_resolved": False,
        "wins_every_edge_including_undifferentiated": False}


def test_reference_record_carries_the_provenance_the_catalog_gate_demands(tmp_path):
    reference = {
        "kind": "oss_arrivals_panel_evidence",
        "captured_at": "2026-09-26T11:00:00+00:00",
        "source": "python tools/oss_panel_edge_statistics.py --band 260906110-260906117",
        "edges": [],
    }
    path = tmp_path / "oss-arrivals-test.json"
    path.write_text(json.dumps(reference), encoding="utf-8")
    assert assert_external_evidence(reference, path)["captured_at"] == "2026-09-26T11:00:00+00:00"

    del reference["captured_at"]
    try:
        assert_external_evidence(reference, path)
    except ValueError as exc:
        assert "captured_at" in str(exc)
    else:
        raise AssertionError("an evidence record without a capture time must not be citable")


def test_the_committed_arrivals_record_is_readable():
    path = Path("replay_catalog/references/oss-arrivals-2026-09-26b.json")
    if not path.is_file():
        return
    document = assert_external_evidence(json.loads(path.read_text(encoding="utf-8")), path)
    evidence = json.loads(Path(document["evidence"]).read_text(encoding="utf-8"))
    assert document["panel"]["games"] == sum(e["games"] for e in evidence["table"])
    assert document["panel"]["illegal_rows"] == sum(e["illegal_rows"] for e in evidence["table"])
    assert document["edges"] and all("winner" in e for e in document["edges"])
