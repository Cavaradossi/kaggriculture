"""CHAMP-P0: distinct traces and fail-closed coverage. No production hook."""
import json
from pathlib import Path

from tools.championship_eval import coverage_status, load_e0, cluster_wdl
from tools.independent_opponents import wheat_glut_agent, pass_agent
from tools.championship_distill import distill_allowed


def test_e0_citation_still_pass():
    e0 = load_e0()
    assert e0["verdict"] == "E0_PASS"


def test_wheat_glut_never_mirrors_pass():
    obs = {
        "player": 0,
        "day": 0,
        "farms": [{"farmer": [4, 4], "money": 3000, "tiles": [[None] * 10 for _ in range(10)]}],
        "private": {"shed": {"WHEAT": 3}, "seeds": {}},
    }
    glut = wheat_glut_agent(obs, {})
    idle = pass_agent(obs, {})
    assert glut != idle
    assert glut["market"][0][0] == "SELL"


def test_coverage_fail_closed_on_empty_clusters():
    status = coverage_status({"non_mirror_l0": {"n_clusters": 0}}, ["non_mirror_l0"])
    assert status["status"] == "EMPTY_NOT_AUTHORITY"


def test_cluster_wdl_uses_game_margin_not_own_cash():
    rows = [
        {"seed": 1, "game_margin": 10},
        {"seed": 1, "game_margin": -4},
        {"seed": 2, "game_margin": -1},
        {"seed": 2, "game_margin": -1},
    ]
    block = cluster_wdl(rows)
    assert block["n_clusters"] == 2
    assert block["wins"] == 1
    assert block["losses"] == 1


def test_distill_refuses_without_oracle_gap():
    assert not distill_allowed(None)
    assert not distill_allowed({"oracle_gap": False, "verdict": "NO_ORACLE_GAP"})
    assert distill_allowed({"oracle_gap": True, "verdict": "STRICTLY_BETTER"})


def test_phase0_prereg_exists():
    path = Path("src/agent/experiments/prereg/championship_phase0_eval.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "af14b0f" in str(data["not_authority"]).lower() or any(
        "af14b0f" in x for x in data["not_authority"]
    )
