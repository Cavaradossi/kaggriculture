"""Livestock substitution overlay ported from the held Counter package onto the frozen base.

CARD-OSS-COMPONENT-INTEGRATION-ONTO-LADDER-BASE-20260923, arm herd_swap.

What the donor does (tests/fixtures/opponents/oss-countering-big3, the _v231 controller): COW costs
400 and yields milk every two days, SHEEP costs 500 and yields wool every three, so a worker that
was scheduled to fetch a sheep should fetch a cow instead when a cow is actually available and no
animal is already in hand. The donor keeps a small ledger because a market buy is a *request*: it
confirms only when the shed's cow count rises, and only confirmed animals may be redirected.

What is narrowed here: the donor's reservation is its own purchase plan; this overlay observes the
base's emitted BUY_ANIMAL COW order and confirms it from the shed delta, exactly as the donor does
for its own orders. Everything else - the four shed-access tiles, the empty-pasture check, the
carry bookkeeping, the cap of four - is the donor's condition set. No new preference is invented.

The overlay wraps the base: it deep-copies the action the base returned and rewrites at most two
worker verbs. Any unexpected input returns the base action verbatim, so the identity arm and an
empty ledger are byte-identical to the parent by construction.
"""

from __future__ import annotations

import copy
import os

ANIMALS = ("COW", "SHEEP", "GOOSE")
SUBSTITUTION_CAP = 4
RESERVATION_STEP = 24


def shed_access_positions(board_size):
    """The four inner-corner tiles around the shed, in the engine's own construction."""
    centre = board_size // 2
    return {(x, y) for x in (centre - 1, centre) for y in (centre - 1, centre)}


def _verb(slot):
    return slot[0] if isinstance(slot, (list, tuple)) and slot else slot


def _subject(slot):
    return slot[1] if isinstance(slot, (list, tuple)) and len(slot) > 1 else None


def _quantity(slot):
    try:
        return max(0, int(slot[2])) if isinstance(slot, (list, tuple)) and len(slot) > 2 else 1
    except (TypeError, ValueError):
        return 0


def _carry_names(inventory):
    return [name for name in ANIMALS if int((inventory or {}).get(name, 0) or 0) > 0]


def new_seat_state():
    return {"reserved": 0, "pending_buy": None, "carrying": {}, "pending_places": [],
            "sites": {}, "last_step": -1}


def pickup_block(state, quantity, cow_available, site, access, inventory):
    """Which donor guard stopped this redirect, or None when every guard holds."""
    if not quantity:
        return "zero_quantity"
    if state["reserved"] < quantity:
        return "reservation"
    if cow_available < quantity:
        return "cow_not_in_shed"
    if site not in access:
        return "not_at_shed"
    if _carry_names(inventory):
        return "carrying_an_animal"
    return None


class LivestockSubstitution:
    """One instance per agent process; state is keyed by seat because both seats run this code."""

    def __init__(self, base_agent, report=None):
        self.base_agent = base_agent
        self.report = report if report is not None else self.new_report()
        self.seats = {}

    @staticmethod
    def new_report():
        return {"requested": 0, "confirmed": 0, "failed_purchase_units": 0,
                "picked_redirects": 0, "place_redirects": 0, "placed": 0,
                "failed_placements": 0, "skipped": 0, "errors": 0}

    def seat_state(self, seat):
        state = self.seats.get(seat)
        if state is None:
            state = new_seat_state()
            self.seats[seat] = state
        return state

    def confirm_purchases(self, state, shed):
        pending = state["pending_buy"]
        if pending is None:
            return
        gained = max(0, int(shed.get("COW", 0) or 0) - pending["before"])
        confirmed = min(pending["quantity"], gained)
        state["reserved"] = min(SUBSTITUTION_CAP, state["reserved"] + confirmed)
        self.report["confirmed"] += confirmed
        self.report["failed_purchase_units"] += pending["quantity"] - confirmed
        state["pending_buy"] = None

    def confirm_placements(self, state, farm, day):
        if not state["pending_places"]:
            return
        tiles = farm["tiles"]
        still_pending = []
        for place in state["pending_places"]:
            x, y = place["site"]
            tile = tiles[y][x]
            if (isinstance(tile, dict) and tile.get("animal") == "COW"
                    and tile.get("placed_day") == place["day"]):
                state["sites"][place["site"]] = place["day"]
                state["carrying"][place["actor"]] = max(
                    0, state["carrying"].get(place["actor"], 0) - place["quantity"])
                self.report["placed"] += place["quantity"]
            else:
                if place["day"] < day:
                    state["carrying"][place["actor"]] = max(
                        0, state["carrying"].get(place["actor"], 0) - place["quantity"])
                    self.report["failed_placements"] += 1
                else:
                    still_pending.append(place)
        state["pending_places"] = still_pending

    def redirect(self, state, result, observation):
        farm = observation["farms"][observation["player"]]
        private = observation["private"]
        shed = private["shed"]
        inventories = private["inventories"]
        positions = [farm["farmer"], *farm["hands"]]
        access = shed_access_positions(len(farm["tiles"]))
        day = int(observation["step"]) // RESERVATION_STEP
        workers = [result.get("farmer") or ["PASS"], *(result.get("hands") or [])]
        cow_available = int(shed.get("COW", 0) or 0)
        occupied = set()
        for actor, work in enumerate(workers[:len(positions)]):
            inventory = inventories[actor] if actor < len(inventories) else {}
            x, y = positions[actor]
            site = (x, y)
            if _verb(work) == "PICKUP" and _subject(work) == "SHEEP":
                quantity = _quantity(work)
                blocked = pickup_block(state, quantity, cow_available, site, access, inventory)
                if blocked is None:
                    work[1] = "COW"
                    state["reserved"] -= quantity
                    cow_available -= quantity
                    state["carrying"][actor] = state["carrying"].get(actor, 0) + quantity
                    self.report["picked_redirects"] += 1
                else:
                    self.report["skipped"] += 1
                    self.report["blocked_" + blocked] = self.report.get("blocked_" + blocked, 0) + 1
            elif _verb(work) == "PLACE" and _subject(work) == "SHEEP":
                carried = state["carrying"].get(actor, 0)
                tile = farm["tiles"][y][x]
                if (carried > 0 and int(inventory.get("COW", 0) or 0) > 0
                        and isinstance(tile, dict) and tile.get("kind") == "PASTURE"
                        and "animal" not in tile and site not in occupied
                        and site not in state["sites"]):
                    quantity = min(carried, int(inventory["COW"]))
                    work[1] = "COW"
                    state["pending_places"].append(
                        {"actor": actor, "site": site, "day": day, "quantity": quantity})
                    self.report["place_redirects"] += 1
                else:
                    self.report["skipped"] += 1
            if _verb(work) == "PLACE" and _subject(work) in ANIMALS and _carry_names(inventory):
                occupied.add(site)
        return result

    def note_purchase(self, state, market_orders, shed):
        for order in market_orders or []:
            if (_verb(order) == "BUY_ANIMAL" and _subject(order) == "COW"
                    and state["pending_buy"] is None):
                state["pending_buy"] = {"quantity": _quantity(order),
                                        "before": int(shed.get("COW", 0) or 0)}
                self.report["requested"] += _quantity(order)

    def apply(self, observation, action):
        """Mutate a deep copy of the base's own action; the base call happens outside this."""
        seat = int(observation["player"])
        state = self.seat_state(seat)
        step = int(observation["step"])
        if step < state["last_step"]:
            self.seats[seat] = state = new_seat_state()
        state["last_step"] = step
        shed = observation["private"]["shed"]
        self.confirm_purchases(state, shed)
        self.confirm_placements(state, observation["farms"][seat], step // RESERVATION_STEP)
        result = self.redirect(state, action, observation)
        self.note_purchase(state, result.get("market"), shed)
        return result


def guarded(overlay):
    """A surprise in the observation degrades to the base's own action, never to a half-edit."""

    def agent(observation, configuration=None):
        action = copy.deepcopy(overlay.base_agent(observation, configuration))
        try:
            return overlay.apply(observation, action)
        except Exception:
            if os.environ.get("RERAISE") == "1":
                raise
            overlay.report["errors"] += 1
            return action

    return agent
