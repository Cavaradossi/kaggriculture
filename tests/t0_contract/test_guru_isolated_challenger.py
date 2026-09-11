"""Synthetic gates for the isolated Guru challenger short smoke."""
from tools.guru_isolated_challenger import (
    OPP_0909,
    OPP_TSCHINKEL,
    fail_reason,
    smoke_pass,
    summarize_match,
)
from tools.package import build_from_dir, inspect


def _row(opponent_id, seed, first, our, opp, status="DONE"):
    return {
        "opponent_id": opponent_id,
        "seed": seed,
        "candidate_first": first,
        "our_reward": our,
        "opp_reward": opp,
        "status": status,
    }


def _panel(vs_0909_our=10, vs_tschinkel_our=8, crash=False):
    rows = []
    status = "CRASH" if crash else "DONE"
    for seed in range(4):
        for first in (True, False):
            rows.append(_row(OPP_0909, seed, first, vs_0909_our, 1, status))
            rows.append(_row(OPP_TSCHINKEL, seed, first, vs_tschinkel_our, 2, status))
    report = {
        "identity": {"status": "ok"},
        "vs_0909": summarize_match(rows, OPP_0909),
        "vs_tschinkel": summarize_match(rows, OPP_TSCHINKEL),
    }
    return report


def test_smoke_pass_requires_win_vs_0909_and_not_losing_tschinkel():
    report = _panel()
    assert smoke_pass(report)
    assert fail_reason(report) is None


def test_smoke_fails_when_0909_is_even():
    rows = []
    for seed in range(4):
        for first in (True, False):
            our = 10 if seed < 2 else 1
            opp = 1 if seed < 2 else 10
            rows.append(_row(OPP_0909, seed, first, our, opp))
            rows.append(_row(OPP_TSCHINKEL, seed, first, 8, 2))
    report = {
        "identity": {"status": "ok"},
        "vs_0909": summarize_match(rows, OPP_0909),
        "vs_tschinkel": summarize_match(rows, OPP_TSCHINKEL),
    }
    assert report["vs_0909"]["paired_score"] == 0.5
    assert not smoke_pass(report)
    assert fail_reason(report) == "lost_to_0909"


def test_smoke_fails_when_tschinkel_is_a_losing_record():
    rows = []
    for seed in range(4):
        for first in (True, False):
            rows.append(_row(OPP_0909, seed, first, 10, 1))
            our = 8 if seed == 0 else 1
            opp = 2 if seed == 0 else 9
            rows.append(_row(OPP_TSCHINKEL, seed, first, our, opp))
    report = {
        "identity": {"status": "ok"},
        "vs_0909": summarize_match(rows, OPP_0909),
        "vs_tschinkel": summarize_match(rows, OPP_TSCHINKEL),
    }
    assert report["vs_tschinkel"]["paired_score"] == 0.25
    assert not smoke_pass(report)
    assert fail_reason(report) == "collapsed_vs_tschinkel"


def test_crash_fails_closed():
    report = _panel(crash=True)
    assert not smoke_pass(report)
    assert fail_reason(report) == "crash"


def test_missing_identity_fails_closed():
    report = _panel()
    report["identity"] = {"status": "missing_extract"}
    assert not smoke_pass(report)
    assert fail_reason(report) == "missing_extract"


def test_build_from_dir_does_not_require_license(tmp_path):
    src = tmp_path / "agent"
    src.mkdir()
    (src / "main.py").write_text(
        "def agent(observation, configuration):\n    return {}\n",
        encoding="utf-8",
    )
    (src / "actions.json").write_text("{}\n", encoding="utf-8")
    dest = tmp_path / "sub.tar.gz"
    build_from_dir(str(dest), str(src))
    names = inspect(str(dest))["names"]
    assert "main.py" in names
    assert "actions.json" in names
    assert "LICENSE.txt" not in names
