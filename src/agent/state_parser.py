from src.agent.constants import BOARD_SIZE


class GameState:
    """Defensive normalization of the kaggriculture observation (DotDict/JSON)."""

    def __init__(self, obs):
        obs = obs if isinstance(obs, dict) else dict(obs)
        self.player = int(obs.get("player", 0))
        self.day = int(obs.get("day", 0))
        self.hour = int(obs.get("hour", 0))
        self.step = int(obs.get("step", 0))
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

    def crop_count(self, crop):
        n = 0
        for row in self.farm.get("tiles", []):
            for t in row:
                if isinstance(t, dict) and t.get("kind") == "PLANT" and t.get("crop") == crop:
                    n += 1
        return n
