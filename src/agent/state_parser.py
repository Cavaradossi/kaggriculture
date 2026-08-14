from src.agent.constants import BOARD_SIZE, MARKET_BASE, TURNS_PER_DAY


class GameState:
    """Defensive normalization of the kaggriculture observation (DotDict/JSON)."""

    def __init__(self, obs):
        obs = obs if isinstance(obs, dict) else dict(obs)
        self.player = int(obs.get("player", 0))
        self.day = int(obs.get("day", 0))
        self.hour = int(obs.get("hour", 0))
        # ROBUST-STEP (audit 2026-08-14): `obs["step"]` is not reliably present
        # in every per-seat observation (seat-1 replay records omit it, leaving
        # it None). Trusting `obs.get("step", 0)` then silently zeroes the step,
        # which makes `opening_action` return `_DAY0[0]` (farmer PASS, hands [])
        # on EVERY turn and disables the entire unit scheduler -- and corrupts
        # the bootstrap/degrade/L0 gates that also read `state.step`. The
        # canonical step is `day*TURNS_PER_DAY + hour` (already used by
        # `policy._track_opponent`); prefer the authoritative field when it is a
        # real integer, otherwise derive it so a missing key can never no-op
        # the agent.
        raw_step = obs.get("step")
        if isinstance(raw_step, int):
            self.step = raw_step
        else:
            self.step = self.day * TURNS_PER_DAY + self.hour
        self.remaining_overage = float(obs.get("remainingOverageTime", 60.0))
        farms = obs.get("farms", []) or []
        self.farm = farms[self.player] if self.player < len(farms) else {}
        self.private = obs.get("private", {}) or {}
        self.market = obs.get("market", {}) or {}
        self.town = obs.get("town", {}) or {}

    # --- tile access ---
    def tile(self, x, y):
        tiles = self.farm.get("tiles", [])
        if 0 <= y < len(tiles) and 0 <= x < len(tiles[y]):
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
        return self.quadrant_of(x, y) in unlocked


    # --- units ---
    def unit_positions(self):
        farmer = self.farm.get("farmer")
        hands = self.farm.get("hands", []) or []
        out = [tuple(farmer)] if isinstance(farmer, (list, tuple)) else []
        for h in hands:
            if isinstance(h, (list, tuple)):
                out.append(tuple(h))
        return out

    # --- inventories ---
    def shed(self):
        return self.private.get("shed", {}) or {}

    def seeds(self):
        return self.private.get("seeds", {}) or {}

    def money(self):
        m = self.farm.get("money", 0)
        try:
            return float(m)
        except Exception:
            return 0.0

    def hires_today(self):
        """Hands already hired THIS day (env resets it at day rollover:868).

        The env prices the (n+1)-th hire of the day at fib(n) and exposes the
        counter verbatim in `observation.farms[i]` (kaggriculture.py:939), so a
        mid-morning top-up can price itself correctly instead of restarting the
        Fibonacci ladder at 1.
        """
        try:
            return max(0, int(self.farm.get("hires_today", 0) or 0))
        except Exception:
            return 0

    def hand_count(self):
        hands = self.farm.get("hands", []) or []
        try:
            return len(hands)
        except Exception:
            return 0

    def crop_count(self, crop):
        n = 0
        for row in self.farm.get("tiles", []):
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "PLANT" and t.get("crop") == crop:
                    n += 1
        return n

    ANIMAL_STRUCTURES = ("COOP", "PASTURE")

    def animal_structures(self):
        """Return list of (x, y, tile) for COOP/PASTURE tiles. Defensive: any
        non-dict tile is skipped, so a schema drift never raises in ONLINE."""
        out = []
        for y, row in enumerate(self.farm.get("tiles", [])):
            for x, t in enumerate(row):
                if isinstance(t, dict) and t.get("kind") in self.ANIMAL_STRUCTURES:
                    out.append((x, y, t))
        return out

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
        invs = self.private.get("inventories", []) or []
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
        try:
            p = prices.get(item)
        except AttributeError:
            p = None
        if p is None:
            return float(MARKET_BASE.get(item, 0))
        return float(p)

    def price_ratio(self, item):
        """Quote as a fraction of base price (1.0 == unglutted market)."""
        base = float(MARKET_BASE.get(item, 0))
        if base <= 0:
            return 1.0
        return self.price(item) / base

    def unlocked_shops(self):
        """Town shops unlocked so far this episode (online-readable, not seed-dependent)."""
        return list(self.town.get("unlocked_shops", []) or [])

