"""The window contrast has to count the market channel, or it reports every purchase as zero.

Measured 2026-09-28 on the recorded top-live corpus: a first pass that tallied only `farmer` and
`hands` printed BUY_SEED, BUY_ANIMAL, BUY_PRODUCT, BUY_LAND, HIRE and SELL as exactly 0.0 with a
0.00 positive share across 14 episodes. Those verbs are market orders in this engine, so the silent
zero hid the whole spend side of the question - the side the recorded melon-versus-v53 decomposition
says decides the game (revenue gap +31, spend gap -1,977). A test has to hold the channel split.
"""
import json

from tools import window_profile_contrast as wpc

EMPTY = {}


def episode():
    """Three turns: seat 0 buys seed, hires and sells; seat 1 does nothing but move."""
    z1 = {"action": {"farmer": ["NORTH"], "hands": [["WATER"]],
                     "market": [["BUY_SEED", "WHEAT", 3], ["HIRE"], ["SELL", "WHEAT", 5]]},
            "observation": EMPTY}
    o1 = {"action": {"farmer": ["PASS"], "hands": [], "market": []}, "observation": EMPTY}
    z2 = {"action": {"farmer": ["PASS"], "hands": [["PLANT", "WHEAT"]],
                     "market": [["BUY_ANIMAL", "COW", 1]]}, "observation": EMPTY}
    o2 = {"action": {"farmer": ["SOUTH"], "hands": [], "market": []}, "observation": EMPTY}
    opening = [{"action": None, "observation": EMPTY}, {"action": None, "observation": EMPTY}]
    return {"rewards": [200.0, 100.0],
            "steps": [opening, [z1, o1], [z2, o2]]}


def test_market_channel_verbs_are_counted():
    counts = wpc.window_profile(episode()["steps"], 0, [(0, 3)])[(0, 3)]
    assert counts["BUY_SEED"] == 1 and counts["HIRE"] == 1 and counts["SELL"] == 1
    assert counts["BUY_ANIMAL"] == 1
    assert counts["WATER"] == 1 and counts["PLANT"] == 1
    assert counts["SPEND_ALL"] == 3, "HIRE plus BUY_SEED plus BUY_ANIMAL is the spend side"


def test_body_channel_verbs_are_counted():
    verbs = wpc.verbs_of({"farmer": ["NORTH"], "hands": [["PICKUP", "COW", 1]], "market": []})
    assert verbs["PICKUP"] == 1


def test_paired_contrast_is_winner_minus_loser_per_window():
    contrast, margin = wpc.paired_contrast(episode(), windows=[(0, 2), (2, 3)])
    assert margin == 100.0
    assert contrast[(0, 2)]["SELL"] == 1 and contrast[(0, 2)]["BUY_SEED"] == 1
    assert contrast[(2, 3)]["BUY_ANIMAL"] == 1 and contrast[(2, 3)]["WATER"] == 0


def test_a_tied_episode_is_refused_not_reported_as_zero():
    record = episode()
    record["rewards"] = [100.0, 100.0]
    assert wpc.paired_contrast(record) is None


def test_the_shipped_default_windows_are_unchanged():
    """A caller that passes no --window must get exactly the three season thirds the tool shipped with."""
    assert wpc.WINDOWS == [(0, 144), (144, 288), (288, 720)]


def write_episode(directory, episode_id, record):
    path = directory / ("episode-%s-replay.json" % episode_id)
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def run_main(tmp_path, extra, glob_text):
    out = tmp_path / "evidence.json"
    code = wpc.main(["--replay", glob_text, "--pairs", "9", "--out", str(out)] + extra)
    assert code == 0
    return json.loads(out.read_text(encoding="utf-8"))


def test_a_named_window_and_id_file_narrow_the_read(tmp_path):
    write_episode(tmp_path, "111", episode())
    other = episode()
    other["rewards"] = [500.0, 100.0]
    write_episode(tmp_path, "222", other)
    id_file = tmp_path / "ids.txt"
    id_file.write_text("111\n", encoding="utf-8")

    document = run_main(tmp_path, ["--window", "2-3", "--id-file", str(id_file)], str(tmp_path / "episode-*.json"))
    assert document["episodes_used"] == 1, "the id file has to select the episode, not just annotate the run"
    assert document["windows"] == ["2-3"]
    assert document["median_winner_minus_loser"]["BUY_ANIMAL"]["2-3"]["pairs"] == 1


def test_the_default_windows_still_come_out_when_no_window_is_given(tmp_path):
    write_episode(tmp_path, "111", episode())
    document = run_main(tmp_path, [], str(tmp_path / "episode-*.json"))
    assert document["windows"] == ["0-144", "144-288", "288-720"]
    assert document["median_winner_minus_loser"]["SELL"]["0-144"]["median"] == 1.0


def test_reversed_or_unparsed_windows_are_refused():
    for bad in ("720-552", "abc", "552", "-10"):
        try:
            wpc.parse_window(bad)
        except SystemExit:
            continue
        raise AssertionError("%r should not parse as a step window" % bad)


def test_an_empty_id_file_refuses_rather_than_reading_the_whole_glob(tmp_path):
    blank = tmp_path / "ids.txt"
    blank.write_text("\n\n", encoding="utf-8")
    try:
        wpc.read_id_file(str(blank))
    except SystemExit:
        return
    raise AssertionError("an empty id list silently turning into 'every episode' is the failure this pins")

