"""Unit tests for the takeover E1/E2 operational tools (pure functions).

These cover the importable decision logic of:
  * tools/retain_replays.py  -- Hot/Warm/Cold retention (E1)
  * tools/submit_rotation.py -- 5-slot submission rotation planner (E2)

No test here performs destructive filesystem work: ``retain_replays.plan`` is
invoked against a throwaway ``tmp_path`` tree, and the CLI entrypoints are
exercised only through their pure helpers.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.retain_replays import list_submission_ids, tier_for, plan  # noqa: E402
from tools.submit_rotation import (  # noqa: E402
    SLOT_TEMPLATE, next_role, rotation_plan,
)


# --------------------------------------------------------------------------- #
# E1: retain_replays.py
# --------------------------------------------------------------------------- #
def test_list_submission_ids_sorts_descending():
    ids = list_submission_ids(os.path.join(ROOT, "replay_catalog", "submissions"))
    # Catalog is non-empty in this repo; ordering must be by integer, newest first.
    assert ids, "expected real catalog ids"
    int_ids = [int(i) for i in ids if i.isdigit()]
    assert int_ids == sorted(int_ids, reverse=True), "must sort newest-first"


def test_list_submission_ids_empty_for_missing_dir(tmp_path):
    assert list_submission_ids(os.path.join(str(tmp_path), "nope")) == []


def test_tier_for_hot_warm_cold():
    ids = ["10", "9", "8", "7", "6", "5", "4"]  # descending
    # hot_n=2 -> 10,9 hot; warm_n=3 -> 8,7,6 warm; 5,4 cold
    assert tier_for("10", ids, hot_n=2, warm_n=3) == "hot"
    assert tier_for("9", ids, hot_n=2, warm_n=3) == "hot"
    assert tier_for("8", ids, hot_n=2, warm_n=3) == "warm"
    assert tier_for("6", ids, hot_n=2, warm_n=3) == "warm"
    assert tier_for("5", ids, hot_n=2, warm_n=3) == "cold"
    assert tier_for("4", ids, hot_n=2, warm_n=3) == "cold"


def test_tier_for_unknown_id_is_coldest():
    # Fallback rank = len(ids); only "cold" when that exceeds hot_n+warm_n.
    ids = ["10", "9", "8", "7", "6", "5"]  # len 6 > hot(2)+warm(3)
    assert tier_for("999", ids, hot_n=2, warm_n=3) == "cold"
    # A fallback rank that still fits inside hot+warm is warm, not cold.
    small = ["10", "9"]
    assert tier_for("999", small, hot_n=2, warm_n=5) == "warm"


def test_plan_tags_tiers_and_keeps_cold_as_compress(tmp_path):
    submissions = os.path.join(str(tmp_path), "submissions")
    catalog = os.path.join(str(tmp_path), "catalog")
    os.makedirs(submissions)
    os.makedirs(catalog)
    # Three submissions; catalog lists all three newest-first.
    for sid in ["3", "2", "1"]:
        os.makedirs(os.path.join(submissions, sid, "episodes"))
        with open(os.path.join(submissions, sid, "episodes", "ep1.json"), "w") as f:
            f.write("{}")
        with open(os.path.join(catalog, sid + ".json"), "w") as f:
            f.write("{}")
    actions = plan(submissions, catalog, hot_n=1, warm_n=1)
    tiers = {a["id"]: a["tier"] for a in actions}
    assert tiers == {"3": "hot", "2": "warm", "1": "cold"}
    by_id = {a["id"]: a for a in actions}
    assert by_id["3"]["action"] == "keep"
    assert by_id["2"]["action"] == "keep"
    assert by_id["1"]["action"] == "compress"
    assert by_id["1"]["episodes"] == ["ep1.json"]


# --------------------------------------------------------------------------- #
# E2: submit_rotation.py
# --------------------------------------------------------------------------- #
def test_slot_template_has_two_champion_slots():
    assert SLOT_TEMPLATE.count("champion") == 2
    assert SLOT_TEMPLATE == ["challengerA", "champion", "challengerB",
                             "champion", "dailyBest"]


def test_next_role_cycles_through_template():
    assert next_role(0) == "challengerA"
    assert next_role(1) == "champion"
    assert next_role(2) == "challengerB"
    assert next_role(3) == "champion"
    assert next_role(4) == "dailyBest"
    assert next_role(5) == "challengerA"  # wraps


def test_next_role_negative_returns_none():
    assert next_role(-1) is None


def test_rotation_plan_blocks_when_limit_reached():
    limits = {"numToday": 5, "numAllowedNow": 0, "numTotal": 30}
    r = rotation_plan(5, limits, champion_id="C", candidate_id="X")
    assert r["blocked"] is True
    assert r["next_role"] is None
    assert r["recommend_id"] is None


def test_rotation_plan_treats_num_allowed_now_as_remaining_slots():
    limits = {"numToday": 3, "numAllowedNow": 2, "numTotal": 30}
    r = rotation_plan(3, limits, champion_id="CHAMP", candidate_id="CAND")
    assert r["blocked"] is False
    assert r["next_role"] == "champion"


def test_rotation_plan_champion_slot_uses_champion_id():
    limits = {"numToday": 0, "numAllowedNow": 5, "numTotal": 30}
    r = rotation_plan(1, limits, champion_id="CHAMP", candidate_id="CAND")
    assert r["next_role"] == "champion"
    assert r["recommend_id"] == "CHAMP"
    assert r["blocked"] is False


def test_rotation_plan_experimental_slot_uses_candidate_id():
    limits = {"numToday": 0, "numAllowedNow": 5, "numTotal": 30}
    r = rotation_plan(0, limits, champion_id="CHAMP", candidate_id="CAND")
    assert r["next_role"] == "challengerA"
    assert r["recommend_id"] == "CAND"
    assert r["warn"] is None  # first of the day, no prior experimental slot


def test_rotation_plan_warns_on_two_experimental_slots_in_a_row():
    # Allow plenty of headroom so the slot logic (not the limit) is exercised.
    limits = {"numToday": 0, "numAllowedNow": 10, "numTotal": 30}
    # num_today=2 -> slot 2 (challengerB); prev slot 1 (champion) -> OK.
    ok = rotation_plan(2, limits, champion_id="CHAMP", candidate_id="CAND")
    assert ok["warn"] is None
    # num_today=5 -> slot 0 (challengerA); prev slot 4 (dailyBest, experimental)
    # -> two experimental in a row (G2 risk).
    bad = rotation_plan(5, limits, champion_id="CHAMP", candidate_id="CAND")
    assert bad["next_role"] == "challengerA"
    assert bad["warn"] is not None
    assert "two experimental slots" in bad["warn"]
