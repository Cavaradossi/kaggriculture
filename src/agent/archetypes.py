"""E3 animal archetypes (BLUEPRINT 78/109).

Offline generation reads the pin-verified ledger (ledger/animal.py) and builds
the selectable set once at import; the online path only *reads* it (no search,
no file writes -> PKG-002). The preregistration boundary (PREREG) is what the
regression gate against baseline/v0.1 is judged against, so it must NOT move
after the first E3 validation run.
"""
from src.agent.ledger.animal import get_animal_row, steady_state_yield
from src.agent.constants import ANIMALS


def generate_animals():
    """Build the runnable archetype set from the ledger (single source of truth)."""
    arch = {}
    for species in ("GOOSE", "COW", "SHEEP"):
        row = get_animal_row(species.lower())
        if row is None:
            continue
        d = row.value
        arch[species] = {
            "species": species,
            "structure": ANIMALS[species],
            "product": d["product"],
            "interval_days": d["interval_days"],
            "steady_with_care_per_interval": d["steady_with_care_yield_per_interval"],
            # reconstructed steady-state model (MODELING 255 / ANM-006/007)
            "steady_yield": steady_state_yield(
                d["base_yield_per_event"], d["interval_days"]
            ),
            "fertilizer_joint": d["fertilizer_joint"],
            "cap_id": d["cap_id"],
        }
    return arch


ANIMAL_ARCHETYPES = generate_animals()

# Preregistration record for the E3 goose archetype (BLUEPRINT 204). This is the
# honest boundary the regression gate is judged against -- it must NOT move after
# the first E3 validation run.
#
# `min_reward` is the TARGET if the loop were enabled. It is NOT met with a single
# farmer (the goose economy is net-negative vs the ~4000 pure-crop baseline:
# reserving WHEAT + farmer time >> egg value -- measured ~68 when fully tended).
# This historical goose archetype remains gated off by default. The shipped
# strategy now uses the separate transient cow/sheep bootstrap below; that does
# not retroactively make the single-goose steady-state experiment profitable.
PREREG = {
    "goose_pen": {
        "species": "GOOSE",
        "min_reward": 3500,        # TARGET if enabled; NOT met with 1 farmer
        "status": "runnable-but-net-negative",
        "default_enabled": False,   # shipped agent stays on pure crops (baseline)
        "max_actions_per_turn": 1, # one unit action per animal per turn
        "expected_product": "EGG",
        "feed_per_day": 1,         # WHEAT consumed from unit backpack
    }
}


# Transient financing archetype reconstructed from public top-vs-top replays.
# Unlike the old steady-state-only animal rows, this explicitly records the
# causal bridge: five animals create five fertilizer on day 1, which is sold at
# the start of day 2 to restore working capital before milk/wool matures.
FERTILIZER_BOOTSTRAP = {
    "name": "cow_4sheep_fertilizer_bootstrap",
    "opening_hands": 4,
    "animals": {"COW": 1, "SHEEP": 4},
    "seeds": {"WHEAT": 5, "MELON": 5},
    "feed_purchase": 5,
    "day1_fertilizer": 5,
    "financing_sale_day": 2,
    "opening_book": "top-vs-top-91600096-day0",
    "evidence_episodes": [91566965, 91566966, 91569740, 91600096],
}


def select_archetype(enabled, species="GOOSE"):
    """Online selector: returns the chosen archetype plan, or None if disabled."""
    if not enabled:
        return None
    return ANIMAL_ARCHETYPES.get(species)
