from itertools import combinations
from pathlib import Path

from tools.oss_arena import (
    CROSS_SEEDS,
    DEFAULT_WORKERS,
    WRAP_SEEDS,
    planned_cross_jobs,
    planned_wrap_jobs,
    remaining_jobs,
)
from tools.oss_kernel_scan import LIST_CMD
from tools.oss_lineage import ALLOWED_EDGES, FAMILY13, FAMILY14

ROOT = Path(__file__).resolve().parents[2]


def test_wrap_seeds_and_default_workers():
    assert WRAP_SEEDS == list(range(4868, 4884))
    assert CROSS_SEEDS == list(range(4884, 4892))
    assert DEFAULT_WORKERS == 16
    assert WRAP_SEEDS[0] > 4867


def test_wrap_jobs_are_digest_pairs_not_0911_or_tschinkel():
    pool = [
        {"arena_id": "production_0909", "path": "a.py"},
        {"arena_id": "guru_economic", "path": "b.py"},
        {"arena_id": "market_smart", "path": "c.py"},
    ]
    jobs = planned_wrap_jobs(pool, seeds=[4868])
    names = {job["player_a"] for job in jobs} | {job["player_b"] for job in jobs}
    assert "shop_router_0911_simple" not in names
    assert "tschinkel" not in names
    expected = {(left, right, 4868, seat)
                for left, right in combinations(
                    ["guru_economic", "market_smart", "production_0909"], 2)
                for seat in (0, 1)}
    got = {(job["player_a"], job["player_b"], job["seed"], job["seat"]) for job in jobs}
    assert got == expected
    assert all(job["board"] == "wrap_round_robin" for job in jobs)


def test_resume_skips_completed_and_crashed_keys(tmp_path):
    pool = [
        {"arena_id": "production_0909", "path": "a.py"},
        {"arena_id": "guru_economic", "path": "b.py"},
    ]
    jobs = planned_wrap_jobs(pool, seeds=[4868])
    jsonl = tmp_path / "wrap.jsonl"
    jsonl.write_text(
        '{"player_a":"guru_economic","player_b":"production_0909","seed":4868,"seat":0,"status":"DONE"}\n',
        encoding="utf-8",
    )
    remaining, done = remaining_jobs(jobs, jsonl_path=jsonl, crashed=set())
    assert len(done) == 1
    assert len(remaining) == 1
    assert remaining[0]["seat"] == 1
    remaining_crash, _ = remaining_jobs(jobs, jsonl, crashed={"guru_economic"})
    assert remaining_crash == []


def test_cross_board_skips_identical_wrap_winner(tmp_path, monkeypatch):
    jobs, skipped, players = planned_cross_jobs(
        "production_0909",
        str(tmp_path / "0909.py"),
        seeds=[4884],
    )
    pairs = {(job["player_a"], job["player_b"]) for job in jobs}
    assert ("production_0909", "wrap_winner") not in pairs
    assert any(item["reason"] == "wrap_winner_is_production_0909" for item in skipped)
    assert "shop_router_0911_simple" in players
    assert "tschinkel" in players


def test_infra_crash_is_not_an_opponent_stop():
    from tools.oss_arena import clip_error, is_infra_crash
    row = {
        "error_a": "AssertionError('daemonic processes are not allowed to have children')",
        "error_b": None,
    }
    assert is_infra_crash(row) is True
    assert is_infra_crash({"error_a": "RuntimeError('MemoryError')", "error_b": None}) is True
    assert is_infra_crash({"infra_crash": True, "error_a": "clipped"}) is True
    assert is_infra_crash({"error_a": None, "error_b": None}) is False
    huge = "x" * 4000
    clipped = clip_error(huge)
    assert len(clipped) < 1000
    assert "truncated" in clipped
    joined = " ".join(LIST_CMD)
    assert "kernels list" in joined
    assert "dateRun" in joined
    assert "page-size" in joined
    assert "wrap-round-robin" not in joined
    assert "oss_arena" not in joined
    scan_src = (ROOT / "tools" / "oss_kernel_scan.py").read_text(encoding="utf-8")
    assert '"starts_games": False' in scan_src
    assert '"writes_dag_edges": False' in scan_src
    assert '"consumes_seeds": False' in scan_src
    assert "oss_arena" not in scan_src
    assert "wrap-round-robin" not in scan_src


def test_guru_and_soil_extracts_count_as_heavy():
    from tools.oss_arena import is_heavy_path

    guru = ROOT / ".research" / "open_source" / "extracted_agents" / "oss-guru-economic-policy" / "main.py"
    soil = ROOT / ".research" / "open_source" / "extracted_agents" / "oss-prvsiyan-soil-remembers-hot" / "main.py"
    light = ROOT / "tests" / "fixtures" / "opponents" / "oss-shop-router-0909" / "main.py"
    if guru.is_file():
        assert is_heavy_path(guru) is True
    if soil.is_file():
        assert is_heavy_path(soil) is True
    if light.is_file():
        assert is_heavy_path(light) is False


def test_dispatch_skips_capped_and_heavy_agents(monkeypatch):
    from tools.oss_arena import MAX_COPIES_PER_AGENT, MAX_HEAVY_COPIES, pick_dispatchable

    assert MAX_COPIES_PER_AGENT == 2
    assert MAX_HEAVY_COPIES == 1
    monkeypatch.setattr("tools.oss_arena.copy_limit_for_path", lambda path: 1 if path == "g.py" else 2)
    monkeypatch.setattr("tools.oss_arena.is_heavy_path", lambda path: path == "g.py")
    pending = [
        {
            "player_a": "guru_economic",
            "player_b": "reyhan_repair",
            "path_a": "g.py",
            "path_b": "r.py",
        },
        {
            "player_a": "market_smart",
            "player_b": "production_0909",
            "path_a": "m.py",
            "path_b": "p.py",
        },
    ]
    in_flight = [
        {
            "player_a": "guru_economic",
            "player_b": "crystalbaby_clone",
            "path_a": "g.py",
            "path_b": "c.py",
        },
    ]
    assert pick_dispatchable(pending, in_flight, set()) == 1


def test_remaining_retries_infra_crash_then_gives_up(tmp_path):
    from tools.oss_arena import MAX_INFRA_RETRIES, remaining_jobs

    pool = [
        {"arena_id": "production_0909", "path": "a.py"},
        {"arena_id": "guru_economic", "path": "b.py"},
    ]
    jobs = planned_wrap_jobs(pool, seeds=[4868])
    jsonl = tmp_path / "wrap.jsonl"
    row = (
        '{"player_a":"guru_economic","player_b":"production_0909",'
        '"seed":4868,"seat":0,"status":"CRASH","infra_crash":true}\n'
    )
    jsonl.write_text(row, encoding="utf-8")
    remaining, done = remaining_jobs(jobs, jsonl_path=jsonl, crashed=set())
    assert done == {}
    assert any(job["seat"] == 0 for job in remaining)
    jsonl.write_text(row * MAX_INFRA_RETRIES, encoding="utf-8")
    remaining_give_up, done_give_up = remaining_jobs(jobs, jsonl, crashed=set())
    keys = {
        (job["player_a"], job["player_b"], job["seed"], job["seat"])
        for job in remaining_give_up
    }
    assert ("guru_economic", "production_0909", 4868, 0) not in keys
    assert ("guru_economic", "production_0909", 4868, 0) in done_give_up


def test_edge_type_contract():
    assert ALLOWED_EDGES == {
        "derived_from",
        "shares_payload_with",
        "wraps",
        "behaviorally_same_as",
        "behaviorally_distinct_from",
    }
    assert FAMILY13 != FAMILY14
