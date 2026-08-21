"""Verified deterministic day-0 opening from high-quality public replays.

The first 49 executable turns are shared byte-for-byte by multiple top teams,
including both seats of episode 91600096 (GiovanniCR vs THUNDER THUNDER).  The
book covers day 0 plus the day-1 fertilizer collection and day-2 financing
sale.  These routes touch only already-built tiles, so random empty-tile weeds
cannot invalidate them; the observation-driven scheduler takes over afterwards.
"""

# Replay entries 1..49 map to observation steps 0..48.  Entry 0 in a Kaggle
# replay is the initial state and contains the framework's empty action.
_DAY0 = (
    {"farmer": ["PASS"], "hands": [], "market": [["HIRE"], ["HIRE"], ["HIRE"], ["HIRE"], ["BUY_ANIMAL", "COW", 1], ["BUY_ANIMAL", "SHEEP", 4], ["BUY_SEED", "WHEAT", 5], ["BUY_SEED", "MELON", 5], ["BUY_PRODUCT", "WHEAT", 5]]},
    {"farmer": ["PICKUP", "COW", 1], "hands": [["WEST"], ["WEST"], ["PASS"], ["PICKUP", "SHEEP", 4]], "market": []},
    {"farmer": ["PICKUP", "WHEAT", 1], "hands": [["NORTH"], ["NORTH"], ["PASS"], ["PICKUP", "WHEAT", 4]], "market": []},
    {"farmer": ["WEST"], "hands": [["NORTH"], ["NORTH"], ["PASS"], ["BUILD_PASTURE"]], "market": []},
    {"farmer": ["BUILD_PASTURE"], "hands": [["NORTH"], ["NORTH"], ["PASS"], ["PLACE", "SHEEP"]], "market": []},
    {"farmer": ["PLACE", "COW"], "hands": [["PLANT", "MELON"], ["NORTH"], ["PASS"], ["FEED", "WHEAT"]], "market": []},
    {"farmer": ["FEED", "WHEAT"], "hands": [["WATER"], ["NORTH"], ["PASS"], ["CARE"]], "market": []},
    {"farmer": ["CARE"], "hands": [["NORTH"], ["PLANT", "WHEAT"], ["PASS"], ["NORTH"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PLANT", "WHEAT"], ["WATER"], ["PASS"], ["BUILD_PASTURE"]], "market": []},
    {"farmer": ["PASS"], "hands": [["WATER"], ["WEST"], ["PASS"], ["PLACE", "SHEEP"]], "market": []},
    {"farmer": ["PASS"], "hands": [["WEST"], ["PLANT", "WHEAT"], ["PASS"], ["FEED", "WHEAT"]], "market": []},
    {"farmer": ["PASS"], "hands": [["SOUTH"], ["WATER"], ["PASS"], ["CARE"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PLANT", "MELON"], ["WEST"], ["PASS"], ["NORTH"]], "market": []},
    {"farmer": ["PASS"], "hands": [["WATER"], ["PLANT", "WHEAT"], ["PASS"], ["BUILD_PASTURE"]], "market": []},
    {"farmer": ["PASS"], "hands": [["WEST"], ["WATER"], ["PASS"], ["PLACE", "SHEEP"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PLANT", "MELON"], ["WEST"], ["PASS"], ["FEED", "WHEAT"]], "market": []},
    {"farmer": ["PASS"], "hands": [["WATER"], ["PLANT", "WHEAT"], ["PASS"], ["CARE"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["WATER"], ["PASS"], ["WEST"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["SOUTH"], ["PASS"], ["SOUTH"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["PLANT", "MELON"], ["PASS"], ["BUILD_PASTURE"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["WATER"], ["PASS"], ["PLACE", "SHEEP"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["EAST"], ["PASS"], ["FEED", "WHEAT"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["PLANT", "MELON"], ["PASS"], ["CARE"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"], ["WATER"], ["PASS"], ["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]},
    {"farmer": ["CARE"], "hands": [["WEST"]], "market": []},
    {"farmer": ["COLLECT_FERTILIZER"], "hands": [["NORTH"]], "market": []},
    {"farmer": ["WEST"], "hands": [["CARE"]], "market": []},
    {"farmer": ["CARE"], "hands": [["COLLECT_FERTILIZER"]], "market": []},
    {"farmer": ["NORTH"], "hands": [["NORTH"]], "market": []},
    {"farmer": ["CARE"], "hands": [["CARE"]], "market": []},
    {"farmer": ["COLLECT_FERTILIZER"], "hands": [["COLLECT_FERTILIZER"]], "market": []},
    {"farmer": ["SOUTH"], "hands": [["WEST"]], "market": []},
    {"farmer": ["COLLECT_FERTILIZER"], "hands": [["SOUTH"]], "market": []},
    {"farmer": ["PASS"], "hands": [["SOUTH"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [["PASS"]], "market": []},
    {"farmer": ["PASS"], "hands": [], "market": [["SELL", "FERTILIZER", 5], ["HIRE"], ["HIRE"], ["BUY_PRODUCT", "WHEAT", 6]]},
)


def opening_action(state, plan):
    """Return a copied opening action, or ``None`` outside the verified book."""
    if not plan.get("opening_book"):
        return None
    step = int(state.step)
    try:
        max_step = max(0, min(len(_DAY0), int(plan.get("opening_book_max_step",
                                                       len(_DAY0)))))
    except (TypeError, ValueError):
        max_step = len(_DAY0)
    if 0 <= step < max_step:
        action = _DAY0[step]
        return {"farmer": list(action["farmer"]),
                "hands": [list(a) for a in action["hands"]],
                "market": [list(o) for o in action["market"]]}
    return None
