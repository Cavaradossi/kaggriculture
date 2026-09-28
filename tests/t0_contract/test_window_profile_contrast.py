"""The window contrast has to count the market channel, or it reports every purchase as zero.

Measured 2026-09-28 on the recorded top-live corpus: a first pass that tallied only `farmer` and
`hands` printed BUY_SEED, BUY_ANIMAL, BUY_PRODUCT, BUY_LAND, HIRE and SELL as exactly 0.0 with a
0.00 positive share across 14 episodes. Those verbs are market orders in this engine, so the silent
zero hid the whole spend side of the question - the side the recorded melon-versus-v53 decomposition
says decides the game (revenue gap +31, spend gap -1,977). A test has to hold the channel split.
"""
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
