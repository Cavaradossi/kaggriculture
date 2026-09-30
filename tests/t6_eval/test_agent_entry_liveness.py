"""Contract tests for refusing to call a cached edge an opponent when that arm never played.

Why this instrument exists (measured 2026-09-30, card 69 stage 2): 64 of 288 games were spent on two
"opponents" that were not agents at all, and both showed up as decisive wins in a margin table.

  `5557204731a1` finished 32/32 games at exactly the engine's 3,000 starting cash because
  `get_last_callable` picks the last name in FIRST-BINDING order (it scans an exec'd dict), and that
  notebook had already bound `agent` much earlier, so a two-argument helper ran instead.
  `ee390840db7b` had no cash in 32 rows: a 130-line IPython animation cell whose only callable is
  `show_farm_motion`.

An earlier version of this tool also tried to PREDICT the entry from the source text without exec'ing
it. Measured against the 21 payloads the ladder has rows for, that prediction disagreed with the entry
the ladder actually executed in 8 cases, so it was deleted rather than shipped as a gate; the executed
name is read from the row, which `oss_ladder.one()` records.
"""
import json

from tools.agent_entry_liveness import arm_cash, arm_is_live, executed_entries, main, screen, verdict

DEAD_BOTH_SEATS = [
    {"left": "a", "right": "b", "seat": 0, "seed": 1, "cash": [3000, 179522]},
    {"left": "a", "right": "b", "seat": 1, "seed": 1, "cash": [179522, 3000]},
]

LIVE_BOTH_SEATS = [
    {"left": "a", "right": "b", "seat": 0, "seed": 1, "cash": [92000, 88000]},
    {"left": "a", "right": "b", "seat": 1, "seed": 1, "cash": [86000, 90000]},
]


def test_rows_without_cash_are_no_edge_at_all():
    rows = [{"left": "a", "right": "b", "seat": 0, "seed": 1, "error": "ModuleNotFoundError('IPython')"}]
    assert arm_cash(rows, "a") == []
    assert verdict(rows, "a") == "NO_VALID_ROWS"


def test_cash_pinned_at_the_start_value_both_seats_is_a_dead_arm():
    assert arm_cash(DEAD_BOTH_SEATS, "a") == [3000, 3000]
    assert arm_is_live(DEAD_BOTH_SEATS, "a") is False
    assert verdict(DEAD_BOTH_SEATS, "a") == "DEAD_ARM"


def test_the_other_side_of_a_dead_arm_is_still_live():
    """The same rows must not label the control dead: cash is read by seat, not by list position."""
    assert arm_cash(DEAD_BOTH_SEATS, "b") == [179522, 179522]
    assert verdict(DEAD_BOTH_SEATS, "b") == "LIVE"


def test_self_play_equal_cash_counts_as_live_because_it_left_the_start_value():
    rows = [{"left": "a", "right": "a", "seat": 0, "seed": 1, "cash": [73541, 73541]}]
    assert arm_is_live(rows, "a") is True
    assert verdict(rows, "a") == "LIVE"


def test_executed_entry_comes_from_the_row_not_from_a_guess():
    rows = [dict(DEAD_BOTH_SEATS[0], entry={"a": "_mirror_reorder", "b": "step_agent"})]
    assert executed_entries(rows, "a") == ["_mirror_reorder"]


def _write_cache(tmp_path, agent, rows):
    for row in rows:
        name = "%s__%s__%d__%d.json" % (agent, "control", row["seed"], row["seat"])
        (tmp_path / name).write_text(json.dumps(row), encoding="utf-8")


def test_screen_lists_every_cached_opponent_and_refuses_the_dead_ones(tmp_path, capsys):
    _write_cache(tmp_path, "live_one", [dict(r, left="live_one", right="control") for r in LIVE_BOTH_SEATS])
    _write_cache(tmp_path, "dead_one", [dict(r, left="dead_one", right="control") for r in DEAD_BOTH_SEATS])
    _write_cache(tmp_path, "broken_one", [{"left": "broken_one", "right": "control", "seed": 1,
                                          "seat": 0, "error": "boom"}])
    assert [row["agent"] for row in screen(tmp_path, "control")] == ["broken_one", "dead_one", "live_one"]
    code = main(["screen", "--cache-dir", str(tmp_path), "--control", "control"])
    printed = capsys.readouterr().out
    assert code == 1, printed
    assert "DEAD_ARM" in printed and "NO_VALID_ROWS" in printed
    assert "not an opponent" in printed


def test_screen_returns_zero_when_every_opponent_actually_played(tmp_path, capsys):
    _write_cache(tmp_path, "live_one", [dict(r, left="live_one", right="control") for r in LIVE_BOTH_SEATS])
    assert main(["screen", "--cache-dir", str(tmp_path), "--control", "control"]) == 0
