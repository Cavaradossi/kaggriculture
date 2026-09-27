"""Gate G0: prove the reader reproduces numbers that were recorded before it was written.

peer_pair_yangjianzhu.json holds two episodes whose cash, day-26 cash and late gain were read by a
different script on 2026-09-26. If this parser cannot reproduce them it must not be trusted at scale.
It also settles which dusk reading the earlier note called "last two days", because that note was written
before the wording was checked.

Run: python check_recording_proof.py
"""
from __future__ import annotations

import json
from pathlib import Path

from extract_episode_features import ROOT, episode_rows

HERE = Path(__file__).with_name("peer_pair_yangjianzhu.json")


def main():
    expected = json.loads(HERE.read_text(encoding="utf-8"))
    submission = expected["ours"]["submission_id"]
    rows = []
    for episode in expected["episodes"]:
        matches = list(ROOT.glob("replay/submissions/%s/episodes/episode-%d-replay.json*"
                                 % (submission, episode["episode_id"])))
        assert matches, "recording for episode %d not on disk" % episode["episode_id"]
        got, problems = episode_rows(matches[0], "own")
        assert len(got) == 1, got
        rows.append((episode, got[0], problems))

    report = {"proof": "known-answer episodes from peer_pair_yangjianzhu.json", "episodes": []}
    for episode, row, problems in rows:
        check = {
            "episode": episode["episode_id"],
            "our_cash_expected": episode["our_cash"], "our_cash_read": row["our_cash"],
            "opponent_cash_expected": episode["opponent_cash"], "opponent_cash_read": row["their_cash"],
            "day26_expected": episode["our_cash_day26"] - episode["opponent_cash_day26"],
            "day26_read": row["our_lead_at_day26"],
            "gain_from_dusk27_read": episode["our_last_two_days_gain"] - row["our_gain_last_two_days"],
            "gain_from_dusk28_read": episode["our_last_two_days_gain"] - row["our_gain_last_day"],
            "outcome_expected": episode["outcome"], "outcome_read": row["outcome"],
            "steps": row["steps"], "problems": problems,
        }
        check["exact"] = (check["our_cash_expected"] == check["our_cash_read"]
                          and check["opponent_cash_expected"] == check["opponent_cash_read"]
                          and check["day26_expected"] == check["day26_read"]
                          and check["outcome_expected"] == check["outcome_read"])
        report["episodes"].append(check)
    report["all_cash_exact"] = all(row["exact"] for row in report["episodes"])
    report["definition_matching_the_note"] = [
        name for name in ("gain_from_dusk27_read", "gain_from_dusk28_read")
        if all(abs(row[name]) < 1.0 for row in report["episodes"])]
    print(json.dumps(report, indent=1))
    assert report["all_cash_exact"], "the reader does not reproduce the recorded cash"
    (HERE.with_name("g0_recording_proof.json")).write_text(
        json.dumps(report, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
