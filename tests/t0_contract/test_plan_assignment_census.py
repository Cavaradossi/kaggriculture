"""The routing census may only read a routing table from the entry it is describing.

`tools/plan_assignment_census.py` used to `from main import SHOP_PLANS` unconditionally and then report
"which plan each of our games fell on" as a fact about our uploaded packages. It was not: the uploaded
v9-3 byte exposes `ig_agent` with 41 inline tapes and contains no `SHOP_PLANS` at all, so every number in
`plan_assignment.json` described a package that was never played. The reading is retracted in
`docs/RESEARCH.md` 4.51; these tests are what stops the instrument from doing it again.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import plan_assignment_census as census

SHIPPED = ROOT / "src/agent/experiments/fixtures/shipped_bytes"


def test_the_repository_entry_that_does_declare_a_table_can_be_read_without_importing_it():
    table = census.routing_table(ROOT / "main.py")
    assert table, "root main.py declares SHOP_PLANS, so an empty result means the extractor is broken"
    assert all(isinstance(key, tuple) and all(isinstance(part, str) for part in key) for key in table), \
        "the keys are shop-pair tuples; a string key would silently match nothing"


def test_an_entry_with_no_routing_table_is_refused_and_the_refusal_names_the_file():
    for fixture in sorted(SHIPPED.glob("*.py")):
        assert "SHOP_PLANS" not in fixture.read_text(encoding="utf-8"), \
            "%s now carries a table, so this test is guarding the wrong byte" % fixture.name
        try:
            census.routing_table(fixture)
        except SystemExit as refusal:
            assert fixture.name in str(refusal), "a refusal that does not name the file cannot be acted on"
        else:
            raise AssertionError("%s has no SHOP_PLANS, so a plan assignment from it is fiction"
                                 % fixture.name)
