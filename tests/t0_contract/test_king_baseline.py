"""King source identity and branch tests independent of random shop coverage."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest

from tools.package import build_file_agent, canonical_content_sha256_v3
from tools.verify_baseline_equivalence import FIXTURES, ROOT, load_namespace


@pytest.mark.parametrize("name", ["king", "tschinkel"])
def test_frozen_submission_identity(name, tmp_path):
    row = json.loads((FIXTURES / "manifest.json").read_text())["sources"][name]
    path = FIXTURES / row["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row["source_sha256"]
    archive = tmp_path / "source.tar.gz"
    build_file_agent(archive, path)
    assert canonical_content_sha256_v3(archive) == row["canonical_sha256_v3"]


@pytest.fixture
def namespaces():
    before = load_namespace(FIXTURES / "king/main.py")
    after = load_namespace(ROOT / "tests/fixtures/opponents/king-buy30-sell25/main.py")
    mapping = json.loads((ROOT / "src/agent/experiments/results/baseline_cleanup/name_map.json").read_text())["king_symbols"]
    return before, after, mapping


def call_both(namespaces, symbol, *args):
    before, after, names = namespaces
    left = before[symbol](*deepcopy(args))
    right = after[names.get(symbol, symbol)](*deepcopy(args))
    assert left == right
    return left


@pytest.mark.parametrize("shops", [[], ["YARN_STORE"], ["BAKERY", "YARN_STORE"],
                                    ["BAKERY", "PIZZA_SHOP", "YARN_STORE"], ["PET_CAFE"]])
@pytest.mark.parametrize("step", [0, 71, 72, 143, 144, 215, 216, 718])
def test_shop_phase_boundaries(namespaces, shops, step):
    call_both(namespaces, "_v4b_orig_key", step, shops)


def observation(step):
    return {"step": step, "player": 0, "day": step // 24, "hour": step % 24,
            "town": {"unlocked_shops": ["YARN_STORE"]},
            "private": {"shed": {"FERTILIZER": 12}},
            "farms": [{"money": 5000, "hires_today": 0, "hands": [], "tiles": [],
                       "unlocked_quadrants": ["NW"]},
                      {"money": 66, "farmer": [4, 3], "hands": [[0, 0]] * 5,
                       "unlocked_quadrants": ["NW"], "tiles": []}]}


def test_sheep_purchase_patch_and_adjacent_step(namespaces):
    before, after, names = namespaces
    symbol = "_rc3_future_pick_qty"
    for ns, key in ((before, symbol), (after, names[symbol])):
        ns[key] = lambda *args: 3
    action = {"market": [["BUY_ANIMAL", "SHEEP", 1]]}
    changed = call_both(namespaces, "_rc3_step241_sheep", action, observation(241), 0, 241)
    assert changed["market"] == [["BUY_ANIMAL", "SHEEP", 2]]
    assert call_both(namespaces, "_rc3_step241_sheep", action, observation(240), 0, 240) == action


@pytest.mark.parametrize("step,reserve,expected", [(385, 12, 2), (384, 12, 3), (385, 11, 3)])
def test_fertilizer_purchase_patch(namespaces, step, reserve, expected):
    obs = observation(step)
    obs["private"]["shed"]["FERTILIZER"] = reserve
    action = {"market": [["BUY_PRODUCT", "FERTILIZER", 3]]}
    assert call_both(namespaces, "_rc3_step385_fertilizer", action, obs, 0, step)["market"][0][2] == expected


def test_late_hire_lock_and_boundary(namespaces):
    before, after, names = namespaces
    assert call_both(namespaces, "_rc4_is_smartfarm_family", observation(2), 0)
    before["_RC4_SF_LOCK"][0] = after[names["_RC4_SF_LOCK"]][0] = True
    action = {"market": [["HIRE"], ["SELL", "WHEAT", 2], ["HIRE"]]}
    assert call_both(namespaces, "_rc4_hire_last", action, observation(576), 0, 576) == action
    result = call_both(namespaces, "_rc4_hire_last", action, observation(577), 0, 577)
    assert result["market"] == [["SELL", "WHEAT", 2], ["HIRE"], ["HIRE"]]


def test_terminal_and_episode_reset(namespaces):
    before, after, names = namespaces
    before["_RC4_SF_LOCK"][0] = after[names["_RC4_SF_LOCK"]][0] = True
    assert call_both(namespaces, "agent", observation(719), {})["market"] == []
    call_both(namespaces, "agent", observation(0), {})
    assert before["_RC4_SF_LOCK"][0] is False
    assert after[names["_RC4_SF_LOCK"]][0] is False
