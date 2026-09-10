"""Synthetic King-versus-shelf arena: absolute W/D/L, not paired versus King."""
from tools.king_shelf_arena import (
    fingerprint_family,
    select_opponents,
    summarize_arena,
    summarize_opponent,
)
from tools.opponent_shelf import sha256_file


KING_DIGEST = "e" * 64
TSCH_DIGEST = "5" * 64
ROUTER_DIGEST = "f" * 64
SHARED_DIGEST = "a" * 64


def _row(agent_id, digest, rel, kind="file", license_status="ours"):
    return {
        "agent_id": agent_id,
        "kind": kind,
        "path": rel,
        "source_sha256": "0" * 64,
        "captured_at": "2026-09-10T00:00:00+08:00",
        "source": "unit",
        "license_status": license_status,
        "g0_pass_digest": digest,
    }


def _write_agent(root, rel, body="def agent(o, c): return {}\n"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return sha256_file(path)


def _catalog(root):
    specs = [
        ("king-buy30", KING_DIGEST, "tests/fixtures/submissions/king/main.py",
         "file", "ours"),
        ("tschinkel-router", TSCH_DIGEST,
         "tests/fixtures/submissions/tschinkel/main.py", "file", "ours"),
        ("oss-farming-score", TSCH_DIGEST,
         ".research/open_source/extracted_agents/oss-farming-score/main.py",
         "research_untracked", "UNVERIFIED"),
        ("oss-shop-router-0909", ROUTER_DIGEST,
         ".research/open_source/extracted_agents/oss-shop-router-0909/main.py",
         "research_untracked", "UNVERIFIED"),
        ("oss-clone", SHARED_DIGEST,
         ".research/open_source/extracted_agents/oss-clone/main.py",
         "research_untracked", "UNVERIFIED"),
        ("oss-clone-b", SHARED_DIGEST,
         ".research/open_source/extracted_agents/oss-clone-b/main.py",
         "research_untracked", "UNVERIFIED"),
        ("missing-row", "b" * 64,
         ".research/open_source/extracted_agents/missing-row/main.py",
         "research_untracked", "UNVERIFIED"),
    ]
    agents = []
    for agent_id, digest, rel, kind, license_status in specs:
        row = _row(agent_id, digest, rel, kind, license_status)
        if agent_id != "missing-row":
            row["source_sha256"] = _write_agent(root, rel)
        agents.append(row)
    return {"agents": agents}


def test_skips_self_and_missing(tmp_path):
    catalog = _catalog(tmp_path)
    playable, skipped = select_opponents(
        catalog, root=tmp_path, include_untracked=True)
    ids = [row["agent_id"] for row in playable]
    assert "king-buy30" not in ids
    assert "missing-row" not in ids
    assert "tschinkel-router" in ids
    assert "oss-shop-router-0909" in ids
    reasons = {row["agent_id"]: row["reason"] for row in skipped}
    assert reasons["king-buy30"] == "skip_self"
    assert reasons["missing-row"] == "missing file"


def test_fingerprint_labels_collisions(tmp_path):
    catalog = _catalog(tmp_path)
    by_id = {row["agent_id"]: row for row in catalog["agents"]}
    assert fingerprint_family(by_id["oss-farming-score"], catalog) == (
        "tschinkel-fingerprint")
    assert fingerprint_family(by_id["oss-shop-router-0909"], catalog) == (
        "distinct")
    assert fingerprint_family(by_id["oss-clone"], catalog) == "shared-fingerprint"


def test_absolute_score_is_not_paired_versus_another_king():
    opponent = {
        "agent_id": "oss-shop-router-0909",
        "license_status": "UNVERIFIED",
        "fingerprint_family": "distinct",
        "fingerprint_mates": [],
        "kind": "research_untracked",
    }
    rows = [
        {"opponent_id": "oss-shop-router-0909", "seed": 4400,
         "candidate_first": True, "our_reward": 1000.0,
         "opp_reward": 9000.0, "status": "DONE"},
        {"opponent_id": "oss-shop-router-0909", "seed": 4400,
         "candidate_first": False, "our_reward": 1100.0,
         "opp_reward": 9100.0, "status": "DONE"},
    ]
    report = summarize_opponent(opponent, rows)
    assert (report["wins"], report["draws"], report["losses"]) == (0, 0, 1)
    assert report["king_seed_score"] == 0.0
    assert report["exact_cash_ties"] == 0
    assert report["point_estimate_opponent_ahead"] is True


def test_license_review_skips_same_fingerprint_and_ours(tmp_path):
    catalog = _catalog(tmp_path)
    playable, skipped = select_opponents(
        catalog, root=tmp_path, include_untracked=True)
    rows = []
    for opponent in playable:
        loss = opponent["agent_id"] != "tschinkel-router"
        king_r, opp_r = (1000.0, 9000.0) if loss else (9000.0, 1000.0)
        for seat in (True, False):
            rows.append({
                "opponent_id": opponent["agent_id"],
                "seed": 4400,
                "candidate_first": seat,
                "our_reward": king_r,
                "opp_reward": opp_r,
                "status": "DONE",
            })
    summary = summarize_arena(playable, rows, skipped)
    review_ids = [item["opponent_id"] for item in
                  summary["license_review_candidates"]]
    assert "oss-shop-router-0909" in review_ids
    assert "oss-clone" in review_ids
    assert "oss-farming-score" not in review_ids
    assert "tschinkel-router" not in review_ids
