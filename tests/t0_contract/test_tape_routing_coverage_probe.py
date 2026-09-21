"""The routing census compares tapes it built itself, so the build and its guards are what gets pinned."""
import json
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from tools.tape_routing_coverage_probe import (build_package, load_entry_module,  # noqa: E402
                                               require_shipped_shape)

ROOT = pathlib.Path(__file__).resolve().parents[2]


def tape_rows(count):
    return [{"farmer": ["PASS"], "hands": [], "market": []} for _ in range(count)]


def synthetic_tapes(rows=719):
    return [tape_rows(rows) for _ in range(13)]


def test_a_package_without_its_tape_beside_it_is_refused(tmp_path):
    (tmp_path / "main.py").write_text("def agent(observation, configuration=None):\n    return {}\n",
                                      encoding="utf-8")
    try:
        require_shipped_shape(tmp_path / "main.py")
    except RuntimeError as error:
        assert "actions.json" in str(error)
    else:
        raise AssertionError("an entry with no tape beside it is not the shipped package")


def test_a_tape_file_that_is_not_thirteen_complete_seasons_is_refused(tmp_path):
    shutil.copy(ROOT / "main.py", tmp_path / "main.py")
    short = synthetic_tapes()
    short[3] = short[3][:700]
    (tmp_path / "actions.json").write_text(json.dumps(short), encoding="utf-8")
    try:
        require_shipped_shape(tmp_path / "main.py")
    except RuntimeError as error:
        assert "13 tapes" in str(error)
    else:
        raise AssertionError("a truncated tape must not be priced as a season")


def test_a_built_package_ships_the_substitute_in_the_slot_the_entry_reads(tmp_path):
    tapes = synthetic_tapes()
    tapes[0][0]["market"] = [["SELL", "WHEAT", 1]]
    tapes[7][0]["market"] = [["SELL", "MILK", 2]]
    substitute = [tapes[7]] + tapes[1:]
    package = build_package(ROOT / "main.py", substitute, tmp_path)
    shipped = json.loads((package.parent / "actions.json").read_text(encoding="utf-8"))
    assert len(shipped) == 13 and len(shipped[0]) == 719
    assert shipped[0][0]["market"] == [["SELL", "MILK", 2]], (
        "the census works by replacing the default slot, so that is where the substitute must land")
    assert shipped[7][0]["market"] == [["SELL", "MILK", 2]]
    assert (package.parent / "LICENSE.txt").exists()


def test_the_entry_own_table_is_the_authority_for_what_routes():
    plans = load_entry_module(ROOT / "main.py").SHOP_PLANS
    assert plans, "the routing table is read from the entry, never restated here"
    assert all("YARN_STORE" in pair for pair in plans), (
        "the census premise is that every key names YARN_STORE; if the table changes, the question "
        "changes with it")
