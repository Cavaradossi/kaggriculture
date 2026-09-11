"""T0 gates for CARD-0909-HIRE-FEED-TAKEOVER fixtures."""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_PATH = ROOT / "tests" / "fixtures" / "hire_feed" / "episode_107615409_step33.json"
HIRE_FEED = ROOT / "tests" / "fixtures" / "opponents" / "own-hire-feed-0909" / "main.py"
SQUEEZE = ROOT / "tests" / "fixtures" / "opponents" / "wheat-squeeze-0909" / "main.py"
PROD = ROOT / "main.py"


def _load(path, name):
    namespace = {"__file__": str(path.resolve()), "__name__": name}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


def _obs():
    return copy.deepcopy(json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))["observation"])


def test_trigger_true_on_frozen_step33():
    ns = _load(HIRE_FEED, "own_hire_feed_0909")
    obs = _obs()
    base = ns["_base_agent"](obs, None)
    assert ns["trigger_hire_feed"](obs, base) is True
    action = ns["agent"](obs, None)
    assert action["farmer"] == ["PICKUP", "WHEAT"]
    assert action["market"] == base["market"]
    assert action["hands"] == base["hands"]


def test_trigger_false_when_hands_exist_or_cows_fed_or_no_wheat():
    ns = _load(HIRE_FEED, "own_hire_feed_0909")
    base_obs = _obs()
    base_action = ns["_base_agent"](base_obs, None)

    with_hands = copy.deepcopy(base_obs)
    with_hands["farms"][0]["hands"] = [[5, 5]]
    assert ns["trigger_hire_feed"](with_hands, base_action) is False

    fed = copy.deepcopy(base_obs)
    for row in fed["farms"][0]["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("animal") == "COW":
                tile["fed_today"] = True
    assert ns["trigger_hire_feed"](fed, base_action) is False

    no_wheat = copy.deepcopy(base_obs)
    no_wheat["private"]["shed"]["WHEAT"] = 0
    no_wheat["private"]["inventories"][0] = {}
    assert ns["trigger_hire_feed"](no_wheat, base_action) is False

    busy = copy.deepcopy(base_obs)
    busy["farms"][0]["farmer"] = [0, 0]
    busy_action = copy.deepcopy(base_action)
    busy_action["farmer"] = ["PLACE", "FERTILIZER"]
    assert ns["trigger_hire_feed"](busy, busy_action) is False


def test_emergency_sequence_on_mutated_snapshot():
    ns = _load(HIRE_FEED, "own_hire_feed_0909")
    obs = _obs()
    view = ns["FarmView"](obs)
    assert ns["emergency_farmer"](view) == ["PICKUP", "WHEAT"]

    obs["private"]["inventories"][0] = {"WHEAT": 1}
    view = ns["FarmView"](obs)
    assert ns["emergency_farmer"](view) == ["FEED"]

    obs["farms"][0]["tiles"][4][4]["fed_today"] = True
    obs["private"]["inventories"][0] = {}
    obs["private"]["shed"]["WHEAT"] = 1
    view = ns["FarmView"](obs)
    assert ns["emergency_farmer"](view) == ["PICKUP", "WHEAT"]

    obs["private"]["inventories"][0] = {"WHEAT": 1}
    view = ns["FarmView"](obs)
    assert ns["emergency_farmer"](view) == ["NORTH"]

    obs["farms"][0]["farmer"] = [4, 3]
    view = ns["FarmView"](obs)
    assert ns["emergency_farmer"](view) == ["FEED"]


def test_wheat_squeeze_changes_only_opening_wheat_packet():
    prod = _load(PROD, "prod_0909")
    squeeze = _load(SQUEEZE, "wheat_squeeze_0909")
    markets = {}
    for step in (0, 1, 2):
        obs = _obs()
        obs["step"] = step
        prod["_POLICY"] = None
        squeeze["_NS"]["_POLICY"] = None
        ours = prod["agent"](obs, None)
        theirs = squeeze["agent"](obs, None)
        markets[step] = (ours.get("market"), theirs.get("market"))
        assert ours["farmer"] == theirs["farmer"]
        assert ours["hands"] == theirs["hands"]
    assert markets[0][0] != markets[0][1]
    assert markets[0][1] == [
        ["BUY_PRODUCT", "WHEAT", 13],
        ["BUY_PRODUCT", "WHEAT", 30],
        ["SELL", "WHEAT", 30],
    ]
    assert markets[1][0] == markets[1][1]
    assert markets[2][0] == markets[2][1]


def test_wrappers_do_not_copy_overlay_source():
    hire_text = HIRE_FEED.read_text(encoding="utf-8")
    squeeze_text = SQUEEZE.read_text(encoding="utf-8")
    assert "exec" in hire_text
    assert "SHOP_PLANS" not in hire_text
    assert "not a vasujain7" in squeeze_text.lower()
    assert "UNVERIFIED" in squeeze_text
    assert len(squeeze_text) < 4000
    assert "%%writefile" not in squeeze_text
    sidecar = ROOT / "tests" / "fixtures" / "opponents" / "wheat-squeeze-0909" / "actions.json"
    assert sidecar.exists() is False


def test_gate_ok_matches_oss_adopt():
    from tools.hire_feed_panel import gate_ok

    assert gate_ok({"required": "not_WORSE", "verdict": "INCONCLUSIVE"})
    assert not gate_ok({"required": "not_WORSE", "verdict": "WORSE"})
    assert not gate_ok({"required": "STRICTLY_BETTER", "verdict": "INCONCLUSIVE"})
    assert gate_ok({"required": "STRICTLY_BETTER", "verdict": "STRICTLY_BETTER"})
