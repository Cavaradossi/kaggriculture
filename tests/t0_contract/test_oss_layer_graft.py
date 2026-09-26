"""Contract tests for the graft builder: it must add one thing, and refuse when it cannot."""
import hashlib
from pathlib import Path

import pytest

from tools import oss_layer_graft as graft

MINI_PARENT = '''
def _r37_market_price(item, inventory):
    return 5

def _v219_fib(index):
    return 100 + index

def _adv_future(player, t):
    return [['SELL', 'WOOL', 4]]

_ADV_LOOK = 3
_ADV_PROTECT = True

def _adv_apply(obs, action):
    step = int(obs['step'])
    first = ['SELL', 'WOOL', 4]
    plan = [(step + 1, 'WOOL', 4)]
    protected=first[1] if _ADV_PROTECT and first is not None and first[0]=='SELL' else None
    plan=[(t,item,q) for t,item,q in plan if item!=protected]
    return {'plan': plan, 'protected': protected}
'''


def grafted(text=MINI_PARENT):
    return graft.build_graft(text)


def test_the_guard_is_defined_once_and_called_between_the_two_parent_lines():
    result = grafted()
    assert result.count("def _e346_funded(") == 1
    hold_back = result.index("protected=first[1]")
    decision = result.index("if protected is not None and _e346_funded(")
    filter_line = result.index("plan=[(t,item,q)")
    assert hold_back < decision < filter_line


def test_the_grafted_parent_still_runs_and_now_releases_when_the_money_clears():
    namespace = {}
    exec(compile(grafted(), "grafted_mini", "exec"), namespace)
    obs = {"step": 100, "player": 0,
           "farms": [{"hands": [], "money": 999999}],
           "market": {"inventory": {"WHEAT": 20000, "FERTILIZER": 20000}}}
    released = namespace["_adv_apply"](obs, {})
    assert released["protected"] is None and len(released["plan"]) == 1
    assert namespace["_E346_REPORT"]["released"] == 1

    broke = namespace["_adv_apply"](dict(obs, farms=[{"hands": [], "money": 0}]), {})
    assert broke["protected"] == "WOOL" and broke["plan"] == []
    assert namespace["_E346_REPORT"]["declined"] == 1


def test_a_parent_that_already_defines_the_guard_is_refused():
    with pytest.raises(ValueError, match="already defines"):
        graft.build_graft(MINI_PARENT + "\ndef _e346_funded(obs,action,look):\n    return True\n")


def test_a_parent_missing_what_the_guard_calls_names_the_missing_helper():
    without = MINI_PARENT.replace("def _v219_fib(index):\n    return 100 + index\n", "")
    with pytest.raises(ValueError, match="_v219_fib"):
        graft.build_graft(without)


def test_an_anchor_that_appears_twice_refuses_instead_of_patching_one_of_them():
    duplicated = MINI_PARENT + MINI_PARENT.replace("def _adv_apply(", "def _adv_apply_again(")
    with pytest.raises(ValueError, match="exactly once"):
        graft.build_graft(duplicated)


def test_the_report_counters_survive_a_guard_that_raises():
    exploding = MINI_PARENT.replace("def _adv_future(player, t):", "def _adv_future(player, t):\n    raise RuntimeError('no route')")
    namespace = {}
    exec(compile(grafted(exploding), "grafted_exploding", "exec"), namespace)
    obs = {"step": 100, "player": 0, "farms": [{"hands": [], "money": 5}], "market": {"inventory": {}}}
    result = namespace["_adv_apply"](obs, {})
    assert result["protected"] == "WOOL"
    assert namespace["_E346_REPORT"]["errors"] >= 1


def test_a_graft_that_defines_the_guard_but_never_calls_it_is_refused():
    appended_only = MINI_PARENT.rstrip("\n") + "\n\n" + graft.INSERTED_GUARD.lstrip("\n")
    with pytest.raises(ValueError, match="never called"):
        graft.assert_reachable(appended_only)


def test_reachability_counts_calls_and_not_the_definition_line():
    assert graft.assert_reachable(grafted()) == 1


def test_the_pinned_parent_measured_by_the_presence_matrix_grafts_and_compiles():
    """The graft is built against the same bytes the eligibility step looked at, not a remembered path."""
    matrix = Path(__file__).resolve().parents[2] / ("src/agent/experiments/results/"
                                                    "oss_base_single_layer_transplant_20260926/presence_matrix.json")
    if not matrix.is_file():
        pytest.skip("the presence matrix has not been written yet")
    import json
    record = json.loads(matrix.read_text(encoding="utf-8"))["sources"]["v53"]
    parent = Path(record["path"])
    if not parent.is_file():
        pytest.skip("the v53 capture is machine-local")
    raw = parent.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == record["sha256"]
    assert hashlib.sha256(raw).hexdigest().startswith(graft.EXPECTED_PARENT_BYTES)
    result = graft.build_graft(raw.decode("utf-8"))
    compile(result, "grafted_v53", "exec")
    assert result.count("def _e346_funded(") == 1
    assert len(result.splitlines()) > len(raw.decode("utf-8").splitlines())


def test_a_comment_using_the_word_requests_is_not_a_network_use():
    assert graft.release_scan("import json\n# Removing rejected requests unblocks the batch\n")["clean"] is True


def test_the_scan_reports_the_things_the_submission_contract_forbids():
    dirty = ("import socket\nimport os\n"
             "def agent(obs):\n"
             "    os.environ.get('X')\n"
             "    open('out', 'w')\n"
             "    return {'a': '/home/someone/file.json'}\n")
    report = graft.release_scan(dirty)
    assert report["clean"] is False
    assert "socket" in report["findings"]["network_or_dev_imports"]
    assert report["counts"]["environment_reads"] and report["counts"]["file_writes"]
    assert report["counts"]["credential_or_absolute_strings"]
