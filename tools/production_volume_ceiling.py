"""Gate G2 driver for CARD-PRODUCTION-VOLUME-CONSTRUCTION-20260923.

Zero Python-engine games. The measurement is: take a recorded reference trace for one screening
seed, materialise one constructed-layout arm's seat-0 action stream, replay it in the vendored C++
fastsim (`rollout.exe`) and read the final-cash line. The paired difference against the recorded
parent final for the same seed is one seed cluster; the mirrored seat is never a second sample.

What this file owns:
  * the decoder that is the documented inverse of ``tools/fastsim/export_trace.py`` (the encoder
    stays ``export_trace.enc_unit``/``enc_order`` and the writer stays
    ``fastsim_search.encode_turn``/``write_candidate``: there is exactly one encoder),
  * ``Belief``: a decision-time shadow of one seat's own state, advanced by the rows that were
    submitted to it. It exists to answer the question "what does the emitter see when no engine is
    running", and it is *not* the scorer,
  * ``--selfcheck``: the falsifiable test that the shadow is usable - the recorded parent's own
    WATER / HARVEST / FEED / CARE verbs must land where the shadow says a plant or an animal is.
    A shadow that fails this cannot support a layout claim,
  * ``--ceiling``: the frozen G2 measurement and its statistics.

Engine facts this file depends on are read from the pinned engine source
(kaggle_environments 1.32.7, kaggriculture.py) and stated inline; nothing here runs an episode.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import time
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
FASTSIM = HERE / "fastsim"
if str(FASTSIM) not in sys.path:
    sys.path.insert(0, str(FASTSIM))

import export_trace as et  # noqa: E402  the one encoder
import fastsim_search as fs  # noqa: E402  load_trace / encode_turn / write_candidate
import production_volume_constructor as pc  # noqa: E402

RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "production_volume_construction_20260923"
CEILING_DIR = RESULTS / "g2_ceiling"
SCRATCH = ROOT / ".research" / "g2_ceiling"
REFS = Path(fs.REFS)
ROLLOUT = Path(fs.ROLLOUT)

# The frozen gate: docs say +2000 per game mean with at least 11 of 16 clusters positive.
GATE_MEAN_GAIN = 2000.0
GATE_MIN_POSITIVE = 11
SCREENING_SEEDS = tuple(range(1900000, 1900016))

BOARD = 10
TPD = 24
N_ACTIONS = 719
SHED_TILES = ((4, 4), (5, 4), (4, 5), (5, 5))   # engine _shed_access_tiles(10), NWSE order
SPAWN = (4, 4)                                   # engine _default_spawn(10): first NW access tile
MOVES = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL",
            "FERTILIZER")

# Copied verbatim from the pinned engine source
# (kaggle_environments 1.32.7, envs/kaggriculture/kaggriculture.py, CROPS at line 11 and ANIMALS
# at line 21, file sha256 bc8a54879ef02c7e). They are literals rather than an import on purpose:
# this driver must be provably free of any engine call, and a contract test
# (tests/t0_contract/test_production_volume_ceiling.py) refuses to let these drift from the module.
CROPS = {
    "WHEAT":      {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "interval": 0,
                   "max_yield": 6, "ongoing": False},
    "CARROT":     {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "interval": 0,
                   "max_yield": 4, "ongoing": False},
    "TOMATO":     {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "interval": 1,
                   "max_yield": 4, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "interval": 2,
                   "max_yield": 4, "ongoing": True},
    "MELON":      {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "interval": 0,
                   "max_yield": 6, "ongoing": False},
}
ANIMALS = {
    "GOOSE": {"cost": 300, "structure": "COOP", "first_yield_day": 4, "interval": 1,
              "max_held": 4, "product": "EGG"},
    "COW":   {"cost": 400, "structure": "PASTURE", "first_yield_day": 8, "interval": 2,
              "max_held": 6, "product": "MILK"},
    "SHEEP": {"cost": 500, "structure": "PASTURE", "first_yield_day": 6, "interval": 3,
              "max_held": 6, "product": "WOOL"},
}
SHED_CAPACITY = 100


def _fib(n):
    """Same indexing as the engine: 1, 1, 2, 3, 5, 8 for n = 0..5."""
    a, b = 1, 1
    for _ in range(max(0, int(n))):
        a, b = b, a + b
    return a


def unit_triples(row):
    return [list(u or ["PASS"]) for u in [row.get("farmer") or ["PASS"],
                                          *(row.get("hands") or [])]]


# ---------------------------------------------------------------- encoded <-> action dicts


def dec_unit(triple):
    """Inverse of ``export_trace.enc_unit`` for the verbs a legal stream can carry."""
    op, arg, cnt = triple
    verb = et.OPS[op] if op < len(et.OPS) else "PASS"
    if verb == "PASS":
        return ["PASS"]
    if arg < len(et.ITEMS):
        return [verb, et.ITEMS[arg], cnt]
    return [verb]


def dec_order(triple):
    """Inverse of ``export_trace.enc_order``. An op-0 triple is the empty slot the recorded
    stream carries and order processing is position-sensitive, so it stays a placeholder."""
    op, item, cnt = triple
    if op == 0:
        return []
    if op in (1, 2):
        return [et.MOPS[op]]
    return [et.MOPS[op], et.ITEMS[item], cnt]


def rows_from_trace(trace, seat=0):
    rows = []
    for units, orders in (row[seat] for row in trace["turns"]):
        rows.append({"farmer": dec_unit(units[0]) if units else ["PASS"],
                     "hands": [dec_unit(u) for u in list(units)[1:]],
                     "market": [dec_order(t) for t in orders]})
    return rows


def encode_row(row):
    """Action dict -> (unit triples, order triples) with the shipped encoder."""
    units = [row.get("farmer") or ["PASS"], *(row.get("hands") or [])]
    return ([et.enc_unit(u) for u in units],
            [et.enc_order(o) for o in (row.get("market") or [])])


def roundtrip_is_exact(trace):
    """decode -> encode must give back the identical triples on both seats, or the substrate of
    this measurement is not the one the trace records."""
    for step, row in enumerate(trace["turns"]):
        for seat in (0, 1):
            units, orders = row[seat]
            acts = [dec_unit(u) for u in units]
            if [et.enc_unit(a) for a in acts] != list(units):
                return "units at step %d seat %d" % (step, seat)
            decoded = [dec_order(o) for o in orders]
            if [et.enc_order(o) for o in decoded] != list(orders):
                return "orders at step %d seat %d" % (step, seat)
    return None


def write_arm_stream(base, seat0_rows, out_path):
    """One candidate trace: this arm's seat-0 rows over the recorded seat-1 rows, with the
    recorded TRUTH carried through untouched.

    ``rollout.exe`` never reads TRUTH; it is preserved verbatim rather than rewritten so that
    every byte of the substrate that is not this arm's own contribution is the recorded game.
    ``fastsim_search.encode_turn`` writes the lines, so there is one encoder in this repository.
    """
    turns = []
    for step, row in enumerate(base["turns"]):
        units, orders = encode_row(seat0_rows[step])
        turns.append([(units, orders), row[1]])
    lines = ["%d %d" % (base["seed"], base["n"]), base["config"]]
    for row in turns:
        lines.extend(fs.encode_turn(row))
    lines.append("TRUTH")
    lines.extend(" ".join(str(v) for v in t) for t in base["truth"])
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out_path


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_rollout(paths, list_path=None):
    """Final cash per path, parsed exactly the way tools/fastsim_gate.py parses it."""
    paths = [str(p) for p in paths]
    list_path = Path(list_path or (SCRATCH / "_rollout_list.txt"))
    list_path.parent.mkdir(parents=True, exist_ok=True)
    list_path.write_text("\n".join(paths) + "\n", encoding="utf-8", newline="\n")
    raw = subprocess.run([str(ROLLOUT), str(list_path)], capture_output=True, timeout=600)
    text = raw.stdout.decode("utf-8", errors="replace")
    assert raw.returncode == 0, (raw.returncode, text[:200])
    finals, failed = {}, []
    for line in text.splitlines():
        toks = line.split()
        if not toks:
            continue
        if "LOAD_FAIL" in line:
            failed.append(line)
        elif len(toks) == 3:
            finals[toks[0]] = (int(toks[1]), int(toks[2]))
    assert not failed, failed[:3]
    assert len(finals) == len(paths), (len(finals), len(paths), text[:200])
    return finals


# --------------------------------------------------------------------------- shadow state


def _new_plant(crop, day):
    spec = CROPS[crop]
    return {"kind": "PLANT", "crop": crop, "planted_day": day, "watered_today": False,
            "consecutive_unwatered": 1, "yield_units": 0 if spec["ongoing"] else 1,
            "max_lifespan_step": -1 if spec["ongoing"] else (day + spec["max_yield_day"] + 1) * TPD,
            "fertilized_until_day": -1}


class Belief:
    """One seat's decision-time state, advanced by the rows submitted to it.

    Mirrors the pinned engine's own rules for the fields an agent may see: movement (locked tiles
    passable, board edge blocking), the shed-adjacent DROP/PICKUP/PLACE guards, PLANT needing an
    empty unlocked tile plus a seed, the same-crop atomic seed drop, the daily refresh that weeds a
    plant after two unwatered dawns and wipes hands and field inventories, ``_spawn_hand``'s
    least-occupied shed-tile choice, the fibonacci hire and the frozen land order.

    Two deliberate limits, both stated wherever a number is reported:
      * weeds are *not* spawned here. The engine draws them from ``random.Random`` shared across
        both farms, so reproducing them needs the opponent's whole tile state, which a decision-time
        shadow must not read. A plan therefore clears with DIG before it establishes;
      * money and market inventory are the recorded parent's path. The arm's orders are priced
        against it, which is what a fixed-tape commitment is.
    """

    def __init__(self, money_path=None, prices=None, shops=(), board=BOARD, starting_money=3000):
        self.board = board
        self.tiles = [[(None if pc.quadrant_of(x, y, board) == "NW" else "LOCKED")
                       for x in range(board)] for y in range(board)]
        self.pos = [list(SPAWN)]
        self.seeds = {crop: 0 for crop in CROPS}
        self.shed = {item: 0 for item in PRODUCTS}
        self.inv = [{}]
        self.money = float(starting_money)
        self.money_path = money_path
        self.prices_source = prices
        self.prices = dict(prices[0]) if prices else {item: 0 for item in PRODUCTS}
        self.shops = list(shops or [])
        self.hires_today = 0
        self.unlocked = ["NW"]
        self.step = 0
        self.land_buys = 0
        self.events = []          # (step, kind, detail) for the census the card asks for
        self.spend_delta = 0.0    # what the plan on top of the recorded stream has already cost
        self.plan_tiles = set()   # tiles the arm established: their output is the incremental stock
        self.extra = {}           # realised incremental harvest units per product, arm-owned tiles
        self.quoted = {}          # how much of it has already been put on the market

    # -- observation view -------------------------------------------------------------

    def quotable(self):
        """Incremental product the arm harvested and has not yet quoted for sale."""
        return {item: self.extra.get(item, 0) - self.quoted.get(item, 0)
                for item in set(list(self.extra) + list(self.quoted))
                if self.extra.get(item, 0) - self.quoted.get(item, 0) > 0}

    def note_quoted(self, row):
        """Close out what this turn's row actually carried, so a quote is not counted twice."""
        for order in (row.get("market") or []):
            if order and order[0] == "SELL" and len(order) > 1 and order[1] in self.extra:
                self.quoted[order[1]] = max(self.quoted.get(order[1], 0), self.extra[order[1]])

    def observation(self):
        farm = {"money": int(self.money), "tiles": self.tiles, "farmer": list(self.pos[0]),
                "hands": [list(p) for p in self.pos[1:]],
                "unlocked_quadrants": list(self.unlocked), "hires_today": self.hires_today}
        return {
            "step": self.step, "player": 0, "day": self.step // TPD, "hour": self.step % TPD,
            "farms": [farm, dict(farm)],
            "private": {"shed": dict(self.shed), "seeds": dict(self.seeds),
                        "inventories": [dict(i) for i in self.inv]},
            "market": {"prices": dict(self.prices), "inventory": {}},
            "town": {"unlocked_shops": list(self.shops)},
        }

    def tile(self, at):
        x, y = at
        if not (0 <= x < self.board and 0 <= y < self.board):
            return "OFFBOARD"
        return self.tiles[y][x]

    # -- one turn ---------------------------------------------------------------------

    def advance(self, row, base_row=None):
        """Unit phase, then market phase, then the tail of the turn, as the engine orders them.

        ``base_row`` marks which market orders this turn's plan added on top of the recorded
        stream: their cost is carried as a delta the next turn's money must respect, because the
        engine never lets a farm go negative and simply swallows the buy it cannot pay for.
        """
        day = self.step // TPD
        self.money = float(self.money_path[self.step]) - self.spend_delta if self.money_path \
            else self.money
        if self.step % TPD == 0:
            self.hires_today = 0
        if self.prices_source and self.step < len(self.prices_source):
            self.prices = dict(self.prices_source[self.step])
        units = [row.get("farmer") or ["PASS"], *(row.get("hands") or [])]
        demand = {}
        for act in units:
            if isinstance(act, (list, tuple)) and len(act) >= 2 and act[0] == "PLANT":
                demand[act[1]] = demand.get(act[1], 0) + 1
        blocked = {crop for crop, n in demand.items() if n > self.seeds.get(crop, 0)}
        for idx, act in enumerate(units):
            self._unit(idx, list(act) if act else ["PASS"], day, blocked)
        incremental = []
        if base_row is not None:
            incremental = list((row.get("market") or []))[len(base_row.get("market") or []):]
        self._market(row.get("market") or [], incremental=incremental)
        if (self.step + 1) % TPD == 0:
            self._dawn(day)
        self.step += 1

    def _unit(self, idx, act, day, blocked):
        if idx >= len(self.pos):
            return                      # no such unit today: the engine drops the row
        op = act[0] if act else "PASS"
        if op == "PLANT" and (len(act) > 1 and act[1] in blocked):
            # the engine turns every same-crop PLANT of this turn into PASS when the turn's demand
            # exceeds the seeds on hand; the turn is still consumed
            self.events.append((self.step, "plant_dropped", (idx, tuple(self.pos[idx]))))
            return
        x, y = self.pos[idx]
        if op in MOVES:
            dx, dy = MOVES[op]
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.board and 0 <= ny < self.board:
                self.pos[idx] = [nx, ny]
            return
        if op == "PASS" or not op:
            return
        tile = self.tiles[y][x]
        if op in ("DROP", "PICKUP"):
            if (x, y) not in SHED_TILES:
                return
            self._shed_op(idx, op, act)
            return
        if op == "PLACE":
            # the engine resolves the animal branch of PLACE before the shed-adjacency guard,
            # because a pasture is never a shed tile; only the shed-drop half is guarded
            self._shed_op(idx, op, act)
            return
        if tile == "LOCKED":
            return
        inv = self.inv[idx]
        if op == "PLANT":
            crop = act[1] if len(act) > 1 else None
            if crop not in self.seeds or tile is not None or self.seeds[crop] <= 0:
                self.events.append((self.step, "plant_noop", (idx, (x, y))))
                return
            self.seeds[crop] -= 1
            self.tiles[y][x] = _new_plant(crop, day)
            self.events.append((self.step, "planted", (crop, (x, y), idx)))
            return
        if op == "WATER":
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT" or tile["watered_today"]:
                self.events.append((self.step, "water_miss", (idx, (x, y))))
                return
            tile["watered_today"] = True
            spec = CROPS[tile["crop"]]
            if not spec["ongoing"]:
                age = day - tile["planted_day"]
                start = (spec["max_yield_day"] + 1) // 2
                if start <= age <= spec["max_yield_day"]:
                    bonus = 2 if tile["fertilized_until_day"] >= day else 1
                    tile["yield_units"] = min(spec["max_yield"], tile["yield_units"] + bonus)
            return
        if op == "HARVEST":
            if not isinstance(tile, dict) or tile.get("yield_units", 0) <= 0:
                self.events.append((self.step, "harvest_miss", (idx, (x, y))))
                return
            if tile.get("kind") == "PLANT":
                spec = CROPS[tile["crop"]]
                if day - tile["planted_day"] < spec["first_yield_day"]:
                    self.events.append((self.step, "harvest_miss", (idx, (x, y))))
                    return
                units = tile["yield_units"]
                tile["yield_units"] = 0
                inv[tile["crop"]] = inv.get(tile["crop"], 0) + units
                if not spec["ongoing"]:
                    self.tiles[y][x] = None
                self._credit(tile["crop"], units, (x, y))
                self.events.append((self.step, "harvested", (tile["crop"], units, (x, y))))
            elif "animal" in tile:
                units = tile["yield_units"]
                tile["yield_units"] = 0
                product = ANIMALS[tile["animal"]]["product"]
                inv[product] = inv.get(product, 0) + units
                self._credit(product, units, (x, y))
                self.events.append((self.step, "harvested", (product, units, (x, y))))
            return
        if op == "FERTILIZE":
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                return
            if inv.get("FERTILIZER", 0) < 1:
                return
            inv["FERTILIZER"] -= 1
            if inv["FERTILIZER"] == 0:
                del inv["FERTILIZER"]
            tile["fertilized_until_day"] = max(tile.get("fertilized_until_day", -1), day + 2)
            return
        if op == "DIG":
            if tile is None or (isinstance(tile, dict) and "animal" in tile):
                return
            self.tiles[y][x] = None
            self.events.append((self.step, "dug", (x, y)))
            return
        if op in ("BUILD_COOP", "BUILD_PASTURE"):
            if tile is not None:
                self.events.append((self.step, "build_miss", (idx, (x, y))))
                return
            self.tiles[y][x] = {"kind": op.split("_")[1]}
            self.events.append((self.step, "built", (op, (x, y))))
            return
        if op in ("FEED", "CARE", "COLLECT_FERTILIZER"):
            if not (isinstance(tile, dict) and "animal" in tile):
                self.events.append((self.step, "animal_miss", (op, idx, (x, y))))
                return
            if op == "FEED":
                if tile.get("fed_today") or inv.get("WHEAT", 0) < 1:
                    return
                inv["WHEAT"] -= 1
                if inv["WHEAT"] == 0:
                    del inv["WHEAT"]
                tile["fed_today"] = True
            elif op == "CARE":
                tile["cared_today"] = True
            else:
                if tile.get("fertilizer_available"):
                    tile["fertilizer_available"] = False
                    inv["FERTILIZER"] = inv.get("FERTILIZER", 0) + 1
            return

    def _shed_op(self, idx, op, act):
        inv = self.inv[idx]
        if op == "DROP":
            for item in list(inv):
                room = max(0, 100 - sum(self.shed.values()))
                take = min(max(0, int(inv[item])), room)
                if take > 0:
                    self.shed[item] = self.shed.get(item, 0) + take
                del inv[item]
            return
        if op == "PICKUP":
            item = act[1] if len(act) > 1 else None
            n = int(act[2]) if len(act) > 2 else 1
            if item not in self.shed or n <= 0:
                return
            n = min(n, self.shed[item])
            if n <= 0:
                return
            self.shed[item] -= n
            inv[item] = inv.get(item, 0) + n
            return
        item = act[1] if len(act) > 1 else None
        x, y = self.pos[idx]
        tile = self.tiles[y][x]
        if (item in ANIMALS and isinstance(tile, dict)
                and tile.get("kind") == ANIMALS[item]["structure"]
                and "animal" not in tile):
            if inv.get(item, 0) >= 1:
                inv[item] -= 1
                if inv[item] == 0:
                    del inv[item]
                self.tiles[y][x] = _new_animal(item, self.step // TPD)
                self.events.append((self.step, "animal_placed", (item, (x, y))))
            return
        if (x, y) not in SHED_TILES:
            return
        n = int(act[2]) if len(act) > 2 else 1
        if n <= 0 or inv.get(item, 0) <= 0:
            return
        n = min(n, inv[item], max(0, 100 - sum(self.shed.values())))
        if n <= 0:
            return
        inv[item] -= n
        if inv[item] == 0:
            del inv[item]
        self.shed[item] = self.shed.get(item, 0) + n

    def _market(self, orders, incremental=()):
        """Process the turn's orders, then charge the plan's own share of the spend to the delta.

        ``money`` is re-read from the recording every turn, so an incremental buy would otherwise
        be free in the shadow and the emitter would keep quoting plants for seeds the real engine
        silently refused to sell.
        """
        incremental = [list(o) for o in incremental if o]
        for order in orders:
            if not order:
                continue
            op = order[0]
            if op == "HIRE":
                cost = _fib(self.hires_today)
                if self.money < cost:
                    self.events.append((self.step, "hire_rejected", cost))
                    continue
                self.money -= cost
                self.hires_today += 1
                self.pos.append(list(self._spawn()))
                self.inv.append({})
            elif op == "BUY_LAND":
                if self.land_buys >= len(pc.PINNED_LAND_PRICES):
                    continue
                price = pc.PINNED_LAND_PRICES[self.land_buys]
                if self.money < price:
                    self.events.append((self.step, "land_rejected", price))
                    continue
                self.money -= price
                self.land_buys += 1
                quadrant = pc.PINNED_LAND_ORDER[self.land_buys - 1]
                self.unlocked.append(quadrant)
                for y in range(self.board):
                    for x in range(self.board):
                        if pc.quadrant_of(x, y, self.board) == quadrant and self.tiles[y][x] == "LOCKED":
                            self.tiles[y][x] = None
            elif op == "BUY_SEED":
                price = CROPS.get(order[1], {}).get("seed") if len(order) > 1 else None
                if price is None:
                    continue
                for _ in range(max(0, int(order[2]))):
                    if self.money < price:
                        break
                    self.money -= price
                    self.seeds[order[1]] = self.seeds.get(order[1], 0) + 1
            elif op == "BUY_ANIMAL":
                spec = ANIMALS.get(order[1]) if len(order) > 1 else None
                if spec is None:
                    continue
                for _ in range(max(0, int(order[2]))):
                    if self.money < spec["cost"] or sum(self.shed.values()) >= SHED_CAPACITY:
                        break
                    self.money -= spec["cost"]
                    self.shed[order[1]] = self.shed.get(order[1], 0) + 1
            elif op == "BUY_PRODUCT":
                price = int(self.prices.get(order[1], 0)) if len(order) > 1 else 0
                for _ in range(max(0, int(order[2]))):
                    if self.money < price or sum(self.shed.values()) >= SHED_CAPACITY:
                        break
                    self.money -= price
                    self.shed[order[1]] = self.shed.get(order[1], 0) + 1
            elif op == "SELL":
                price = int(self.prices.get(order[1], 0)) if len(order) > 1 else 0
                for _ in range(max(0, int(order[2]))):
                    if self.shed.get(order[1], 0) <= 0:
                        break
                    self.shed[order[1]] -= 1
                    self.money += price
        self._arm_spend(incremental)

    def _arm_spend(self, incremental):
        """What the plan's own orders would cost at pinned prices, charged whether or not the
        shadow could pay for them this turn: the delta is a promise to the next turn, not a claim
        that the order filled. Under-charging it would let an arm quote an endless season of seeds.
        """
        for order in incremental:
            op = order[0]
            if op == "BUY_SEED" and len(order) > 1:
                self.spend_delta += CROPS.get(order[1], {}).get("seed", 0) * max(0, int(order[2]))
            elif op == "BUY_ANIMAL" and len(order) > 1:
                self.spend_delta += ANIMALS.get(order[1], {}).get("cost", 0) * max(0, int(order[2]))
            elif op == "HIRE":
                self.spend_delta += _fib(self.hires_today)
            elif op == "BUY_LAND" and self.land_buys < len(pc.PINNED_LAND_PRICES):
                self.spend_delta += pc.PINNED_LAND_PRICES[self.land_buys]

    def _credit(self, item, units, at):
        """Harvest on a tile this plan established is the arm's own incremental volume.

        It is what the arm is allowed to sell on top of the recorded stream: quoting the whole
        shed would reach into the parent's stock and price the re-quantitying surface a dozen
        earlier cards already measured.
        """
        if at in self.plan_tiles:
            self.extra[item] = self.extra.get(item, 0) + int(units)

    def _spawn(self):
        occupants = {tile: 0 for tile in SHED_TILES}
        for pos in self.pos:
            if tuple(pos) in occupants:
                occupants[tuple(pos)] += 1
        best = sorted(occupants.items(), key=lambda kv: (kv[1], list(SHED_TILES).index(kv[0])))
        return best[0][0]

    def _dawn(self, day):
        for y in range(self.board):
            for x in range(self.board):
                tile = self.tiles[y][x]
                if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                    if tile["watered_today"]:
                        tile["consecutive_unwatered"] = 0
                    else:
                        tile["consecutive_unwatered"] += 1
                    tile["watered_today"] = False
                    if tile["consecutive_unwatered"] >= 2:
                        self.tiles[y][x] = {"kind": "WEED"}
                        self.events.append(((day + 1) * TPD, "weed_over", (x, y)))
                        continue
                    spec = CROPS[tile["crop"]]
                    if spec["ongoing"]:
                        next_day = day + 1
                        since = next_day - tile["planted_day"] - spec["first_yield_day"]
                        if since >= 0 and since % spec["interval"] == 0:
                            count = since // spec["interval"] + 1
                            if count <= spec["max_yield"]:
                                fert = tile.get("fertilized_until_day", -1) >= day
                                tile["yield_units"] = min(spec["max_yield"],
                                                          tile["yield_units"] + (2 if fert else 1))
                                if count == spec["max_yield"]:
                                    tile["max_lifespan_step"] = (next_day + 1) * TPD
                elif isinstance(tile, dict) and "animal" in tile:
                    tile["consecutive_unfed"] = 0 if tile.get("fed_today") else \
                        tile.get("consecutive_unfed", 0) + 1
                    if tile["consecutive_unfed"] >= 2:
                        self.tiles[y][x] = {"kind": ANIMALS[tile["animal"]]["structure"]}
                        continue
                    spec = ANIMALS[tile["animal"]]
                    next_day = day + 1
                    since = next_day - tile["placed_day"] - spec["first_yield_day"]
                    if since >= 0 and since % spec["interval"] == 0:
                        bonus = tile.pop("pending_care_bonus", 0) if tile.get("fed_today") else 0
                        tile["yield_units"] = min(spec["max_held"],
                                                  tile["yield_units"] + 1 + bonus)
                        tile["pending_care_bonus"] = 0
                    if tile.get("cared_today") and tile.get("fed_today"):
                        tile["pending_care_bonus"] = tile.get("pending_care_bonus", 0) + 1
                    tile["fertilizer_available"] = True
                    tile["fed_today"] = False
                    tile["cared_today"] = False
        for inv in self.inv:
            for item in list(inv):
                room = max(0, 100 - sum(self.shed.values()))
                take = min(max(0, int(inv[item])), room)
                if take > 0:
                    self.shed[item] = self.shed.get(item, 0) + take
                del inv[item]
        self.pos = [list(SPAWN)]
        self.hires_today = 0


def _new_animal(animal, day):
    spec = ANIMALS[animal]
    return {"kind": spec["structure"], "animal": animal, "placed_day": day, "yield_units": 0,
            "consecutive_unfed": 0, "fed_today": False, "cared_today": False,
            "fertilizer_available": False, "pending_care_bonus": 0}


# ------------------------------------------------------------------- census (no engine)


def walk(seed, rows=None, trace=None):
    """Advance the shadow over one recorded stream and record what each unit did where."""
    if trace is None:
        trace = fs.load_trace(str(REFS / ("ref_%d.txt" % seed)))
    if rows is None:
        rows = rows_from_trace(trace, 0)
    money = [t[0] for t in trace["truth"]]
    belief = Belief(money_path=money)
    touched = {}
    idle = {}
    per_worker = {}
    for step, row in enumerate(rows):
        units = unit_triples(row)
        for idx, act in enumerate(units):
            verb = act[0] or "PASS"
            pos = tuple(belief.pos[idx]) if idx < len(belief.pos) else None
            stats = per_worker.setdefault(idx, {"verbs": {}, "idle": 0, "positions": {}})
            stats["verbs"][verb] = stats["verbs"].get(verb, 0) + 1
            if pos is None:
                continue
            if verb in ("PLANT", "BUILD_COOP", "BUILD_PASTURE", "WATER", "HARVEST", "FEED",
                        "CARE", "COLLECT_FERTILIZER", "DIG", "FERTILIZE", "PLACE"):
                touched[pos] = touched.get(pos, 0) + 1
            if verb == "PASS":
                stats["idle"] += 1
                stats["positions"][pos] = stats["positions"].get(pos, 0) + 1
                idle[pos] = idle.get(pos, 0) + 1
        belief.advance(row)
    return {"trace": trace, "rows": rows, "belief": belief, "touched": touched, "idle": idle,
            "per_worker": per_worker}


def census(seeds):
    """What the frozen tape leaves unworked, and which unit is standing there doing nothing.

    ``unworked`` is the set of tiles no verb of the recorded parent fires on in *any* of the seeds.
    Those are the tiles a constructed layout can claim without displacing a single unit of the
    parent's own work, which is what keeps this ceiling off the re-timing surface ten earlier cards
    already priced. ``idle_turns_on_unworked`` then counts the turns a unit spends standing on one
    of those tiles passing, i.e. capacity the tape leaves in place with nothing to do.
    """
    all_tiles = {(x, y) for y in range(BOARD) for x in range(BOARD)}
    touched = set()
    idle_total = {}
    workers = {}
    for seed in seeds:
        outcome = walk(seed)
        touched |= set(outcome["touched"])
        for pos, count in outcome["idle"].items():
            idle_total[pos] = idle_total.get(pos, 0) + count
        for idx, stats in sorted(outcome["per_worker"].items()):
            bucket = workers.setdefault(idx, {"idle": 0, "unit_turns": 0, "positions": {}})
            bucket["idle"] += stats["idle"]
            bucket["unit_turns"] += sum(stats["verbs"].values())
            for pos, count in stats["positions"].items():
                bucket["positions"][pos] = bucket["positions"].get(pos, 0) + count
    unworked = sorted(all_tiles - touched, key=lambda pt: (pt[1], pt[0]))
    unworked_set = set(unworked)
    free = {pos: count for pos, count in idle_total.items() if pos in unworked_set}
    ranked = sorted(free.items(), key=lambda kv: (-kv[1], kv[0][1], kv[0][0]))
    by_worker = {}
    for idx, stats in sorted(workers.items()):
        on_free = sorted(((pos, count) for pos, count in stats["positions"].items()
                          if pos in unworked_set), key=lambda kv: (-kv[1], kv[0][1], kv[0][0]))
        by_worker[str(idx)] = {"idle": stats["idle"], "unit_turns": stats["unit_turns"],
                               "idle_on_unworked": sum(c for _, c in on_free),
                               "top": [[list(pos), count] for pos, count in on_free[:6]]}
    return {"seeds": list(seeds), "n_unworked_tiles": len(unworked),
            "unworked_tiles": [list(pt) for pt in unworked],
            "idle_turns_total": sum(idle_total.values()),
            "idle_turns_on_unworked": sum(free.values()),
            "idle_on_unworked_ranked": [[list(pos), count] for pos, count in ranked[:40]],
            "by_worker": by_worker}




# --------------------------------------------------------------------------- fail closed


def missing_reference_traces(seeds):
    """Every requested seed must have a recorded reference trace whose audited sha256 is on file.

    Comparing an arm against nothing would print a number anyway, so this refuses the run and names
    the recording command instead, the way tools/fastsim_gate.py does for its own bootstrap
    dependencies. The manifest hash is checked because the trace *is* the parent arm of the pair.
    """
    manifest_path = REFS / "refs_manifest.json"
    manifest = {}
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems = []
    if not ROLLOUT.is_file():
        problems.append("%s is missing  ->  g++ -O2 -std=c++17 rollout.cpp -o rollout.exe "
                        "(tools/fastsim/NOTICE.md)" % ROLLOUT)
    for seed in seeds:
        path = REFS / ("ref_%d.txt" % seed)
        if not path.is_file():
            problems.append("reference trace %s missing  ->  PYTHONHASHSEED=0 python "
                            "tools/fastsim_record_refs.py --band %s %s" % (path.name, seed, seed))
            continue
        row = manifest.get(str(seed))
        if row is None:
            problems.append("seed %s has no row in %s, so its trace has no audited hash"
                            % (seed, manifest_path.name))
            continue
        recorded = sha256_file(path)
        if recorded != row.get("sha256"):
            problems.append("seed %s trace hash %s does not match the audited manifest %s"
                            % (seed, recorded[:16], str(row.get("sha256"))[:16]))
    return problems


def require_traces(seeds):
    problems = missing_reference_traces(seeds)
    if problems:
        raise SystemExit("G2 ceiling cannot run:\n  " + "\n  ".join(problems))


# --------------------------------------------------------------------------- materialise


def plan_tiles(plan):
    return {tuple(placement.at) for placement in plan.placements
            if placement.at is not None and not placement.parent_backed}


def materialise(seed, arm_name, trace=None, base_rows=None):
    """Drive the plan emitter over the shadow for one seed and return its 719-row stream.

    The emitter is ``production_volume_constructor.plan_row``, the same callable the online path
    uses; only its observation is supplied by the shadow rather than by an episode. The parent's
    repairs are not re-applied here: the recorded stream this arm rides on already carries them,
    and a second pass would price a repair twice.
    """
    if trace is None:
        trace = fs.load_trace(str(REFS / ("ref_%d.txt" % seed)))
    if base_rows is None:
        base_rows = rows_from_trace(trace, 0)
    money = [t[0] for t in trace["truth"]]
    plan = pc.plan_for_arm(arm_name)
    facts = pc.PlanFacts(step=pc.LAND_STEP, money=int(money[pc.LAND_STEP]), board_size=BOARD,
                         tiles=None, unlocked_quadrants=("NW", "NE", "SW"))
    try:
        constructor = pc.ProductionVolumeConstructor(
            mode=pc.MODE_PLAN, plan=plan, costs=pc.Costs(), facts=facts, base_rows=base_rows,
            tapes=[], arm_name=arm_name)
    except pc.PlanRejected as rejected:
        # the plan cannot be funded on this seed's own cash curve: measure the identity stream and
        # say so, rather than dropping the cluster and quietly shrinking the denominator
        census = {"plan_rejected": list(rejected.reasons), "changed_steps": 0, "directives": {},
                  "incremental_harvest": {}, "incremental_quoted": {}, "plan_spend": 0,
                  "hires_submitted_by_plan": 0, "belief_money_final": int(money[-1])}
        return [deepcopy(row) for row in base_rows], base_rows, census
    belief = Belief(money_path=money)
    belief.plan_tiles = plan_tiles(plan)
    state = parent_day_state()
    rows = []
    for step in range(N_ACTIONS):
        observation = belief.observation()
        row = constructor.plan_row(observation, state, step, plan_stock=belief.quotable())
        belief.note_quoted(row)
        belief.advance(row, base_row=base_rows[step])
        rows.append(row)
    census = {
        "changed_steps": sum(1 for step, (one, two) in enumerate(zip(base_rows, rows))
                             if one != two),
        "directives": _directive_census(belief),
        "incremental_harvest": dict(sorted(belief.extra.items())),
        "incremental_quoted": dict(sorted(belief.quoted.items())),
        "plan_spend": int(belief.spend_delta),
        "hires_submitted_by_plan": 0,
        "belief_money_final": int(belief.money),
    }
    return rows, base_rows, census


def parent_day_state():
    return pc.parent.DayState()


def _directive_census(belief):
    counts = {}
    for _step, kind, _detail in belief.events:
        if kind in ("planted", "harvested", "built", "dug", "weed_over", "plant_dropped",
                    "plant_noop", "water_miss", "harvest_miss", "land_rejected",
                    "hire_rejected"):
            counts[kind] = counts.get(kind, 0) + 1
    return counts


def diff_against_base(base_rows, rows, limit=40):
    """Where the arm differs from the recorded parent, with the first ``limit`` rows inline."""
    changed = [(step, base_rows[step], rows[step]) for step in range(len(base_rows))
               if base_rows[step] != rows[step]]
    verbs = {}
    for _step, _one, two in changed:
        for act in [two["farmer"], *(two.get("hands") or [])]:
            verb = act[0] if act else "PASS"
            verbs[verb] = verbs.get(verb, 0) + 1
    return {"n_changed_steps": len(changed),
            "first_changes": [[step, one, two] for step, one, two in changed[:limit]],
            "changed_step_list": [step for step, _one, _two in changed][:400],
            "arm_verb_mix_on_changed_steps": dict(sorted(verbs.items()))}


# ----------------------------------------------------------------------------- statistics

# Student t for a one-sided 95% bound, by degrees of freedom. Standard table, spelled out because
# this driver may not add a dependency and a normal-approximation bound would be optimistic at n=16.
T_ONE_SIDED_95 = {1: 6.3138, 2: 2.9200, 3: 2.3534, 4: 2.1318, 5: 2.0150, 6: 1.9432, 7: 1.8946,
                  8: 1.8595, 9: 1.8331, 10: 1.8125, 11: 1.7959, 12: 1.7823, 13: 1.7709,
                  14: 1.7613, 15: 1.7531, 16: 1.7459, 17: 1.7396, 18: 1.7341, 19: 1.7291,
                  20: 1.7247, 21: 1.7207, 22: 1.7171, 23: 1.7139, 24: 1.7109, 25: 1.7081,
                  26: 1.7056, 27: 1.7033, 28: 1.7011, 29: 1.6991, 30: 1.6973}


def paired_statistics(differences):
    """Mean, sample sd, standard error and a one-sided 95% lower bound over seed clusters."""
    values = [float(d) for d in differences]
    n = len(values)
    if n < 2:
        raise ValueError("a paired statistic needs at least two clusters, got %d" % n)
    mean = statistics.fmean(values)
    sd = statistics.stdev(values)
    se = sd / math.sqrt(n)
    t = T_ONE_SIDED_95.get(n - 1)
    if t is None:
        raise ValueError("no tabulated t for %d degrees of freedom" % (n - 1))
    return {"n_clusters": n, "mean_gain": round(mean, 1), "sd": round(sd, 1), "se": round(se, 1),
            "t_one_sided_95": t, "lower_bound_95_one_sided": round(mean - t * se, 1),
            "positive_clusters": sum(1 for v in values if v > 0),
            "negative_clusters": sum(1 for v in values if v < 0),
            "zero_clusters": sum(1 for v in values if v == 0)}


_argv = list(sys.argv)          # set from main(): the row must name the command that produced it


def run_ceiling(seeds, arms, keep_streams=False, argv=None):
    """The frozen G2 measurement: one paired fastsim rollout per arm per recorded seed cluster."""
    require_traces(seeds)
    global _argv
    _argv = list(argv or sys.argv)
    CEILING_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    captured = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    paths, index, per_seed = {}, [], {}
    for seed in seeds:
        trace = fs.load_trace(str(REFS / ("ref_%d.txt" % seed)))
        mismatch = roundtrip_is_exact(trace)
        assert mismatch is None, "trace %d does not round-trip through the encoder: %s" % (
            seed, mismatch)
        base_rows = rows_from_trace(trace, 0)
        per_seed[seed] = {"trace": trace, "base_rows": base_rows,
                          "parent_final": int(trace["truth"][-1][0]),
                          "mirror_final": int(trace["truth"][-1][1]), "arms": {}}
        for arm in arms:
            rows, _base, census = materialise(seed, arm, trace=trace, base_rows=base_rows)
            path = write_arm_stream(trace, rows, SCRATCH / ("%s_%d.txt" % (arm, seed)))
            paths.setdefault(arm, []).append(str(path))
            index.append((arm, seed, str(path), census, rows))
    finals = run_rollout([str(path) for paths_ in paths.values() for path in paths_])
    out = {"captured_at_utc": captured, "seeds": list(seeds), "arms": {},
           "command": "PYTHONHASHSEED=0 " + " ".join(_argv),
           "engine": "kaggle_environments 1.32.7, source sha256 "
                     "bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e",
           "engine_episodes_run": 0,
           "evaluator": "tools/fastsim/rollout.exe final-cash line, parsed as "
                        "tools/fastsim_gate.py parses it",
           "sim_binary_sha256": sha256_file(ROLLOUT),
           "driver_sha256": sha256_file(Path(__file__)),
           "constructor_sha256": sha256_file(Path(pc.__file__)),
           "cost_source": pc.Costs().source,
           "truth_section": "copied from the recorded trace for every candidate, unmodified",
           "identity_probe": {
               "arm": pc.ARM_PROBE,
               "meaning": "the no-duty plan emits the base row on every step, so its paired "
                          "difference must be exactly zero in the simulator; anything else is a "
                          "tooling failure and invalidates the other arms"},
           "gate": {
               "mean_gain_min": GATE_MEAN_GAIN, "positive_clusters_min": GATE_MIN_POSITIVE,
               "n_clusters": len(seeds)}}
    for arm, seed, path, census, rows in index:
        arm_final, mirror_final = finals[path]
        parent_final = per_seed[seed]["parent_final"]
        difference = int(arm_final) - parent_final
        record = {
            "card": "CARD-PRODUCTION-VOLUME-CONSTRUCTION-20260923", "gate": "G2_ceiling",
            "arm": arm, "seed": seed, "captured_at_utc": captured,
            "command": "PYTHONHASHSEED=0 " + " ".join(_argv),
            "engine": "kaggle_environments 1.32.7 source sha256 "
                      "bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e",
            "evaluator": "tools/fastsim/rollout.exe (vendored C++ port, tools/fastsim/NOTICE.md); "
                         "no Python-engine episode was run for this row",
            "reference_trace_sha256": sha256_file(REFS / ("ref_%d.txt" % seed)),
            "candidate_stream_sha256": sha256_file(path),
            "parent_final_seat0": parent_final,
            "arm_final_seat0": int(arm_final),
            "recorded_seat1_final": per_seed[seed]["mirror_final"],
            "rollout_seat1_final": int(mirror_final),
            "paired_gain_seat0": difference,
            "one_cluster": True,
            "truth_section": "carried through from the recorded trace, unmodified",
            "census": census,
            "diff": diff_against_base(per_seed[seed]["base_rows"], rows),
        }
        target = CEILING_DIR / ("%s_seed_%07d.json" % (arm, seed))
        target.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        per_seed[seed]["arms"][arm] = record
        if not keep_streams:
            os.remove(path)
    for arm in arms:
        differences = [per_seed[seed]["arms"][arm]["paired_gain_seat0"] for seed in seeds]
        stats = paired_statistics(differences)
        stats["passes_frozen_line"] = bool(stats["mean_gain"] >= GATE_MEAN_GAIN
                                           and stats["positive_clusters"] >= GATE_MIN_POSITIVE)
        volumes = {}
        for seed in seeds:
            for item, count in (per_seed[seed]["arms"][arm]["census"]
                                .get("incremental_harvest") or {}).items():
                volumes[item] = volumes.get(item, 0) + int(count)
        stats["incremental_harvest_units_total"] = dict(sorted(volumes.items()))
        stats["incremental_harvest_units_per_game"] = {
            item: round(count / float(len(seeds)), 2) for item, count in volumes.items()}
        stats["changed_steps_per_game"] = round(
            sum(per_seed[seed]["arms"][arm]["census"].get("changed_steps", 0) for seed in seeds)
            / float(len(seeds)), 1)
        stats["parent_finals_seat0"] = {str(seed): per_seed[seed]["parent_final"] for seed in seeds}
        stats["arm_finals_seat0"] = {str(seed): per_seed[seed]["arms"][arm]["arm_final_seat0"]
                                     for seed in seeds}
        out["arms"][arm] = stats
    out["verdict"] = verdict(out["arms"])
    (CEILING_DIR / "ceiling.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n",
                                             encoding="utf-8")
    return out


def verdict(arms):
    """The frozen rule, applied to the strategy arms only; the probe must be exactly zero."""
    strategy = {name: stats for name, stats in arms.items() if name != pc.ARM_PROBE}
    passing = sorted(name for name, stats in strategy.items() if stats["passes_frozen_line"])
    probe = arms.get(pc.ARM_PROBE)
    if probe is not None and probe["mean_gain"] != 0:
        return {"status": "TOOLING_FAILURE",
                "why": "the no-duty probe moved the number by %s coins, so the emitter or the "
                       "encoder is not identity and no arm reading here is usable"
                       % probe["mean_gain"]}
    if not strategy:
        return {"status": "TOOLING_FAILURE", "why": "no strategy arm was measured"}
    best = max(strategy, key=lambda name: strategy[name]["mean_gain"])
    if passing:
        return {"status": "G2_PASS", "arms_passing": passing, "best_arm": best,
                "next_gate": "G3 paired promotion gate on the pinned engine"}
    return {"status": "DECIDED_CONSTRUCTION_NO_HEADROOM", "best_arm": best,
            "best_mean_gain": strategy[best]["mean_gain"],
            "line": GATE_MEAN_GAIN, "positive_line": GATE_MIN_POSITIVE,
            "engine_games_spent": 0,
            "why": "no constructed-layout arm reached the frozen +2000 with 11 of 16 clusters "
                   "positive in fastsim, and the card closes without an engine spend"}


# ------------------------------------------------------------------ selfcheck (no engine)


def selfcheck(seeds):
    """Walk each recorded stream through the shadow and score where the parent's own verbs landed.

    The claim being tested is narrow and falsifiable: if the shadow's positions and tile states
    match the engine's, then a recorded WATER lands on a plant, a recorded HARVEST lands on a
    ready plant or animal, and a recorded FEED/CARE lands on an animal. A shadow that misses badly
    cannot support a layout claim, so this runs before any arm number is believed.
    """
    out = []
    for seed in seeds:
        path = REFS / ("ref_%d.txt" % seed)
        trace = fs.load_trace(str(path))
        rows = rows_from_trace(trace, 0)
        money = [t[0] for t in trace["truth"]]
        belief = Belief(money_path=money)
        tally = {}
        for step, row in enumerate(rows):
            before = [(row.get("farmer") or ["PASS"])] + list(row.get("hands") or [])
            units = [tuple(u or ["PASS"]) for u in before]
            for idx, verb in enumerate((u[0] for u in units)):
                pos = belief.pos[idx] if idx < len(belief.pos) else None
                if pos is None:
                    continue
                tile = belief.tile(tuple(pos))
                if verb == "WATER":
                    hit = isinstance(tile, dict) and tile.get("kind") == "PLANT"
                    tally["water"] = tally.get("water", 0) + 1
                    tally["water_hit"] = tally.get("water_hit", 0) + int(hit)
                elif verb == "HARVEST":
                    ready = isinstance(tile, dict) and tile.get("yield_units", 0) > 0
                    tally["harvest"] = tally.get("harvest", 0) + 1
                    tally["harvest_hit"] = tally.get("harvest_hit", 0) + int(ready)
                elif verb in ("FEED", "CARE", "COLLECT_FERTILIZER"):
                    hit = isinstance(tile, dict) and "animal" in tile
                    tally[verb.lower()] = tally.get(verb.lower(), 0) + 1
                    tally["%s_hit" % verb.lower()] = tally.get("%s_hit" % verb.lower(), 0) + int(hit)
                elif verb == "PLANT":
                    hit = tile is None
                    tally["plant"] = tally.get("plant", 0) + 1
                    tally["plant_hit"] = tally.get("plant_hit", 0) + int(hit)
                elif verb in ("BUILD_COOP", "BUILD_PASTURE"):
                    hit = tile is None
                    tally["build"] = tally.get("build", 0) + 1
                    tally["build_hit"] = tally.get("build_hit", 0) + int(hit)
            belief.advance(row)
        out.append({"seed": seed, "tally": tally,
                    "belief_money_final": int(belief.money),
                    "recorded_money_final": int(money[-1])})
    return out


def _build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--selfcheck", action="store_true",
                        help="score the shadow against the recorded parent verbs, no engine")
    parser.add_argument("--ceiling", action="store_true", help="run the frozen G2 measurement")
    parser.add_argument("--census", action="store_true",
                        help="report what the frozen tape leaves unworked, for arm selection")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SCREENING_SEEDS))
    parser.add_argument("--arms", nargs="+", default=None)
    parser.add_argument("--keep-streams", action="store_true",
                        help="leave the per-arm candidate traces in .research instead of "
                             "deleting them after the rollout")
    parser.add_argument("--out", type=Path, default=None)
    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv)
    if not (args.selfcheck or args.ceiling or args.census):
        raise SystemExit("nothing to do: pass --selfcheck, --census or --ceiling")
    if args.selfcheck:
        rows = selfcheck(args.seeds)
        text = json.dumps({
            "card": "CARD-PRODUCTION-VOLUME-CONSTRUCTION-20260923",
            "gate": "G2 instrument precondition",
            "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "command": "PYTHONHASHSEED=0 " + " ".join(sys.argv),
            "engine_episodes_run": 0,
            "meaning": "the shadow's own positions and tile states are checked against the "
                       "parent's recorded verbs: a recorded WATER can only land on a plant if the "
                       "shadow stands that unit where the engine stood it. A layout claim built on "
                       "a shadow that fails this is not a claim.",
            "seeds": args.seeds, "rows": rows}, indent=1)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0
    if args.census:
        text = json.dumps(census(args.seeds), indent=1)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0
    if args.ceiling:
        arms = args.arms or sorted(pc.arm_family())
        report = run_ceiling(args.seeds, arms, keep_streams=args.keep_streams, argv=sys.argv)
        text = json.dumps({name: {key: value for key, value in stats.items()
                                  if not key.endswith("finals_seat0")}
                           for name, stats in report["arms"].items()}, indent=1, sort_keys=True)
        print(text)
        print(json.dumps(report["verdict"], indent=1, sort_keys=True))
        return 0 if report["verdict"]["status"] != "TOOLING_FAILURE" else 1
    raise SystemExit("nothing to do")


if __name__ == "__main__":
    sys.exit(main())
