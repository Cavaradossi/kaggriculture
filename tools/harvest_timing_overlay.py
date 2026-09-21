"""Harvest-timing overlay (CARD-HARVEST-TIMING-OVERLAY-20260921).

Pure function, offline-built and online-deployed shape: given the tape action about to be
emitted, the tape lookahead for the SAME worker slot, the current observation, and a bounded
per-worker pending record, either pass the harvest through (arm harvest_now) or delay it by one
or two turns that keep that worker parked at the same standing tile, re-emitting the ORIGINAL
harvest verbs verbatim when due if the tile still stands and the worker has not been moved.

Engine geometry (pinned kaggle_environments 1.32.7): tile verbs carry NO coordinates - they
operate on the tile the worker stands on; positions live in the farm as farmer=[x,y] and
hands=[[x,y],...]; tiles are indexed tiles[y][x]. Market orders are a separate action channel
and never appear in worker slots. A parked lookahead turn is therefore PASS or a same-slot
verb that cannot move the worker and is the very verb being delayed: {PASS, HARVEST}
(prereg amendment A1 translates the registered "PASS or same-tile repeat" to this schema).

Any guard failure emits the tape action verbatim, so an empty table is a byte-for-byte
identity by construction. RERAISE=1 propagates faults for tests; the deployed path swallows
them into the tape action. Worker slots: index -1 is the farmer, 0.. are hands, matching the
action dict layout {"farmer": [...], "hands": [[...], ...]}.
"""
import os

HARVEST = "HARVEST"
PASS = "PASS"
PARKED_VERBS = {PASS, HARVEST}


def _slot_action(action, slot):
    if not isinstance(action, dict):
        return None
    if slot == -1:
        return action.get("farmer")
    hands = action.get("hands") or []
    if 0 <= slot < len(hands):
        return hands[slot]
    return None


def _set_slot(action, slot, verbs):
    out = dict(action)
    if slot == -1:
        out["farmer"] = list(verbs)
    else:
        hands = [list(h) for h in (action.get("hands") or [])]
        hands[slot] = list(verbs)
        out["hands"] = hands
    return out


def _own_farm(observation):
    player = int(observation.get("player", 0))
    farms = observation.get("farms") or []
    if 0 <= player < len(farms):
        return farms[player]
    return None


def _slot_position(observation, slot):
    farm = _own_farm(observation)
    if not farm:
        return None
    if slot == -1:
        pos = farm.get("farmer")
    else:
        hands = farm.get("hands") or []
        pos = hands[slot] if 0 <= slot < len(hands) else None
    if not pos or len(pos) < 2:
        return None
    try:
        return [int(pos[0]), int(pos[1])]
    except (TypeError, ValueError):
        return None


def _tile_at_position(observation, position):
    if position is None:
        return None
    farm = _own_farm(observation)
    if not farm:
        return None
    x, y = position
    tiles = farm.get("tiles") or []
    if 0 <= y < len(tiles) and 0 <= x < len(tiles[y]):
        return tiles[y][x]
    return None


def _day_of(step):
    return step // 24


def _quartile(day):
    return 0 if day <= 7 else (1 if day <= 15 else (2 if day <= 22 else 3))


def pattern_of(observation, slot):
    """Pattern cell for the plant tile the worker stands on, or None."""
    tile = _tile_at_position(observation, _slot_position(observation, slot))
    if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
        return None
    crop = tile.get("crop")
    if crop is None or tile.get("yield_units", 0) <= 0:
        return None
    return "%s|d%d" % (crop, _quartile(_day_of(int(observation.get("step", 0)))))


def look_ahead_clear(tape, plan, step, slot, delay):
    """True when the next `delay` tape turns keep this worker parked (PASS or a repeat
    HARVEST on the same standing tile; market orders live in another channel entirely)."""
    for k in range(1, delay + 1):
        index = step + k
        if index >= len(tape[plan]):
            return False
        verbs = _slot_action(tape[plan][index], slot)
        if not verbs or str(verbs[0]) not in PARKED_VERBS:
            return False
    return True


def decide(tape_action, observation, step, table, pending, tape=None, plan=0):
    """Return (emitted_action, event_or_None); mutates `pending` (one record per worker slot)."""
    try:
        return _decide(tape_action, observation, step, table, pending, tape, plan)
    except Exception:
        if os.environ.get("HARVEST_OVERLAY_RERAISE") == "1":
            raise
        return tape_action, None


def _decide(tape_action, observation, step, table, pending, tape, plan):
    hands = tape_action.get("hands") if isinstance(tape_action, dict) else None
    slots = [(-1,)] + [(i,) for i in range(len(hands or []))]
    emitted = tape_action
    event = None

    due = [slot for slot, rec in pending.items() if rec["due_step"] <= step]
    reemitted_now = set()
    for slot in due:
        rec = pending.pop(slot)
        position = _slot_position(observation, slot)
        tile = _tile_at_position(observation, position)
        still_there = (position == rec["position"] and isinstance(tile, dict)
                       and tile.get("kind") == "PLANT" and tile.get("yield_units", 0) > 0)
        current = _slot_action(emitted, slot)
        parked = bool(current) and str(current[0]) == PASS
        if still_there and parked:
            emitted = _set_slot(emitted, slot, rec["verbs"])
            reemitted_now.add(slot)
            event = {"kind": "reemit", "slot": slot, "step": step, "crop": rec["crop"]}
        else:
            event = {"kind": "reemit_dropped", "slot": slot, "step": step,
                     "crop": rec["crop"], "tile_ok": still_there, "slot_parked": parked}

    for (slot,) in slots:
        if slot in reemitted_now:
            continue
        verbs = _slot_action(emitted, slot)
        if not verbs or str(verbs[0]) != HARVEST:
            continue
        if slot in pending:
            continue
        pattern = pattern_of(observation, slot)
        if pattern is None:
            continue
        arm = table.get(pattern, "harvest_now")
        if arm == "harvest_now":
            continue
        delay = 1 if arm == "delay_1" else 2
        if tape is None or not look_ahead_clear(tape, plan, step, slot, delay):
            event = {"kind": "delay_blocked", "slot": slot, "step": step, "pattern": pattern}
            continue
        pending[slot] = {"verbs": list(verbs), "due_step": step + delay,
                         "crop": pattern.split("|")[0],
                         "position": _slot_position(observation, slot)}
        emitted = _set_slot(emitted, slot, [PASS])
        event = {"kind": "delayed", "slot": slot, "step": step, "pattern": pattern,
                 "delay": delay}
    return emitted, event
