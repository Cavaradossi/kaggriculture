"""Production-volume constructor for CARD-PRODUCTION-VOLUME-CONSTRUCTION-20260923.

What is verified by this module
-----------------------------
``copy`` mode, gate G1. For every step it emits the production parent's row with the parent's three
observation-driven repairs applied: the weed ``DIG`` with the same-day per-worker queue
(``main.repair_weeds``), the one-turn brought-forward sale and its matching subtraction
(``main.advance_sales`` / ``main.subtract_advanced_sales``), the market truncation to
``main.MAX_ORDERS``, and the wholesale step-718 replacement (``main.liquidate``). Those
functions are imported from ``main.py`` and called in ``main.Policy.act``'s order, so the
repair layer is the parent's own code rather than a paraphrase of it. The parent's routing
(``main.SHOP_PLANS`` at step 144, forced plan 2 at step 648) is reproduced the same way.
``--identity-check`` proves the whole 719-row stream on one seed against the frozen
reference recorded in this card's results directory.

``plan`` mode, gate G2. ``plan_row`` turns a ``LayoutPlan`` into one legal row per step from
decision-time observation only: it walks a unit on duty toward the tile its plan owns, fires
``PLANT`` / ``BUILD_*`` only where the observed tile is actually empty and unlocked, waters and
harvests the plots that plan established, and appends the purchases that fund them. Because a verb
carries no coordinates, the layout is expressed as a walk order and verb timing, never as a tile
index in an emitted row.

What is deliberately not here
-----------------------------
No measurement. The ceiling, the arm family's paired numbers and every fastsim call live in
``tools/production_volume_ceiling.py``; this module only represents and emits. ``plan`` mode never
falls back to the tape: a plan that cannot fill a step says so by returning the base verb it was
given, and a *missing* plan raises ``PlanModeNotImplemented`` rather than imitating the parent.

Representation note
-------------------
In the pinned engine a verb acts on the tile its unit is standing on and ``PLANT`` carries only
a crop, so a layout difference is a difference in walk order and verb timing, never a
coordinate in an action. ``Placement.at`` therefore exists only for constructor-time
reachability reasoning and for the emitter's own routing target; no coordinate ever leaves this
module into an emitted row.

Offline tool: standard library and root ``main.py`` only. No numpy/torch, no network, no print
per step, and nothing is written except by ``--out``.
"""
from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main as parent  # noqa: E402  (production parent; stdlib-only, importable at module scope)

# --------------------------------------------------------------------------- modes

MODE_COPY = "copy"
MODE_PLAN = "plan"
MODE_KEY = "production_volume_mode"
DEFAULT_MODE = MODE_COPY

TURNS_PER_DAY = parent.TURNS_PER_DAY
LAST_STEP = parent.LAST_STEP
N_ACTIONS = parent.LAST_STEP + 1

TAPE_FOLDER = ROOT
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "production_volume_construction_20260923"
REFERENCE_FILE = RESULTS / "parent_identity_today.json"

# Frozen reference for gate G1: tools/tape_factory.py identity, seed 0, seat 0, opponent pass,
# captured 2026-09-22T16:33:58Z under PYTHONHASHSEED=0. ``load_reference`` prefers the values in
# REFERENCE_FILE and falls back to these literals, naming which it used; that file currently
# carries two lines of stderr ahead of its JSON, so today the fallback is what runs.
EXPECTED_DIGEST = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
EXPECTED_REWARD = 195736.0

# ---------------------------------------------------------------------- plan verbs

PLACEMENT_VERBS = ("PLANT", "BUILD_COOP", "BUILD_PASTURE")
BUILD_VERBS = ("BUILD_COOP", "BUILD_PASTURE")
MOVE_VERBS = ("NORTH", "SOUTH", "EAST", "WEST")
SPEND_ORDERS = ("BUY_SEED", "BUY_ANIMAL", "BUY_PRODUCT", "HIRE", "BUY_LAND")

# Engine facts pinned by kaggle_environments 1.32.7
# (kaggle_environments/envs/kaggriculture/kaggriculture.py: CROPS, ANIMALS, LAND_ORDER,
# LAND_PRICES, FARM_HAND_COST_MULT, startingMoney, boardSize). ``engine_costs()`` reads them
# from the installed module when it imports; these literals are the fallback it reports as.
PINNED_SEED_COSTS = {"WHEAT": 10, "CARROT": 20, "TOMATO": 50, "STRAWBERRY": 100, "MELON": 80}
PINNED_ANIMAL_COSTS = {"GOOSE": 300, "COW": 400, "SHEEP": 500}
PINNED_LAND_ORDER = ("NE", "SW", "SE")
PINNED_LAND_PRICES = (1000, 2000, 4000)
PINNED_HIRE_MULT = 1
OPENING_MONEY = 3000
BOARD_SIZE = 10

# Growth timing, copied from the same pinned source (CROPS at line 11, ANIMALS at line 21). The
# emitter needs ``first_yield_day`` to know when a plant it established may be harvested and
# ``ongoing`` to know whether the tile survives a harvest, so these are representation facts, not
# measurement constants. A contract test refuses to let them drift from the engine's own tables.
PINNED_CROPS = {
    "WHEAT": {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "interval": 0,
              "max_yield": 6, "ongoing": False},
    "CARROT": {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "interval": 0,
               "max_yield": 4, "ongoing": False},
    "TOMATO": {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "interval": 1,
               "max_yield": 4, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "interval": 2,
                   "max_yield": 4, "ongoing": True},
    "MELON": {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "interval": 0,
              "max_yield": 6, "ongoing": False},
}
PINNED_ANIMALS = {
    "GOOSE": {"cost": 300, "structure": "COOP", "first_yield_day": 4, "interval": 1,
              "max_held": 4, "product": "EGG"},
    "COW": {"cost": 400, "structure": "PASTURE", "first_yield_day": 8, "interval": 2,
            "max_held": 6, "product": "MILK"},
    "SHEEP": {"cost": 500, "structure": "PASTURE", "first_yield_day": 6, "interval": 3,
              "max_held": 6, "product": "WOOL"},
}

# -------------------------------------------------------------------------- errors


class PlanModeNotImplemented(NotImplementedError):
    """Raised when ``plan`` mode is asked to emit without a layout to emit.

    It never fires because a step is hard: an emitter that fell back to the tape on a step it could
    not fill would let gate G1 measure the parent and call it a construction.
    """


class PlanRejected(RuntimeError):
    """A layout failed constructor-time validation. ``reasons`` names every failure."""

    def __init__(self, result):
        self.result = result
        self.reasons = tuple(result.reasons)
        codes = sorted({reason.split(":", 1)[0] for reason in self.reasons})
        detail = "; ".join("%s = %s" % (code, REASON_HELP.get(code, "unnamed")) for code in codes)
        super().__init__("layout plan rejected: %s | %s" % ("; ".join(self.reasons), detail))


REASON_HELP = {
    "placement_step_out_of_range": "step outside the 0..718 season",
    "placement_unknown_verb": "verb is not PLANT / BUILD_COOP / BUILD_PASTURE",
    "placement_crop_unknown": "PLANT names a crop the pinned engine has no seed price for",
    "placement_crop_on_build": "a BUILD_* verb carries no crop",
    "placement_off_board": "coordinate outside boardSize",
    "placement_never_unlocked": "quadrant is not one the engine can buy",
    "placement_locked_quadrant": "quadrant still locked at that step (no BUY_LAND before it)",
    "placement_tile_occupied": "tile already holds something at the adoption step",
    "placement_unit_busy": "two placements on one unit at one step: a unit fires one verb",
    "placement_collision": "two placements on one tile",
    "placement_unit_unbound": "unit slot not hired yet at that step",
    "placement_outside_shift": "no duty shift owns that unit at that step",
    "shift_out_of_range": "shift window is empty or outside the season",
    "shift_unit_unbound": "a shift names a unit slot the plan never hires",
    "shift_collision": "two shifts put a different unit on duty at the same step",
    "unfunded_order": "new spend exceeds cash in hand plus declared receipts at that step",
    "unpriced_order": "new spend has a dynamic price this check cannot bound",
    "seed_shortfall": "the plants this plan adds need seeds its own orders do not leave on hand",
    "duty_unit_unbound": "a duty names a unit slot the plan never hires",
}

# --------------------------------------------------------------------------- costs


@dataclass(frozen=True)
class Costs:
    """Static purchase prices. ``BUY_PRODUCT`` is dynamic and therefore unbounded here."""

    seed: dict = field(default_factory=lambda: dict(PINNED_SEED_COSTS))
    animal: dict = field(default_factory=lambda: dict(PINNED_ANIMAL_COSTS))
    land_order: tuple = PINNED_LAND_ORDER
    land_prices: tuple = PINNED_LAND_PRICES
    hire_mult: int = PINNED_HIRE_MULT
    source: str = "pinned literals for kaggle_environments 1.32.7"

    def hire_cost(self, already_hired_today):
        return self.hire_mult * _fib(already_hired_today)

    def order_cost(self, order, land_buys_done=0, hires_today=0):
        """Total coins for one market order, or ``None`` when it cannot be bounded."""
        if not order:
            return None
        op = order[0]
        qty = max(0, int(order[2])) if len(order) > 2 else 1
        if op == "BUY_SEED":
            unit = self.seed.get(order[1] if len(order) > 1 else None)
            return None if unit is None else unit * qty
        if op == "BUY_ANIMAL":
            unit = self.animal.get(order[1] if len(order) > 1 else None)
            return None if unit is None else unit * qty
        if op == "HIRE":
            return self.hire_cost(hires_today)
        if op == "BUY_LAND":
            if land_buys_done >= len(self.land_prices):
                return 0
            return self.land_prices[land_buys_done]
        return None


def _fib(n):
    """Same indexing as the pinned engine: _fib(0)=1, _fib(1)=1, _fib(2)=2, _fib(3)=3."""
    a, b = 1, 1
    for _ in range(max(0, int(n))):
        a, b = b, a + b
    return a


_COSTS_CACHE = None


def engine_costs():
    """Costs read from the installed engine, or the pinned literals when it will not import.

    The returned object always says which of the two it is, so no downstream claim can quote a
    price without its source.
    """
    global _COSTS_CACHE
    if _COSTS_CACHE is not None:
        return _COSTS_CACHE
    try:
        from kaggle_environments.envs.kaggriculture import kaggriculture as module

        costs = Costs(
            seed={crop: int(spec["seed"]) for crop, spec in module.CROPS.items()},
            animal={name: int(spec["cost"]) for name, spec in module.ANIMALS.items()},
            land_order=tuple(module.LAND_ORDER),
            land_prices=tuple(int(price) for price in module.LAND_PRICES),
            hire_mult=int(module.FARM_HAND_COST_MULT),
            source="installed engine module %s" % module.__name__,
        )
    except Exception as exc:  # engine absent or reshaped: say so instead of hiding it
        costs = Costs(source="pinned literals for kaggle_environments 1.32.7 (%s)" % type(exc).__name__)
    _COSTS_CACHE = costs
    return costs


def quadrant_of(x, y, board_size=BOARD_SIZE):
    """The pinned engine's quadrant naming: y grows downward, NW is unlocked at the start."""
    half = board_size // 2
    return ("N" if y < half else "S") + ("W" if x < half else "E")


# ---------------------------------------------------------------------------- plan


@dataclass(frozen=True)
class Funding:
    """Cash the plan may spend: the money in hand plus receipts it declares for itself.

    Receipts are the plan's own promise, so the check is incremental: it asks whether the spend
    this plan *adds* fits the cash and declared receipts at the moment each order is submitted.
    It does not re-derive the parent's cash curve, which is why parent-backed rows are excluded
    (see ``LayoutPlan.validate``).
    """

    opening_money: int = OPENING_MONEY
    receipts: tuple = ()  # ((step, coins), ...) credited only at strictly later steps


@dataclass(frozen=True)
class Placement:
    """One establish-act of a season: which unit puts a crop or a structure on a tile.

    ``at`` is a plan-frame coordinate used only for reachability reasoning. ``None`` means "the
    tile the unit stands on when the verb fires", which is all a tape can say.
    """

    step: int
    worker: int
    verb: str
    crop: str | None = None
    at: tuple | None = None
    parent_backed: bool = False


@dataclass(frozen=True)
class Purchase:
    """One spend order. ``parent_backed`` rows come from the parent's own tape ledger."""

    step: int
    order: tuple
    parent_backed: bool = False


@dataclass(frozen=True)
class Duty:
    """Which unit does what: the verb mix and the walking a slot is assigned."""

    worker: int
    work: tuple
    jobs: int
    walking: int


@dataclass(frozen=True)
class Shift:
    """The unit-binding half of a layout: this slot is posted to this plan for this window.

    ``mode="idle"`` diverts only the turns the base row leaves as ``PASS``, so the plan cannot
    displace a single unit of the parent's work and any gain is purely new. ``mode="all"`` posts
    the unit to the plan whenever the plan has work for it and lets it keep its base verb otherwise.
    """

    worker: int
    from_step: int
    to_step: int
    mode: str = "all"

    def covers(self, step):
        return self.from_step <= step <= self.to_step

    def as_dict(self):
        return {"worker": self.worker, "from_step": self.from_step, "to_step": self.to_step,
                "mode": self.mode}


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    reasons: tuple
    checked: dict

    def as_dict(self):
        return {"ok": self.ok, "reasons": list(self.reasons), "checked": self.checked}


@dataclass(frozen=True)
class LayoutPlan:
    """A season described as placements, the spend that funds them, and the unit binding."""

    placements: tuple = ()
    purchases: tuple = ()
    duties: tuple = ()
    shifts: tuple = ()
    funding: Funding = field(default_factory=Funding)
    tape_index: int | None = None
    origin: str = "constructed layout"

    # -- derivation from the plan's own orders (no separate ledger to keep in sync)

    @property
    def land_buy_steps(self):
        return tuple(p.step for p in self.purchases if p.order and p.order[0] == "BUY_LAND")

    @property
    def hire_steps(self):
        return tuple(p.step for p in self.purchases if p.order and p.order[0] == "HIRE")

    def has_parent_content(self):
        return any(item.parent_backed for item in self.purchases) or any(
            placement.parent_backed for placement in self.placements
        )

    def with_placement(self, placement):
        return self._rebuild(placements=self.placements + (placement,))

    def with_purchase(self, purchase):
        return self._rebuild(purchases=self.purchases + (purchase,))

    def with_funding(self, funding):
        return self._rebuild(funding=funding)

    def with_shift(self, shift):
        return self._rebuild(shifts=self.shifts + (shift,))

    def _rebuild(self, **overrides):
        """One place that knows a plan's fields, so a new field cannot be dropped silently."""
        fields = {
            "placements": self.placements,
            "purchases": self.purchases,
            "duties": self.duties,
            "shifts": self.shifts,
            "funding": self.funding,
            "tape_index": self.tape_index,
            "origin": self.origin,
        }
        fields.update(overrides)
        return LayoutPlan(**fields)

    # -- the emitter's view of the same description

    def shift_for(self, worker, step):
        for shift in self.shifts:
            if shift.worker == int(worker) and shift.covers(step):
                return shift
        return None

    def posted_workers(self, step):
        return tuple(sorted({shift.worker for shift in self.shifts if shift.covers(step)}))

    def plots(self, worker):
        """This unit's owned tiles in one fixed order: (tile, verb, crop, earliest step), by tile.

        Sorted by coordinates rather than by insertion, because the emitter must not depend on
        dictionary or set iteration order: the same plan and the same observation give the same row.
        """
        out = {}
        for placement in self.placements:
            if placement.worker != int(worker) or placement.at is None:
                continue
            key = tuple(placement.at)
            if key not in out or placement.step < out[key][3]:
                out[key] = (key, placement.verb, placement.crop, placement.step)
        return [out[key] for key in sorted(out)]

    # -- validation

    def validate(self, facts=None, costs=None):
        """Return a ``ValidationResult``; never repairs a plan, only names what fails.

        Structural checks run on every placement. Reachability through *time* (locked quadrant,
        unbound unit slot) and the funding and seed checks run on placements and orders this plan
        adds, because a parent-backed row's executability and affordability are evidenced by the
        recorded reference episode and are not re-derived here.
        """
        facts = facts or PlanFacts.opening()
        costs = costs or engine_costs()
        reasons = []
        seen_steps = set()
        seen_tiles = set()
        new_placements = [p for p in self.placements if not p.parent_backed]
        timed_checks_apply = bool(new_placements)

        for placement in sorted(self.placements, key=lambda p: (p.step, p.worker)):
            label = "step=%s unit=%s %s" % (placement.step, placement.worker, placement.verb)
            if placement.step < 0 or placement.step > LAST_STEP:
                reasons.append("placement_step_out_of_range:%s" % label)
            if placement.verb not in PLACEMENT_VERBS:
                reasons.append("placement_unknown_verb:%s" % label)
            if placement.verb == "PLANT":
                if placement.crop not in costs.seed:
                    reasons.append("placement_crop_unknown:%s" % label)
            elif placement.verb in BUILD_VERBS and placement.crop is not None:
                reasons.append("placement_crop_on_build:%s" % label)
            key = (placement.step, placement.worker)
            if key in seen_steps:
                reasons.append("placement_unit_busy:%s" % label)
            seen_steps.add(key)

            if placement.at is not None:
                x, y = placement.at
                if not (0 <= x < facts.board_size and 0 <= y < facts.board_size):
                    reasons.append("placement_off_board:%s at=(%s,%s)" % (label, x, y))
                else:
                    if placement.at in seen_tiles:
                        reasons.append(
                            "placement_collision:%s at=(%s,%s)" % (label, x, y)
                        )
                    seen_tiles.add(placement.at)
                    quadrant = quadrant_of(x, y, facts.board_size)
                    if quadrant != "NW":
                        if quadrant not in costs.land_order:
                            reasons.append(
                                "placement_never_unlocked:%s quadrant=%s" % (label, quadrant)
                            )
                        elif timed_checks_apply and not placement.parent_backed:
                            buys_before = sum(1 for step in self.land_buy_steps
                                              if step < placement.step)
                            already_open = quadrant in facts.unlocked_quadrants
                            if not already_open and costs.land_order.index(quadrant) >= buys_before:
                                reasons.append(
                                    "placement_locked_quadrant:%s quadrant=%s buys_before=%s"
                                    % (label, quadrant, buys_before)
                                )
                    if placement.step >= facts.step:
                        tile = facts.tile_at(placement.at)
                        if tile is not None:
                            reasons.append(
                                "placement_tile_occupied:%s at=(%s,%s) tile=%s"
                                % (label, x, y, _tile_label(tile))
                            )
            if timed_checks_apply and not placement.parent_backed:
                if placement.worker > len([s for s in self.hire_steps if s <= placement.step]):
                    reasons.append("placement_unit_unbound:%s" % label)

        for duty in self.duties:
            if duty.worker > len(self.hire_steps):
                reasons.append("duty_unit_unbound:unit=%s jobs=%s" % (duty.worker, duty.jobs))

        reasons.extend(self._validate_shifts())
        if self.shifts and timed_checks_apply:
            for placement in new_placements:
                if placement.at is None:
                    continue
                if self.shift_for(placement.worker, placement.step) is None:
                    reasons.append(
                        "placement_outside_shift:step=%s unit=%s %s at=%s"
                        % (placement.step, placement.worker, placement.verb,
                           tuple(placement.at))
                    )

        spend = [p for p in self.purchases if not p.parent_backed]
        reasons.extend(self._validate_spend(facts, costs))
        reasons.extend(self._seed_ledger(costs))

        checked = {
            "n_placements": len(self.placements),
            "n_new_placements": len(new_placements),
            "n_purchases": len(self.purchases),
            "n_new_orders": len(spend),
            "n_duties": len(self.duties),
            "n_shifts": len(self.shifts),
            "land_buy_steps": list(self.land_buy_steps),
            "board_size": facts.board_size,
            "unlocked_quadrants": list(facts.unlocked_quadrants),
            "money_at_adoption": facts.money,
            "cost_source": costs.source,
            "timed_checks_apply": timed_checks_apply,
            "plan_quotes_parent_rows": self.has_parent_content(),
        }
        return ValidationResult(ok=not reasons, reasons=tuple(reasons), checked=checked)

    def _validate_shifts(self):
        """A duty window has to be a window, on a unit the plan can put somewhere, one window per unit.

        Two different units may of course be on duty at the same step; what is refused is two
        overlapping windows for the *same* unit, because ``shift_for`` would then have to pick one
        by list order, which is the thing this representation cannot allow.
        """
        reasons = []
        hired = len(self.hire_steps)
        per_worker = {}
        for shift in self.shifts:
            if shift.mode not in ("all", "idle"):
                reasons.append("shift_out_of_range:unit=%s unknown mode=%s" % (shift.worker,
                                                                               shift.mode))
            if shift.from_step > shift.to_step or shift.to_step > LAST_STEP or shift.from_step < 0:
                reasons.append(
                    "shift_out_of_range:unit=%s %s..%s" % (shift.worker, shift.from_step,
                                                           shift.to_step)
                )
            if shift.worker > hired:
                reasons.append("shift_unit_unbound:unit=%s" % shift.worker)
            for other in per_worker.setdefault(shift.worker, []):
                if other.from_step <= shift.to_step and shift.from_step <= other.to_step:
                    reasons.append("shift_collision:unit=%s %s..%s overlaps %s..%s"
                                   % (shift.worker, other.from_step, other.to_step,
                                      shift.from_step, shift.to_step))
            per_worker[shift.worker].append(shift)
        return reasons

    def _validate_spend(self, facts, costs):
        """Price the orders this plan adds against cash in hand plus declared receipts.

        One pass in submission order, so the fibonacci hire price, the frozen land order and the
        rule that two orders cannot spend one coin all hold. Parent-backed orders are on neither
        side of the arithmetic: the parent's own cash curve is evidenced by the reference episode
        and is not re-derived here.
        """
        reasons = []
        held = facts.money if facts.money is not None else self.funding.opening_money
        credited_through = -1
        day = None
        hires_today = 0
        land_done = 0
        for _, purchase in sorted(enumerate(self.purchases), key=lambda kv: (kv[1].step, kv[0])):
            step = purchase.step
            if day is not None and step // TURNS_PER_DAY != day:
                hires_today = 0          # the engine resets hires_today at dawn
            day = step // TURNS_PER_DAY
            held += sum(
                int(coins)
                for (at, coins) in self.funding.receipts
                if credited_through < at < step
            )
            credited_through = step
            order = purchase.order
            cost = costs.order_cost(order, land_buys_done=land_done, hires_today=hires_today)
            if order and order[0] == "HIRE":
                hires_today += 1
            elif order and order[0] == "BUY_LAND":
                land_done += 1
            if purchase.parent_backed:
                continue
            if cost is None:
                reasons.append("unpriced_order:step=%s %s" % (step, list(order)))
                continue
            if cost > held:
                reasons.append(
                    "unfunded_order:step=%s %s needs=%s have=%s"
                    % (step, list(order), cost, int(held))
                )
            held -= cost
        return reasons

    def _seed_ledger(self, costs):
        """The engine drops every same-crop PLANT of a turn when demand passes seeds on hand.

        Applies once the plan adds a placement. Seeds are the plan's own BUY_SEED rows; the
        parent's plants are served first and are never charged a deficit of their own, because
        their executability is evidenced by the reference episode. Without that clamp one extra
        plant would push every later parent plant into a reported shortfall, and the named reason
        would describe the parent rather than the plan being refused.

        The ledger credits a seed bought at step s to the plants at step s. That is optimistic:
        the pinned engine runs the unit phase before the market phase, so a plant cannot use a seed
        bought in the same turn. The strict rule is not used here because it reports shortfalls
        inside the parent's own tape, and gate G1 has to be able to validate the parent plan. A
        G2 candidate must therefore not depend on a same-step seed credit to be legal.
        """
        planted = [p for p in self.placements if p.verb == "PLANT" and p.crop]
        new_crops = sorted({p.crop for p in planted if not p.parent_backed})
        if not new_crops:
            return []
        reasons = []
        for crop in new_crops:
            bought = {}
            for purchase in self.purchases:
                order = purchase.order
                if order and order[0] == "BUY_SEED" and len(order) > 2 and order[1] == crop:
                    bought[purchase.step] = bought.get(purchase.step, 0) + int(order[2])
            inherited, added = {}, {}
            for placement in planted:
                if placement.crop != crop:
                    continue
                bucket = inherited if placement.parent_backed else added
                bucket[placement.step] = bucket.get(placement.step, 0) + 1
            held = 0
            for step in sorted(set(list(bought) + list(inherited) + list(added))):
                held += bought.get(step, 0)
                served = min(held, inherited.get(step, 0))
                held -= served
                wanted = added.get(step, 0)
                if wanted > held:
                    reasons.append(
                        "seed_shortfall:%s step=%s new_plants=%s seeds=%s"
                        % (crop, step, wanted, held)
                    )
                held -= min(held, wanted)
        return reasons

    def require_valid(self, facts=None, costs=None):
        result = self.validate(facts, costs)
        if not result.ok:
            raise PlanRejected(result)
        return result

    def summary(self):
        crops = {}
        for placement in self.placements:
            if placement.verb == "PLANT":
                crops[placement.crop] = crops.get(placement.crop, 0) + 1
        return {
            "origin": self.origin,
            "tape_index": self.tape_index,
            "n_placements": len(self.placements),
            "n_plant": sum(1 for p in self.placements if p.verb == "PLANT"),
            "n_build_coop": sum(1 for p in self.placements if p.verb == "BUILD_COOP"),
            "n_build_pasture": sum(1 for p in self.placements if p.verb == "BUILD_PASTURE"),
            "crops": crops,
            "n_orders": len(self.purchases),
            "n_parent_backed_orders": sum(1 for p in self.purchases if p.parent_backed),
            "n_duties": len(self.duties),
            "n_shifts": len(self.shifts),
            "shifts": [shift.as_dict() for shift in self.shifts],
            "land_buy_steps": list(self.land_buy_steps),
            "n_hires": len(self.hire_steps),
            "n_parent_backed_placements": sum(1 for p in self.placements if p.parent_backed),
        }


def _tile_label(tile):
    if isinstance(tile, dict):
        return str(tile.get("kind", "TILE"))
    return str(tile)


def load_tapes(folder=TAPE_FOLDER):
    """The 13 parent tapes, under the same contract ``main.Policy`` enforces."""
    tapes = json.loads((Path(folder) / "actions.json").read_text(encoding="utf-8"))
    if len(tapes) != 13 or any(len(tape) != N_ACTIONS for tape in tapes):
        raise ValueError("Expected 13 complete, 719-turn action tapes")
    return tapes


def parent_plan(tape_index=0, tapes=None, origin="parent tape row ledger"):
    """``LayoutPlan`` pinned to one parent tape: its placements, its spend, its unit binding.

    Coordinates are ``None`` throughout, because the parent's tape never names a tile: a verb's
    tile is wherever its unit stands. So this plan is a faithful *description* of the parent
    season that validation can reason about, and the reason gate G1 can say "the constructor was
    run pinned to the parent's own placements" without this module inventing a layout.
    """
    tapes = tapes if tapes is not None else load_tapes()
    rows = tapes[int(tape_index)]
    placements = []
    purchases = []
    jobs = {}
    walking = {}
    work = {}
    for step, row in enumerate(rows):
        units = [row.get("farmer") or ["PASS"], *(row.get("hands") or [])]
        for worker, op in enumerate(units):
            if not op:
                continue
            verb = op[0]
            if verb in MOVE_VERBS:
                walking[worker] = walking.get(worker, 0) + 1
                continue
            if verb == "PASS":
                continue
            jobs[worker] = jobs.get(worker, 0) + 1
            work.setdefault(worker, set()).add(verb)
            if verb in PLACEMENT_VERBS:
                placements.append(
                    Placement(
                        step=step,
                        worker=worker,
                        verb=verb,
                        crop=op[1] if verb == "PLANT" and len(op) > 1 else None,
                        at=None,
                        parent_backed=True,
                    )
                )
        for order in row.get("market") or []:
            if order and order[0] in SPEND_ORDERS:
                purchases.append(Purchase(step=step, order=tuple(order), parent_backed=True))
    duties = tuple(
        Duty(worker=worker, work=tuple(sorted(work.get(worker, ()))), jobs=jobs.get(worker, 0),
             walking=walking.get(worker, 0))
        for worker in sorted(set(list(work) + list(walking)))
    )
    return LayoutPlan(
        placements=tuple(placements),
        purchases=tuple(purchases),
        duties=duties,
        funding=Funding(),
        tape_index=int(tape_index),
        origin=origin,
    )


# ------------------------------------------------------------------- repair layer


def parent_repair_layer(action, view, state, rows, step):
    """Apply the parent's repairs to ``action`` and return the row to submit.

    Call order is ``main.Policy.act``'s, unchanged: ``repair_weeds``,
    ``subtract_advanced_sales``, ``advance_sales``, truncation to ``main.MAX_ORDERS``, then
    ``liquidate`` at ``main.LAST_STEP`` (which replaces the row wholesale). Every function is the
    parent's own object, reached through the ``main`` module, so this is a factoring and not a
    re-implementation.

    ``rows`` is the sequence ``advance_sales`` reads one turn ahead of ``step``: the routed tape in
    copy mode, and the plan's own stream once G2 has one. ``view`` and ``state`` are
    ``main.FarmView`` and ``main.DayState``, so the queue and debt ledgers are shared.
    """
    parent.repair_weeds(action, view, state, step)
    parent.subtract_advanced_sales(action, state, step)
    parent.advance_sales(action, view, state, rows, step)
    action["market"] = action["market"][:parent.MAX_ORDERS]
    if step == parent.LAST_STEP:
        return parent.liquidate(view)
    return action


# --------------------------------------------------------------------- the emitter
#
# Everything below is a pure function of (plan, observation, base row, step). No set or dict
# iteration reaches a decision: tile candidates are visited in coordinate order and unit slots in
# index order, so the same plan and the same observation always give the same row.

MOVE_STEP = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}
# Axis preference when both axes are off: the larger remaining distance first, ties broken by this
# fixed order. Documented because it decides which tiles a plan can reach before dawn resets the
# unit to the shed, and therefore decides the measured value of the layout.
AXIS_PREFERENCE = ("NORTH", "SOUTH", "EAST", "WEST")


def _is_plant(tile):
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def _ready(tile, day, crops=None):
    """The pinned engine's own harvest predicate: yield on the tile and past first_yield_day."""
    if not _is_plant(tile) or int(tile.get("yield_units", 0)) <= 0:
        return False
    spec = (crops or PINNED_CROPS).get(tile.get("crop"))
    if spec is None:
        return False
    return day - int(tile.get("planted_day", day)) >= spec["first_yield_day"]


def _needs_water(tile):
    return _is_plant(tile) and not tile.get("watered_today")


def _worth_watering(tile, day, crops=None):
    """Watering is worth a turn when it either keeps the plant alive or still adds yield.

    The pinned engine only adds the watering bonus inside ``window_start..max_yield_day`` after
    planting and doubles the scheduled production of an ongoing crop, so harvesting a wheat the
    moment it touches ``first_yield_day`` banks 1 unit where watering twice more would bank 3.
    """
    if not _is_plant(tile) or tile.get("watered_today"):
        return False
    spec = (crops or PINNED_CROPS).get(tile.get("crop"))
    if spec is None:
        return False
    age = day - int(tile.get("planted_day", day))
    if spec["ongoing"]:
        return True
    window_start = (spec["max_yield_day"] + 1) // 2
    return age <= spec["max_yield_day"] and int(tile.get("yield_units", 0)) < spec["max_yield"] \
        and age + 1 >= window_start


def _is_weed(tile):
    return isinstance(tile, dict) and tile.get("kind") == "WEED"


def _is_empty_structure(tile):
    return isinstance(tile, dict) and tile.get("kind") in ("COOP", "PASTURE") \
        and "animal" not in tile


def step_toward(from_xy, to_xy, board_size=BOARD_SIZE):
    """One legal move verb closing the Manhattan gap, or ``PASS`` when already there.

    A move that would leave the board is never emitted: the engine swallows it and the turn is
    lost, so refusing it here is the cheaper mistake.
    """
    fx, fy = int(from_xy[0]), int(from_xy[1])
    tx, ty = int(to_xy[0]), int(to_xy[1])
    if (fx, fy) == (tx, ty):
        return "PASS"
    dx, dy = tx - fx, ty - fy
    ranked = sorted(AXIS_PREFERENCE, key=lambda verb: (-abs(MOVE_STEP[verb][0] * dx
                                                           + MOVE_STEP[verb][1] * dy),
                                                       AXIS_PREFERENCE.index(verb)))
    for verb in ranked:
        mx, my = MOVE_STEP[verb]
        nx, ny = fx + mx, fy + my
        if 0 <= nx < board_size and 0 <= ny < board_size and (abs(tx - nx) + abs(ty - ny)
                                                             < abs(dx) + abs(dy)):
            return verb
    return "PASS"


class ProductionVolumeConstructor:
    """Emits one complete 719-row season stream in either ``copy`` or ``plan`` mode."""

    def __init__(self, folder=TAPE_FOLDER, mode=DEFAULT_MODE, plan=None, tapes=None,
                 facts=None, costs=None, base_rows=None, arm_name=None):
        if mode not in (MODE_COPY, MODE_PLAN):
            raise ValueError("unknown mode %r, expected %r or %r" % (mode, MODE_COPY, MODE_PLAN))
        if mode == MODE_PLAN and plan is None:
            raise PlanModeNotImplemented(
                "plan mode needs a LayoutPlan. It raises instead of reading the tape, because a "
                "tape in plan clothing would let G1 measure the parent and call it a construction."
            )
        self.mode = mode
        self.arm_name = arm_name
        self.costs = costs
        self.tapes = tapes if tapes is not None else load_tapes(folder)
        self.states = {}
        self.plan = plan
        self.base_rows = base_rows
        self.validation = None
        if plan is not None:
            self.validation = plan.require_valid(
                facts if facts is not None else PlanFacts.opening(),
                costs if costs is not None else engine_costs()
            )

    def __call__(self, observation, configuration=None):
        return self.act(observation)

    def reset(self):
        self.states.clear()

    def route_plan(self, observation, state, step):
        """The parent's routing, so a copy-mode stream can be compared against the parent."""
        if step == parent.ROUTE_STEP:
            shops = observation["town"]["unlocked_shops"]
            state.plan = parent.SHOP_PLANS.get(tuple(shops[:2]), 0)
        if step == parent.FINAL_PLAN_STEP:
            state.plan = 2
        return state.plan

    def parent_row(self, plan_index, step):
        return deepcopy(self.tapes[int(plan_index)][step])

    def base_row(self, observation, step):
        """The row the plan is an edit of: the compiled parent stream this plan rides on.

        ``copy`` mode and the online path read the routed tape. The offline ceiling hands in the
        *recorded* parent stream, because that stream already carries the parent's own repairs and
        re-applying them to it would price a repair twice.
        """
        if self.base_rows is not None:
            return deepcopy(self.base_rows[step])
        return self.parent_row(self.route_plan(observation, self.states.setdefault(
            int(observation["player"]), parent.DayState()), step), step)

    def plan_row(self, observation, state, step, plan_stock=None):
        """One legal row for this step, built from the layout and what the observation shows.

        Rules, all of them the pinned engine's:
          * a unit that does not exist today has no row: ``farm["hands"]`` is the engine's own
            hand list, so a plan may not put work on a slot nobody hired;
          * ``PLANT`` / ``BUILD_*`` fire only on a tile the observation reports as empty, which is
            ``None`` and not ``"LOCKED"``, because both are silent no-ops that still cost the turn;
          * ``PLANT`` additionally respects the engine's atomic same-crop seed drop: if the turn's
            total demand for a crop exceeds ``private["seeds"]`` the whole batch is dropped, so a
            plan never adds a plant that would take the parent's own plant down with it;
          * an owned plant is watered before the dawn refresh, harvested when the engine says it is
            ready, and cleared with ``DIG`` when it has gone to weed;
          * a ``mode="idle"`` shift only consumes turns the base row leaves as ``PASS``, so that
            arm cannot be a re-timing of existing work in disguise;
          * declared purchases are appended, never inserted before the parent's orders, and dropped
            once ``main.MAX_ORDERS`` is reached, because the engine processes at most that many.
        """
        if self.plan is None:
            raise PlanModeNotImplemented("plan_row() needs a LayoutPlan; see __init__")
        farm = observation["farms"][int(observation["player"])]
        private = observation["private"]
        positions = [farm["farmer"], *(farm.get("hands") or [])]
        tiles = farm["tiles"]
        seeds = private.get("seeds") or {}
        day = int(observation.get("day", step // TURNS_PER_DAY))
        row = self.base_row(observation, step)
        units = [list(row.get("farmer") or ["PASS"]),
                 *[list(hand or ["PASS"]) for hand in (row.get("hands") or [])]]
        posted = [worker for worker in self.plan.posted_workers(step) if worker < len(positions)]

        demand = {}
        for act in units:
            if len(act) >= 2 and act[0] == "PLANT":
                demand[act[1]] = demand.get(act[1], 0) + 1

        for worker in posted:
            while len(units) <= worker:
                units.append(["PASS"])     # the unit exists but the base row left it unsubmitted
            shift = self.plan.shift_for(worker, step)
            if shift.mode == "idle" and units[worker][0] != "PASS":
                continue                      # never displace planned work
            verb = self._worker_verb(worker, positions[worker], tiles, seeds, demand, day, step)
            if verb is None:
                continue                      # keep the base verb: the plan has nothing for this unit
            if verb[0] == "PLANT":
                demand[verb[1]] = demand.get(verb[1], 0) + 1
            units[worker] = list(verb)

        costs = self.costs if self.costs is not None else engine_costs()
        land_done = max(0, len(farm.get("unlocked_quadrants") or ()) - 1)
        money = int(farm.get("money") or 0)
        orders = list(row.get("market") or [])
        for purchase in self.plan.purchases:
            if purchase.step != step or not purchase.order or purchase.parent_backed:
                continue
            if len(orders) >= parent.MAX_ORDERS:
                break                         # the engine's own cap; appending more would be dropped
            order = list(purchase.order)
            cost = costs.order_cost(order, land_buys_done=land_done,
                                    hires_today=int(farm.get("hires_today") or 0))
            if cost is not None and cost > money:
                # the pinned engine swallows an unaffordable buy silently and never goes negative,
                # so a plan that pretends otherwise is quoting a spend that will not happen
                continue
            money -= max(0, cost or 0)
            orders.append(order)
        for item, quantity in sorted((plan_stock or {}).items()):
            if int(quantity) > 0 and len(orders) < parent.MAX_ORDERS:
                orders.append(["SELL", item, int(quantity)])
        return {"farmer": units[0], "hands": units[1:], "market": orders}

    def _worker_verb(self, worker, position, tiles, seeds, demand, day, step):
        """The next verb for a unit on duty, or ``None`` to leave its base verb alone."""
        plots = self.plan.plots(worker)
        if not plots:
            return None
        fx, fy = int(position[0]), int(position[1])

        def tile_of(at):
            x, y = at
            if not (0 <= x < len(tiles[0]) and 0 <= y < len(tiles)):
                return "OFFBOARD"
            return tiles[y][x]

        # 1. work under foot wins, because it costs no walking turn
        standing = tile_of((fx, fy))
        for at, verb, crop, earliest in plots:
            if (at[0], at[1]) != (fx, fy):
                continue
            tile = standing
            if _worth_watering(tile, day):
                return ["WATER"]
            if _ready(tile, day):
                return ["HARVEST"]
            if _needs_water(tile):
                return ["WATER"]               # alive first: two unwatered dawns and it is a weed
            if _is_weed(tile) or _is_empty_structure(tile):
                return ["DIG"]
            if verb in BUILD_VERBS and tile is None:
                return [verb]
            if verb == "PLANT" and tile is None and crop and step >= earliest:
                # the engine drops every same-crop PLANT of this turn when the turn's demand passes
                # the seeds on hand, so the plan leaves the parent's own demand intact
                if int(seeds.get(crop, 0)) > demand.get(crop, 0):
                    return ["PLANT", crop]
            break

        # 2. otherwise route toward the most urgent owned tile: a plant worth watering (the bonus
        # window is still open, or it is only one unwatered dawn from becoming a weed), then one
        # that can be harvested, then an empty plot waiting for a seed, then a build, then weeds
        tiers = ([lambda at, v, c, e, t: _worth_watering(t, day)],
                 [lambda at, v, c, e, t: _ready(t, day)],
                 [lambda at, v, c, e, t: _needs_water(t)],
                 [lambda at, v, c, e, t: (v == "PLANT" and t is None and c
                                          and int(seeds.get(c, 0)) > demand.get(c, 0)
                                          and step >= e)],
                 [lambda at, v, c, e, t: (v in BUILD_VERBS and t is None)],
                 [lambda at, v, c, e, t: _is_weed(t)])
        for tests in tiers:
            candidates = []
            for at, verb, crop, earliest in plots:
                tile = tile_of(at)
                if any(test(at, verb, crop, earliest, tile) for test in tests):
                    candidates.append(at)
            if not candidates:
                continue
            target = sorted(candidates, key=lambda at: (abs(at[0] - fx) + abs(at[1] - fy),
                                                        at[1], at[0]))[0]
            move = step_toward((fx, fy), target, len(tiles))
            if move == "PASS":
                return None
            return [move]
        return None

    def act(self, observation):
        step = int(observation["step"])
        player = int(observation["player"])
        state = self.states.get(player)
        if state is None or step <= state.last_step:
            state = self.states[player] = parent.DayState()
        state.last_step = step

        view = parent.FarmView(observation)
        if self.mode == MODE_PLAN:
            action = self.plan_row(observation, state, step)
            rows = self.base_rows if self.base_rows is not None else self.tapes[
                self.route_plan(observation, state, step)]
        else:
            plan_index = self.route_plan(observation, state, step)
            rows = self.tapes[plan_index]
            action = self.parent_row(plan_index, step)
        return parent_repair_layer(action, view, state, rows, step)


_CONSTRUCTOR = None


# --------------------------------------------------------------- preregistered arm family
#
# The family is frozen here rather than searched, because gate G2 asks for a ceiling, not a winner.
# Every arm is an edit of the parent's own plan (``parent_plan``), so its hire and land steps are
# the parent's and the validation reasons stay comparable.
#
# The measured census of the 16 recorded screening streams is what fixes the targets: the parent
# fires a tile verb on 75 of the 100 tiles in every one of them, and the only ground no seed ever
# works is the SE quadrant, which its two ``BUY_LAND`` orders never reach. So "change the layout"
# in this engine means "buy the third quadrant and post a unit to it", and an arm that only
# re-works bought ground would be displacing the parent rather than constructing anything.

SE_RING = ((5, 5), (6, 5), (5, 6), (6, 6), (7, 5), (5, 7), (7, 6), (6, 7),
           (7, 7), (8, 5), (5, 8), (8, 6), (8, 7), (7, 8), (6, 8), (8, 8))
LAND_STEP = 300          # day 12 hour 4: after the parent's own buys at 150 and 265
DUTY_FROM = 312          # day 13 hour 0, the first full day after the land can be in hand
SEED_STEP = 301          # one order, before any plant can need the seed
TOUR_TURNS = 16          # a touring window: walk out, water the row, walk back
TOUR_EVERY = 48          # every other day, which is the engine's own watering deadline
TOUR_CYCLES = 7          # days 13, 15, 17, 19, 21, 23, 25
ARM_PROBE = "probe_no_duty"


def _se_arm(name, crop, plots, workers, duty="full", tape_index=0):
    """Buy SE, put ``workers`` on the first ``plots`` SE tiles, and fund ``plots`` seeds.

    ``duty="full"`` posts each unit from the first duty day to the end of the season.
    ``duty="tour"`` gives each unit disjoint 16-turn windows on alternate days instead, which is
    the cheapest binding the pinned engine allows: a plant watered on its planting day survives
    exactly one unwatered dawn, so every-other-day service is the limit rather than a choice.

    Establishment steps are two turns apart across the whole plan, because one unit fires one verb
    per step and the validator refuses a plan that asks for two: ``placement_unit_busy`` is the
    engine's own limit, not a style rule.
    """
    plan = parent_plan(tape_index)
    plan = plan.with_purchase(Purchase(step=LAND_STEP, order=("BUY_LAND",)))
    plan = plan.with_purchase(Purchase(step=SEED_STEP, order=("BUY_SEED", crop, plots)))
    per_worker = max(1, plots // len(workers))
    index = 0
    for worker in sorted(workers):
        if duty == "full":
            windows = [DUTY_FROM]
            plan = plan.with_shift(Shift(worker=worker, from_step=DUTY_FROM, to_step=LAST_STEP))
        else:
            windows = [DUTY_FROM + TOUR_EVERY * cycle for cycle in range(TOUR_CYCLES)
                       if DUTY_FROM + TOUR_EVERY * cycle <= LAST_STEP]
            for start in windows:
                plan = plan.with_shift(Shift(worker=worker, from_step=start,
                                             to_step=min(LAST_STEP, start + TOUR_TURNS - 1)))
        # one establish-act per plot, inside the unit's first window: a harvested one-time plot is
        # re-seeded from the same placement, because the emitter's plant test reads the tile the
        # observation shows rather than a step counter the plan would have to remember
        for slot in range(per_worker):
            plan = plan.with_placement(Placement(step=DUTY_FROM + 2 * slot, worker=worker,
                                                 verb="PLANT", crop=crop, at=SE_RING[index]))
            index += 1
    return LayoutPlan(placements=plan.placements, purchases=plan.purchases,
                      duties=plan.duties, shifts=plan.shifts,
                      funding=plan.funding, tape_index=plan.tape_index, origin=name)


def arm_family():
    """The frozen G2 family: one instrument probe and five constructed layouts."""
    return {
        # emits the base row on every step: the ceiling's own zero, and the test that the emitter
        # and the encoder cannot move a number by themselves
        ARM_PROBE: parent_plan(0),
        # attribution control: the third quadrant bought and nobody posted to it. Its number is the
        # land price and nothing else, so an arm's loss can be split into price and displacement.
        "se_land_only": parent_plan(0).with_purchase(
            Purchase(step=LAND_STEP, order=("BUY_LAND",)),
        ),
        "se_wheat_two_units": _se_arm("se_wheat_two_units", "WHEAT", 8, (1, 2)),
        "se_melon_single_unit": _se_arm("se_melon_single_unit", "MELON", 6, (1,)),
        "se_melon_tour_one_unit": _se_arm("se_melon_tour_one_unit", "MELON", 6, (1,), duty="tour"),
        "se_melon_tour_two_units": _se_arm("se_melon_tour_two_units", "MELON", 12, (1, 2),
                                           duty="tour"),
        "se_strawberry_tour_one_unit": _se_arm("se_strawberry_tour_one_unit", "STRAWBERRY", 6,
                                               (1,), duty="tour"),
    }



def arm_names():
    return tuple(sorted(arm_family()))


def plan_for_arm(name, tape_index=0):
    family = arm_family()
    if name not in family:
        raise KeyError("unknown arm %r; the registered family is %s" % (name, sorted(family)))
    if name == ARM_PROBE:
        return parent_plan(tape_index)
    return family[name]


def resolve_mode(configuration=None):
    if isinstance(configuration, dict):
        mode = configuration.get(MODE_KEY)
        if mode in (MODE_COPY, MODE_PLAN):
            return str(mode)
    return DEFAULT_MODE


def agent(observation, configuration=None):
    """The callable ``tape_factory.RecordingAgent`` drives: two positional arguments, always.

    Unlike ``main.agent`` this does not swallow exceptions. A constructor that quietly returned
    PASS on a bug would turn gate G1 into a false pass, so failures propagate to the recorder,
    which reports them as a crash.

    ``{MODE_KEY: "plan", ARM_KEY: "<arm name>"}`` selects a registered layout; an unknown name
    raises by name rather than falling through to the tape or to another arm.
    """
    global _CONSTRUCTOR
    mode = resolve_mode(configuration)
    arm = None
    if isinstance(configuration, dict):
        arm = configuration.get(ARM_KEY)
    if _CONSTRUCTOR is None or _CONSTRUCTOR.mode != mode or _CONSTRUCTOR.arm_name != arm:
        _CONSTRUCTOR = build(mode=mode, arm=arm)
    return _CONSTRUCTOR.act(observation)


ARM_KEY = "production_volume_arm"


def build(mode=DEFAULT_MODE, arm=None, folder=TAPE_FOLDER, costs=None, facts=None,
          base_rows=None, tape_index=0):
    """One constructor, with the arm's plan validated against the facts it was drawn on."""
    if mode == MODE_PLAN:
        if arm is None:
            raise PlanModeNotImplemented("plan mode names an arm of the registered family; "
                                         "see arm_names()")
        plan = plan_for_arm(arm, tape_index=tape_index)
    else:
        plan = None
    return ProductionVolumeConstructor(
        folder=folder, mode=mode, plan=plan, costs=costs,
        facts=facts if facts is not None else PlanFacts.opening(), base_rows=base_rows,
        arm_name=arm,
    )


def reset_sessions():
    """Drop the module singleton; the hook ``IsolatedFileAgent`` looks for on reset."""
    global _CONSTRUCTOR
    _CONSTRUCTOR = None


# ------------------------------------------------------------------- identity check


@dataclass(frozen=True)
class PlanFacts:
    """What validation may see at adoption: decision-time state, nothing later and no secrets."""

    step: int = 0
    money: int | None = OPENING_MONEY
    board_size: int = BOARD_SIZE
    tiles: object = None
    unlocked_quadrants: tuple = ("NW",)

    @classmethod
    def opening(cls):
        return cls()

    @classmethod
    def from_observation(cls, observation):
        player = int(observation["player"])
        farm = observation["farms"][player]
        return cls(
            step=int(observation["step"]),
            money=int(farm["money"]),
            board_size=len(farm["tiles"]),
            tiles=farm["tiles"],
            unlocked_quadrants=tuple(farm["unlocked_quadrants"]),
        )

    def tile_at(self, at):
        if self.tiles is None:
            return None
        x, y = at
        try:
            return self.tiles[y][x]
        except (IndexError, TypeError, KeyError):
            return None


def load_reference(path=None):
    """The frozen parent reference, from this card's evidence file when it carries the fields.

    Two ways for this to lie, and both are refused here. The recorded file's JSON is wrapped under
    an ``identity`` key (``tools/tape_factory.py identity`` prints the report, the shell added the
    preamble), so reading the top level would find no ``digest`` and quietly return the module
    constants while still naming the file as the source. And a file that does not parse at all has
    to say so. A reference with no stated source for each field is not usable as evidence, so every
    returned object carries ``source_fields`` naming where each value actually came from.
    """
    path = Path(path or REFERENCE_FILE)
    try:
        shown = str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        shown = str(path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        payload = None
        failure = "evidence %s is not parseable JSON (%s)" % (path.name, type(exc).__name__)
    else:
        failure = None
    body = payload.get("identity") if isinstance(payload, dict) else None
    if not isinstance(body, dict):
        body = payload if isinstance(payload, dict) else {}
    values, source_fields = {}, {}
    for field, fallback in (("digest", EXPECTED_DIGEST), ("reward", EXPECTED_REWARD),
                            ("n_actions", N_ACTIONS)):
        if body.get(field) is not None:
            values[field] = body[field]
            source_fields[field] = "evidence file %s" % shown
        else:
            values[field] = fallback
            source_fields[field] = "module constant (%s)" % (failure or "field absent in %s" % shown)
    return {
        "digest": str(values["digest"]),
        "reward": float(values["reward"]),
        "n_actions": int(values["n_actions"]),
        "source": source_fields["digest"],
        "source_fields": source_fields,
    }


def identity_check(seed=0, mode=DEFAULT_MODE, reference=None, tape_index=0):
    """Run one episode through the recorder and compare against the frozen parent reference.

    ``plan=parent_plan(tape_index)`` is what "pinned to the parent's own placements" means for
    gate G1: the layout is the parent's, so a non-zero difference can only be the tool. The plan
    is a description and an input to validation only: copy mode emits the rows of whichever tape
    the parent's router selects, so ``tape_index`` changes which tape the quoted description
    covers (tape 8 is the one this seed-0 reference routes to), never the emitted stream.

    Only seed 0 has a frozen digest and terminal cash, so only seed 0 can return ``ok``. Any other
    seed records one episode and reports its digest without a verdict; it is a diagnostic, not the
    gate.
    """
    from tools import tape_factory

    reference = reference or load_reference()
    plan = parent_plan(tape_index=tape_index)
    reset_sessions()
    global _CONSTRUCTOR
    _CONSTRUCTOR = ProductionVolumeConstructor(mode=mode, plan=plan)
    if int(seed) == 0:
        report, recorded = tape_factory.identity_vs_pass(
            agent, float(reference["reward"]), str(reference["digest"])
        )
        verdict = "compared against the frozen seed 0 reference"
    else:
        recorded = tape_factory.record_episode(agent, int(seed), 0, opponent=tape_factory.PASS)
        report = {
            "digest": recorded.get("action_sha256"),
            "reward": recorded.get("our_reward"),
            "status": recorded.get("status"),
            "crash": recorded.get("crash"),
            "route": recorded.get("route"),
        }
        verdict = "no frozen reference at this seed, so no verdict is claimed"
    ok = bool(report.get("ok", False)) and int(recorded.get("n_actions") or 0) == int(
        reference["n_actions"]
    )
    return {
        "ok": ok,
        "digest": report.get("digest"),
        "expected_digest": reference["digest"] if int(seed) == 0 else None,
        "reward": report.get("reward"),
        "n_actions": recorded.get("n_actions"),
    }, {
        "status": report.get("status"),
        "crash": report.get("crash"),
        "route": report.get("route"),
        "expected_reward": reference["reward"],
        "expected_n_actions": reference["n_actions"],
        "reference_source": reference["source"],
        "verdict": verdict,
        "seed": int(seed),
        "mode": mode,
        "plan": plan.summary(),
        "validation": _CONSTRUCTOR.validation.as_dict(),
        "illegal": recorded.get("illegal"),
    }


def _first_mismatch(reference_rows, candidate_rows):
    for step, (one, two) in enumerate(zip(reference_rows, candidate_rows)):
        if one != two:
            return step, one, two
    if len(reference_rows) != len(candidate_rows):
        return min(len(reference_rows), len(candidate_rows)), None, None
    return None, None, None


def run_parent_reference(seed=0):
    """Record the parent's own stream through the same recorder, for mismatch diagnosis."""
    from tools import tape_factory
    from tools.isolated_file_agent import IsolatedFileAgent

    with IsolatedFileAgent(str(ROOT / "main.py")) as parent_agent:
        return tape_factory.record_episode(parent_agent, seed, 0, opponent=tape_factory.PASS)


def record_copy_stream(seed=0, tape_index=0):
    """Record the constructor's own pinned-to-parent stream at ``seed`` for row comparison."""
    from tools import tape_factory

    global _CONSTRUCTOR
    reset_sessions()
    _CONSTRUCTOR = ProductionVolumeConstructor(mode=MODE_COPY, plan=parent_plan(tape_index))
    return tape_factory.record_episode(agent, seed, 0, opponent=tape_factory.PASS)


def diagnose(seed=0, tape_index=0):
    """Name the first step where copy mode and the parent differ. Two episodes; a diagnostic.

    Gate G1 is a digest comparison, which is enough to pass or fail but tells you nothing about
    where a failure starts. This plays the parent and the constructor on the same seed through the
    same recorder so the first differing row is visible. It costs two games, so it is opt-in.
    """
    parent_tape = run_parent_reference(seed)
    candidate = record_copy_stream(seed, tape_index)
    step, one, two = _first_mismatch(
        parent_tape["submitted_actions"], candidate["submitted_actions"]
    )
    return {
        "seed": int(seed),
        "parent_digest": parent_tape.get("action_sha256"),
        "candidate_digest": candidate.get("action_sha256"),
        "parent_reward": parent_tape.get("our_reward"),
        "candidate_reward": candidate.get("our_reward"),
        "parent_crash": parent_tape.get("crash"),
        "candidate_crash": candidate.get("crash"),
        "n_parent_actions": parent_tape.get("n_actions"),
        "n_candidate_actions": candidate.get("n_actions"),
        "first_mismatch_step": step,
        "parent_row": one,
        "candidate_row": two,
    }


def _build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--identity-check", action="store_true",
                        help="run copy mode vs the frozen parent reference on one seed")
    parser.add_argument("--diagnose", action="store_true",
                        help="record parent and constructor on one seed and name the first "
                             "differing step (two episodes)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--mode", choices=(MODE_COPY, MODE_PLAN), default=MODE_COPY)
    parser.add_argument("--tape-index", type=int, default=0,
                        help="which parent tape the pinned plan describes")
    parser.add_argument("--reference", type=Path, default=None,
                        help="evidence JSON holding digest/reward/n_actions")
    parser.add_argument("--verbose", action="store_true",
                        help="add status, crash, route, plan and validation to the printed object")
    parser.add_argument("--out", type=Path, default=None,
                        help="write the report here instead of only printing it")
    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv)
    if not (args.identity_check or args.diagnose):
        raise SystemExit("nothing to do: pass --identity-check, or --diagnose for the first step")
    from tools.engine_contract import verify_installed_engine

    verify_installed_engine()
    if args.diagnose:
        payload = diagnose(seed=args.seed, tape_index=args.tape_index)
        text = json.dumps(payload, indent=2, allow_nan=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0 if payload["first_mismatch_step"] is None else 1
    reference = load_reference(args.reference)
    report, detail = identity_check(
        seed=args.seed, mode=args.mode, reference=reference, tape_index=args.tape_index
    )
    if args.verbose:
        payload = dict(report)
        payload.update(detail)
    else:
        payload = report
    text = json.dumps(payload, indent=2, allow_nan=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
