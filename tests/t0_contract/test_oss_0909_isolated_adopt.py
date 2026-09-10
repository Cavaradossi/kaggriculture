"""Synthetic gates for isolated 0909 adopt."""
from tools.oss_0909_isolated_adopt import gate_ok, summarize_h2h, summarize_split
from tools.package import build_file_agent, inspect


def _row(kind, opponent_id, role, seed, first, our, opp, status="DONE"):
    return {
        "kind": kind,
        "opponent_id": opponent_id,
        "role": role,
        "seed": seed,
        "candidate_first": first,
        "our_reward": our,
        "opp_reward": opp,
        "status": status,
    }


def test_h2h_strictly_better_on_wins():
    rows = []
    for seed in range(4):
        for first in (True, False):
            rows.append(_row("h2h", "king-buy30", "candidate", seed, first, 10, 1))
    report = summarize_h2h(rows)
    assert report["verdict"] == "STRICTLY_BETTER"
    assert gate_ok(report)


def test_not_worse_allows_inconclusive(monkeypatch):
    report = {"required": "not_WORSE", "verdict": "INCONCLUSIVE"}
    assert gate_ok(report)
    assert not gate_ok({"required": "not_WORSE", "verdict": "WORSE"})
    assert not gate_ok({"required": "STRICTLY_BETTER", "verdict": "INCONCLUSIVE"})


def test_split_requires_all_three_gates():
    rows = []
    for seed in range(4):
        for first in (True, False):
            rows.append(_row("h2h", "king-buy30", "candidate", seed, first, 10, 1))
            rows.append(_row("field", "tschinkel-router", "candidate", seed, first, 8, 2))
            rows.append(_row("field", "tschinkel-router", "control", seed, first, 8, 2))
            rows.append(_row("field", "oss-aurax7-reactive-router", "candidate", seed, first, 9, 1))
            rows.append(_row("field", "oss-aurax7-reactive-router", "control", seed, first, 1, 9))
    lock = {
        "opponents": [
            {"agent_id": "tschinkel-router", "required": "not_WORSE"},
            {"agent_id": "oss-aurax7-reactive-router", "required": "STRICTLY_BETTER"},
        ]
    }
    summary = summarize_split(lock, rows, "train")
    assert summary["panel_passed"] is True
    assert summary["h2h"]["verdict"] == "STRICTLY_BETTER"


def test_build_file_agent_sidecars(tmp_path):
    main = tmp_path / "main.py"
    sidecar = tmp_path / "actions.json"
    main.write_text("def agent(observation, configuration):\n    return {}\n",
                    encoding="utf-8")
    sidecar.write_text("{}\n", encoding="utf-8")
    dest = tmp_path / "sub.tar.gz"
    build_file_agent(str(dest), str(main), sidecars=[str(sidecar)])
    names = inspect(str(dest))["names"]
    assert "main.py" in names
    assert "actions.json" in names
