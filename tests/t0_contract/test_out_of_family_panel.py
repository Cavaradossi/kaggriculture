"""Synthetic paired panel: buy-32/hold-5 versus production buy-30."""
from datetime import datetime, timezone

from tools.out_of_family_panel import (
    calendar_decision,
    lock_panel,
    mark_seeds_consumed,
    paired_cluster_value,
    paired_games_from_outcomes,
    panel_passed,
    panel_verdict,
    select_second_opponent,
    side_report,
    summarize_opponent,
)
from tools.winrate_gate import seed_cluster_summary


KING_DIGEST = "e" * 64
TSCH_DIGEST = "5" * 64
BUY32_DIGEST = "a" * 64
BUY16_DIGEST = "b" * 64
ROUTER_DIGEST = "f" * 64
SEVEN_DIGEST = "6" * 64


def _row(agent_id, digest, rel, kind="file"):
    return {
        "agent_id": agent_id,
        "kind": kind,
        "path": rel,
        "source_sha256": "0" * 64,
        "captured_at": "2026-09-10T00:00:00+08:00",
        "source": "unit",
        "license_status": "ours",
        "g0_pass_digest": digest,
    }


def _write_agent(root, rel, digest_note="agent"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("def agent(o, c): return %r\n" % digest_note, encoding="utf-8")
    from tools.opponent_shelf import sha256_file
    return sha256_file(path)


def _catalog(root, include_0909=True, include_seven=True, collide_0909=False):
    files = {
        "king-buy30": "tests/fixtures/submissions/king/main.py",
        "tschinkel-router": "tests/fixtures/submissions/tschinkel/main.py",
        "q32-buy32-hold5": "tests/fixtures/opponents/q32-buy32-hold5/main.py",
        "buy16-hold0": "tests/fixtures/opponents/buy16-hold0/main.py",
        "oss-shop-router-0909": ".research/open_source/extracted_agents/oss-shop-router-0909/main.py",
        "oss-seven-turn-rescue": ".research/open_source/extracted_agents/oss-seven-turn-rescue/main.py",
    }
    (root / "main.py").write_text("def agent(o, c): return {}\n", encoding="utf-8")
    agents = []
    specs = [
        ("king-buy30", KING_DIGEST, files["king-buy30"], "file"),
        ("tschinkel-router", TSCH_DIGEST, files["tschinkel-router"], "file"),
        ("q32-buy32-hold5", BUY32_DIGEST, files["q32-buy32-hold5"], "file"),
        ("buy16-hold0", BUY16_DIGEST, files["buy16-hold0"], "file"),
    ]
    if include_0909:
        digest = TSCH_DIGEST if collide_0909 else ROUTER_DIGEST
        specs.append((
            "oss-shop-router-0909", digest, files["oss-shop-router-0909"],
            "research_untracked",
        ))
    if include_seven:
        specs.append((
            "oss-seven-turn-rescue", SEVEN_DIGEST, files["oss-seven-turn-rescue"],
            "research_untracked",
        ))
    for agent_id, digest, rel, kind in specs:
        digest_hash = _write_agent(root, rel, agent_id)
        row = _row(agent_id, digest, rel, kind)
        row["source_sha256"] = digest_hash
        agents.append(row)
    return {"agents": agents}


def test_paired_cluster_compares_candidate_to_control_not_absolute_wr():
    assert paired_cluster_value(0.75, 0.25) == 1.0
    assert paired_cluster_value(0.25, 0.75) == 0.0
    assert paired_cluster_value(0.5, 0.5) == 0.5


def test_candidate_all_wins_control_half_is_strictly_better():
    seeds = list(range(8))
    cand = []
    ctrl = []
    for seed in seeds:
        cand.extend([
            {"opponent_id": "tschinkel-router", "role": "candidate", "seed": seed,
             "candidate_first": True, "our_reward": 200.0, "opp_reward": 100.0,
             "status": "DONE"},
            {"opponent_id": "tschinkel-router", "role": "candidate", "seed": seed,
             "candidate_first": False, "our_reward": 200.0, "opp_reward": 100.0,
             "status": "DONE"},
        ])
        ctrl.extend([
            {"opponent_id": "tschinkel-router", "role": "control", "seed": seed,
             "candidate_first": True, "our_reward": 110.0, "opp_reward": 100.0,
             "status": "DONE"},
            {"opponent_id": "tschinkel-router", "role": "control", "seed": seed,
             "candidate_first": False, "our_reward": 90.0, "opp_reward": 100.0,
             "status": "DONE"},
        ])
    report = summarize_opponent("tschinkel-router", cand + ctrl)
    assert report["candidate_vs_opponent"]["paired_score"] == 1.0
    assert report["control_vs_opponent"]["paired_score"] == 0.5
    assert report["verdict"] == "STRICTLY_BETTER"
    assert report["paired"]["paired_score"] == 1.0


def test_tied_seed_outcomes_are_not_strictly_better():
    seeds = list(range(8))
    rows = []
    for role in ("candidate", "control"):
        for seed in seeds:
            for candidate_first in (True, False):
                rows.append({
                    "opponent_id": "tschinkel-router",
                    "role": role,
                    "seed": seed,
                    "candidate_first": candidate_first,
                    "our_reward": 150.0,
                    "opp_reward": 100.0,
                    "status": "DONE",
                })
    report = summarize_opponent("tschinkel-router", rows)
    assert report["verdict"] == "INCONCLUSIVE"
    assert report["paired"]["paired_score"] == 0.5
    assert not panel_passed([report])


def test_one_inconclusive_opponent_fails_the_panel():
    better = {
        "verdict": "STRICTLY_BETTER",
        "paired": {"paired_score": 0.8, "ci_low": 0.55, "ci_high": 0.95},
    }
    tied = {
        "verdict": "INCONCLUSIVE",
        "paired": {"paired_score": 0.5, "ci_low": 0.2, "ci_high": 0.8},
    }
    assert panel_verdict([better, tied]) == "INCONCLUSIVE"
    assert not panel_passed([better, tied])


def test_second_opponent_skips_tschinkel_digest_collision(tmp_path):
    catalog = _catalog(tmp_path, include_0909=True, collide_0909=True)
    row, reasons = select_second_opponent(catalog, root=tmp_path)
    assert row["agent_id"] == "oss-seven-turn-rescue"
    assert any("collides" in item for item in reasons)


def test_lock_blocked_when_second_files_missing(tmp_path):
    catalog = _catalog(tmp_path, include_0909=False, include_seven=False)
    document = lock_panel(catalog, root=tmp_path, consume_seeds=False)
    assert document["status"] == "BLOCKED"
    assert document["opponents"] == []
    assert document["seeds_consumed"] is False


def test_lock_prefers_shop_router_when_digest_distinct(tmp_path):
    catalog = _catalog(tmp_path, include_0909=True, include_seven=True)
    document = lock_panel(catalog, root=tmp_path, consume_seeds=False)
    assert document["status"] == "LOCKED"
    ids = [row["agent_id"] for row in document["opponents"]]
    assert ids == ["tschinkel-router", "oss-shop-router-0909"]
    assert document["opponents"][0]["g0_pass_digest"] != document["opponents"][1]["g0_pass_digest"]


def test_calendar_window():
    assert calendar_decision(False) == "DECIDED_REJECT"
    before = datetime(2026, 9, 23, 23, 59, 0, tzinfo=timezone.utc)
    after = datetime(2026, 9, 24, 0, 0, 0, tzinfo=timezone.utc)
    assert calendar_decision(True, now=before) == "ELIGIBLE_FOR_UPLOAD_CONSIDERATION"
    assert calendar_decision(True, now=after) == "ELIGIBLE_TOO_LATE"


def test_mark_seeds_consumed_appends_block(tmp_path):
    registry = {
        "do_not_reuse": ["3982-4205"],
        "consumed_allocations": {},
        "reserved_future_blocks": {"reservation_status": "base"},
    }
    path = tmp_path / "seed_registry.json"
    path.write_text(__import__("json").dumps(registry), encoding="utf-8")
    updated = mark_seeds_consumed(path)
    assert "4206-4397" in updated["do_not_reuse"]
    assert updated["consumed_allocations"]["buy32_hold5_out_of_family_panel"]["status"] == (
        "PANEL_LOCKED_SEEDS_RESERVED"
    )


def test_paired_games_encode_comparison_for_wilson():
    candidate_rows = [
        {"cluster": 0, "outcome": 1.0},
        {"cluster": 1, "outcome": 0.5},
        {"cluster": 2, "outcome": 0.0},
    ]
    control_rows = [
        {"cluster": 0, "outcome": 0.5},
        {"cluster": 1, "outcome": 0.5},
        {"cluster": 2, "outcome": 1.0},
    ]
    games = paired_games_from_outcomes(candidate_rows, control_rows)
    summary = seed_cluster_summary(games)
    assert summary["n"] == 3
    assert (summary["wins"], summary["draws"], summary["losses"]) == (1, 1, 1)
    assert summary["paired_score"] == 0.5


def test_paired_draw_is_same_seed_score_not_cash_tie():
    """Both roles lose both seats: paired draw, even when cash never ties."""
    candidate = [
        {"seed": 1, "our_reward": 1000.0, "opp_reward": 9000.0, "status": "DONE"},
        {"seed": 1, "our_reward": 1100.0, "opp_reward": 9100.0, "status": "DONE"},
    ]
    control = [
        {"seed": 1, "our_reward": 2000.0, "opp_reward": 8000.0, "status": "DONE"},
        {"seed": 1, "our_reward": 2100.0, "opp_reward": 8100.0, "status": "DONE"},
    ]
    cand = side_report(candidate)
    ctrl = side_report(control)
    assert (cand["wins"], cand["draws"], cand["losses"]) == (0, 0, 1)
    assert (ctrl["wins"], ctrl["draws"], ctrl["losses"]) == (0, 0, 1)
    summary = seed_cluster_summary(
        paired_games_from_outcomes(cand["rows"], ctrl["rows"]))
    assert (summary["wins"], summary["draws"], summary["losses"]) == (0, 1, 0)
    assert summary["paired_score"] == 0.5


def test_side_report_does_not_use_margin_sum_for_score():
    rows = [
        {"seed": 0, "our_reward": 200.0, "opp_reward": 100.0, "status": "DONE"},
        {"seed": 0, "our_reward": 90.0, "opp_reward": 100.0, "status": "DONE"},
    ]
    report = side_report(rows)
    assert report["paired_score"] == 0.5
    assert report["rows"][0]["margin_sum"] == 90.0
