import math
from numbers import Real

from src.agent.constants import BOARD_SIZE, MARKET_BASE

INITIAL_REMAINING_OVERAGE = 60.0


def _remaining_overage(value, present=True):
    if not present:
        return INITIAL_REMAINING_OVERAGE
    try:
        out = float(value)
    except (TypeError, ValueError, OverflowError):
        return INITIAL_REMAINING_OVERAGE
    if not math.isfinite(out) or out < 0:
        return INITIAL_REMAINING_OVERAGE
    return out


def _safe_mapping(value):
    return value if isinstance(value, dict) else {}


def _safe_sequence(value):
    return value if isinstance(value, list) else []


def _safe_nonnegative_int(value, default=0):
    try:
        out = float(value)
    except (TypeError, ValueError, OverflowError):
        return default, False
    if not math.isfinite(out) or not out.is_integer() or out < 0:
        return default, False
    return int(out), True


def _safe_nonnegative_float(value, default=0.0, max_value=1e12):
    try:
        out = float(value)
    except (TypeError, ValueError, OverflowError):
        return default, False
    if not math.isfinite(out) or out < 0 or out > max_value:
        return default, False
    return out, True


def _economic_values_ok(mapping):
    if not isinstance(mapping, dict):
        return False
    for value in mapping.values():
        _out, ok = _safe_nonnegative_float(value)
        if not ok:
            return False
    return True


def _coordinate(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    coords = []
    for part in value:
        if isinstance(part, bool) or not isinstance(part, Real):
            return None
        number = float(part)
        if not math.isfinite(number) or not number.is_integer():
            return None
        coordinate = int(number)
        if not 0 <= coordinate < BOARD_SIZE:
            return None
        coords.append(coordinate)
    return tuple(coords)


class GameState:
    """Defensive normalization of the kaggriculture observation (DotDict/JSON)."""

    def __init__(self, obs):
        self.parse_warnings = []
        if isinstance(obs, dict):
            obs = obs
        else:
            try:
                obs = dict(obs)
                self.parse_warnings.append("observation_coerced")
            except (TypeError, ValueError):
                obs = {}
                self.parse_warnings.append("observation_not_mapping")

        self.player, player_ok = _safe_nonnegative_int(obs.get("player", 0))
        if not player_ok:
            self.parse_warnings.append("invalid_player")

        self.day, day_ok = _safe_nonnegative_int(obs.get("day", 0))
        self.hour, hour_ok = _safe_nonnegative_int(obs.get("hour", 0))
        # `step` is NOT a guaranteed observation key: the pinned engine emits it
        # only for seat 0, so seat 1 sees no `step` at all. Reading it with a
        # default of 0 makes an ABSENT key indistinguishable from a genuine
        # step 0, and the reconciliation block below would then overwrite the
        # real day/hour with divmod(0, 24) == (0, 0) -- freezing the agent at
        # day 0 hour 0 for the whole episode. Track presence separately and
        # derive step from day/hour when the key is absent.
        if isinstance(obs, dict) and "step" in obs:
            self.step, step_ok = _safe_nonnegative_int(obs.get("step"))
            step_present = True
        else:
            self.step, step_ok = 0, False
            step_present = False
        if not day_ok:
            self.parse_warnings.append("invalid_day")
        if not hour_ok or self.hour >= 24:
            self.hour = 0
            hour_ok = False
            self.parse_warnings.append("invalid_hour")
        if not step_ok and (not step_present) and day_ok and hour_ok:
            self.step = self.day * 24 + self.hour
            step_ok = True
        if not step_ok:
            self.parse_warnings.append("invalid_step")
        if step_ok:
            step_day, step_hour = divmod(self.step, 24)
            if day_ok and hour_ok and (self.day != step_day or self.hour != step_hour):
                self.parse_warnings.append("day_hour_step_mismatch")
            self.day = step_day
            self.hour = step_hour

        overage_present = "remainingOverageTime" in obs
        self.remaining_overage = _remaining_overage(
            obs.get("remainingOverageTime"), present=overage_present
        )
        if not overage_present:
            self.parse_warnings.append("missing_remaining_overage")
        else:
            try:
                overage = float(obs.get("remainingOverageTime"))
                overage_ok = math.isfinite(overage) and overage >= 0
            except (TypeError, ValueError, OverflowError):
                overage_ok = False
            if not overage_ok:
                self.parse_warnings.append("invalid_remaining_overage")
        self.farms = _safe_sequence(obs.get("farms"))
        if not self.farms:
            self.parse_warnings.append("missing_farms")
        self.farm = (
            self.farms[self.player]
            if player_ok
            and 0 <= self.player < len(self.farms)
            and isinstance(self.farms[self.player], dict)
            else {}
        )
        if not self.farm:
            self.parse_warnings.append("invalid_farm")
        self.private = _safe_mapping(obs.get("private"))
        self.market = _safe_mapping(obs.get("market"))
        self.town = _safe_mapping(obs.get("town"))
        for key, value in (
            ("private", self.private),
            ("market", self.market),
            ("town", self.town),
        ):
            if key not in obs or not isinstance(obs.get(key), dict):
                self.parse_warnings.append(f"missing_{key}")
        if self.farm:
            _money, money_ok = _safe_nonnegative_float(self.farm.get("money", 0))
            if not money_ok:
                self.parse_warnings.append("invalid_money")
        prices = self.market.get("prices", {})
        if prices is not None and not _economic_values_ok(prices):
            self.parse_warnings.append("invalid_market_prices")
        inventory = self.market.get("inventory", {})
        if inventory is not None and not _economic_values_ok(inventory):
            self.parse_warnings.append("invalid_market_inventory")
        self.parse_valid = not any(
            warning in self.parse_warnings
            for warning in (
                "observation_not_mapping",
                "invalid_player",
                "invalid_day",
                "invalid_hour",
                "invalid_step",
                "day_hour_step_mismatch",
                "missing_farms",
                "invalid_farm",
                "missing_private",
                "missing_market",
                "missing_town",
                "invalid_money",
                "invalid_market_prices",
                "invalid_market_inventory",
            )
        )

    # --- tile access ---
    def tile(self, x, y):
        tiles = self.farm.get("tiles", [])
        if (
            isinstance(tiles, list)
            and 0 <= y < len(tiles)
            and isinstance(tiles[y], list)
            and 0 <= x < len(tiles[y])
        ):
            return tiles[y][x]
        return "LOCKED"

    def quadrant_of(self, x, y):
        col = "W" if x < BOARD_SIZE // 2 else "E"
        row = "N" if y < BOARD_SIZE // 2 else "S"
        return f"{row}{col}"  # "NW", "NE", "SW", "SE"

    def in_quadrant(self, x, y, quad):
        return self.quadrant_of(x, y) == quad

    def is_unlocked(self, x, y):
        # Respect the observation instead of hardcoding NW. Once NE/SW/SE are
        # bought via BUY_LAND they appear in unlocked_quadrants and become
        # plantable automatically (no code change needed at expansion time).
        unlocked = self.farm.get("unlocked_quadrants", ["NW"])
        if not isinstance(unlocked, list):
            unlocked = ["NW"]
        return self.quadrant_of(x, y) in unlocked

    def opponent_farms(self):
        out = []
        for idx, farm in enumerate(self.farms):
            if idx != self.player and isinstance(farm, dict):
                out.append(farm)
        return out


    # --- units ---
    def unit_positions(self):
        farmer = self.farm.get("farmer")
        hands = self.farm.get("hands", [])
        out = []
        farmer_pos = _coordinate(farmer)
        if farmer_pos is None:
            if "invalid_farmer_position" not in self.parse_warnings:
                self.parse_warnings.append("invalid_farmer_position")
        else:
            out.append(farmer_pos)
        if not isinstance(hands, (list, tuple)):
            if "invalid_hands" not in self.parse_warnings:
                self.parse_warnings.append("invalid_hands")
            return out
        for h in hands:
            position = _coordinate(h)
            if position is not None:
                out.append(position)
            elif "invalid_hand_position" not in self.parse_warnings:
                self.parse_warnings.append("invalid_hand_position")
        return out

    # --- inventories ---
    def shed(self):
        return _safe_mapping(self.private.get("shed"))

    def seeds(self):
        return _safe_mapping(self.private.get("seeds"))

    def money(self):
        m = self.farm.get("money", 0)
        value, ok = _safe_nonnegative_float(m)
        return value if ok else 0.0

    def hires_today(self):
        """Hands already hired THIS day (env resets it at day rollover:868).

        The env prices the (n+1)-th hire of the day at fib(n) and exposes the
        counter verbatim in `observation.farms[i]` (kaggriculture.py:939), so a
        mid-morning top-up can price itself correctly instead of restarting the
        Fibonacci ladder at 1.
        """
        value, ok = _safe_nonnegative_int(self.farm.get("hires_today", 0))
        return value if ok else 0

    def hand_count(self):
        hands = self.farm.get("hands", []) or []
        try:
            return len(hands)
        except Exception:
            return 0

    def crop_count(self, crop):
        n = 0
        tiles = self.farm.get("tiles", [])
        if not isinstance(tiles, list):
            return 0
        for row in tiles:
            if not isinstance(row, list):
                continue
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "PLANT" and t.get("crop") == crop:
                    n += 1
        return n

    ANIMAL_STRUCTURES = ("COOP", "PASTURE")

    def animal_structures(self):
        """Return list of (x, y, tile) for COOP/PASTURE tiles. Defensive: any
        non-dict tile is skipped, so a schema drift never raises in ONLINE."""
        out = []
        tiles = self.farm.get("tiles", [])
        if not isinstance(tiles, list):
            return out
        for y, row in enumerate(tiles):
            if not isinstance(row, list):
                continue
            for x, t in enumerate(row):
                if isinstance(t, dict) and t.get("kind") in self.ANIMAL_STRUCTURES:
                    out.append((x, y, t))
        return out

    def occupied_animal_structures(self):
        """Return only animal structures that still contain a live animal.

        Empty coops/pastures remain visible through :meth:`animal_structures`
        for capacity- and placement-aware consumers, but herd-sized decisions
        should read this helper so escaped animals do not masquerade as live
        inventory.
        """
        return [
            (x, y, tile)
            for (x, y, tile) in self.animal_structures()
            if isinstance(tile, dict) and tile.get("animal")
        ]

    def shed_access_tiles(self):
        """Four inner-corner tiles around the shed (kaggriculture._shed_access_tiles)."""
        half = BOARD_SIZE // 2
        return [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]

    def is_shed_access(self, x, y):
        return (x, y) in self.shed_access_tiles()

    def farmer_inventory(self, idx=0):
        """Per-farmer backpack; kaggriculture stores it as private['inventories'][idx]
        (idx 0 = main farmer, hands appended). FEED/PLACE consume from here, so the
        unit must PICKUP from the shed before feeding/placing."""
        invs = self.unit_inventories()
        if idx < len(invs):
            return invs[idx]
        return {}

    def unit_inventories(self):
        """Every backpack, as the engine stores them. _drop_inventories_to_shed
        iterates private['inventories'] directly (kaggriculture.py:834) -- not
        farm['hands'] -- so INV-004 must size end-of-day inbound off THIS list.
        The two are kept in lockstep by _do_hire, but this one is authoritative."""
        invs = _safe_sequence(self.private.get("inventories"))
        return [i for i in invs if isinstance(i, dict)]

    def animals_in_backpack(self, species, idx=0):
        """Animals available to PLACE live in the per-farmer backpack (PICKUP'd
        from the shed after BUY_ANIMAL, which deposits the animal in private['shed'])."""
        return self.farmer_inventory(idx).get(species, 0)

    def is_animal_tile(self, x, y):
        t = self.tile(x, y)
        return isinstance(t, dict) and t.get("kind") in self.ANIMAL_STRUCTURES

    def price(self, item):
        """Current market quote for `item`, falling back to the base price.

        The observation carries market["prices"]; tests build fake states with
        an empty market dict, so we degrade to MARKET_BASE rather than raising.
        """
        prices = self.market.get("prices", {}) or {}
        if not isinstance(prices, dict):
            prices = {}
        try:
            p = prices.get(item)
        except AttributeError:
            p = None
        if p is None:
            return float(MARKET_BASE.get(item, 0))
        value, ok = _safe_nonnegative_float(p)
        return value if ok else float(MARKET_BASE.get(item, 0))

    def price_ratio(self, item):
        """Quote as a fraction of base price (1.0 == unglutted market)."""
        base = float(MARKET_BASE.get(item, 0))
        if base <= 0:
            return 1.0
        return self.price(item) / base

    def unlocked_shops(self):
        """Town shops unlocked so far this episode (online-readable, not seed-dependent)."""
        return list(self.town.get("unlocked_shops", []) or [])
