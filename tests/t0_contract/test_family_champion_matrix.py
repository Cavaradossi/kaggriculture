"""Family-champion matrix: skip missing extracts, collisions, no promotion."""
from tools.family_champion_matrix import (
    CONTROL_DIGEST,
    classify_point,
    planned_pairs,
    select_agents,
    summarize_matrix,
    summarize_pair,
)
from tools.opponent_shelf import sha256_file


def _row(agent_id, digest, rel, kind="file", license_status="ours"):
    return {
        "agent_id": agent_id,
        "kind": kind,
        "path": rel,
        "source_sha256": "0" * 64,
        "captured_at": "2026-09-11T00:00:00+00:00",
        "source": "unit",
        "license_status": license_status,
        "g0_pass_digest": digest,
    }


def _write_agent(root, rel, body="def agent(o, c): return {}\n"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return sha256_file(path)


def _prereg():
    return {
        "family_reps": {
            "tape_shoprouter_13": "oss-guru-economic-policy",
            "tschinkel": "tschinkel-router",
            "shopforge": "oss-aurax7-reactive-router",
            "control_seat_only": "production-0909",
        }
    }


def _catalog(root, include_aurax=True, include_guru=True):
    (root / "main.py").write_text("def agent(o, c): return {}\n", encoding="utf-8")
    specs = [
        ("tschinkel-router", "5" * 64,
         "tests/fixtures/submissions/tschinkel/main.py", "file", "ours"),
    ]
    if include_guru:
        specs.append((
            "oss-guru-economic-policy", "d" * 64,
            ".research/open_source/extracted_agents/oss-guru-economic-policy/main.py",
            "research_untracked", "UNVERIFIED",
        ))
    if include_aurax:
        specs.append((
            "oss-aurax7-reactive-router", "a" * 64,
            ".research/open_source/extracted_agents/oss-aurax7-reactive-router/main.py",
            "research_untracked", "UNVERIFIED",
        ))
    agents = []
    for agent_id, digest, rel, kind, license_status in specs:
        row = _row(agent_id, digest, rel, kind, license_status)
        row["source_sha256"] = _write_agent(root, rel)
        agents.append(row)
    return {"agents": agents}


def test_skips_missing_aurax7_and_still_plans_other_pairs(tmp_path):
    catalog = _catalog(tmp_path, include_aurax=False)
    catalog["agents"].append(_row(
        "oss-aurax7-reactive-router", "a" * 64,
        ".research/open_source/extracted_agents/oss-aurax7-reactive-router/main.py",
        "research_untracked", "UNVERIFIED",
    ))
    playable, skipped = select_agents(
        catalog, prereg=_prereg(), root=tmp_path)
    ids = [row["agent_id"] for row in playable]
    assert "oss-guru-economic-policy" in ids
    assert "tschinkel-router" in ids
    assert "production-0909" in ids
    assert "oss-aurax7-reactive-router" not in ids
    reasons = {row["agent_id"]: row["reason"] for row in skipped}
    assert reasons["oss-aurax7-reactive-router"] == "missing file"
    pairs = planned_pairs(playable)
    displays = [pair["display"] for pair in pairs]
    assert any("aurax7" in display for display in displays) is False
    assert len(pairs) == 3


def test_same_fingerprint_is_a_collision_not_an_extra_family(tmp_path):
    catalog = _catalog(tmp_path)
    for row in catalog["agents"]:
        if row["agent_id"] == "oss-aurax7-reactive-router":
            row["g0_pass_digest"] = "d" * 64
    playable, skipped = select_agents(
        catalog, prereg=_prereg(), root=tmp_path)
    ids = [row["agent_id"] for row in playable]
    assert "oss-guru-economic-policy" in ids
    assert "oss-aurax7-reactive-router" not in ids
    reasons = {row["agent_id"]: row["reason"] for row in skipped}
    assert reasons["oss-aurax7-reactive-router"] == "same_fingerprint_collision"


def test_point_estimate_is_not_strictly_better():
    assert classify_point(1.0, 8, 0) == "still_ahead"
    assert classify_point(0.0, 0, 8) == "collapse"
    assert classify_point(0.5, 4, 4) == "split"
    pair = {
        "pair_id": "oss-guru-economic-policy|tschinkel-router",
        "display": "oss-guru-economic-policy vs tschinkel-router",
        "agent_a": {"agent_id": "oss-guru-economic-policy"},
        "agent_b": {"agent_id": "tschinkel-router"},
    }
    rows = []
    for seed in range(8):
        for first in (True, False):
            rows.append({
                "pair_id": pair["pair_id"],
                "seed": 4844 + seed,
                "a_first": first,
                "a_reward": 10.0,
                "b_reward": 1.0,
                "status": "DONE",
            })
    report = summarize_pair(pair, rows)
    assert (report["a_wins"], report["a_draws"], report["a_losses"]) == (8, 0, 0)
    assert report["point_estimate"] == "still_ahead"
    summary = summarize_matrix([pair], rows, [], [
        {"agent_id": "oss-guru-economic-policy"},
        {"agent_id": "tschinkel-router"},
    ])
    assert summary["promotion"] == "forbidden"
    assert summary["upload"] == "forbidden"
    assert summary["guru_vs"]["tschinkel-router"]["point_estimate"] == "still_ahead"


def test_extra_cash_on_a_loss_is_not_a_win():
    pair = {
        "pair_id": "oss-guru-economic-policy|production-0909",
        "display": "oss-guru-economic-policy vs production-0909",
        "agent_a": {"agent_id": "oss-guru-economic-policy"},
        "agent_b": {"agent_id": "production-0909"},
    }
    rows = [
        {
            "pair_id": pair["pair_id"], "seed": 4844, "a_first": True,
            "a_reward": 100.0, "b_reward": 200.0, "status": "DONE",
        },
        {
            "pair_id": pair["pair_id"], "seed": 4844, "a_first": False,
            "a_reward": 150.0, "b_reward": 180.0, "status": "DONE",
        },
    ]
    report = summarize_pair(pair, rows)
    assert report["a_wins"] == 0
    assert report["a_losses"] == 1
    assert report["point_estimate"] == "collapse"
    assert report["median_margin_a_minus_b"] < 0
    assert CONTROL_DIGEST
