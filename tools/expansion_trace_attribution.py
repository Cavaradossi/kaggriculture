#!/usr/bin/env python3
"""tools/expansion_trace_attribution.py -- Q53 DESCRIPTIVE trace decomposition.

PREREGISTERED: src/agent/experiments/prereg/option_consumer_v1_component_attribution_q53.json

WHAT THIS IS
    A descriptive, event-level trace decomposition of option_consumer v1 against a
    FROZEN artifact opponent, to locate which activities CO-OCCUR with the observed
    "own balance +900 / opponent balance +960" displacement measured in Q52.

WHAT THIS IS NOT
    * NOT a causal attribution. Production, sales, market inventory and opponent
      revenue are simultaneous outcomes; adding them per day or per category would
      double-count. Claiming a component "causes" the leakage requires a separate
      component-ablation preregistration (see prereg method.component_ablation).
    * NOT an evaluation of the current incumbent (55475353 / 6ad08fe). The frozen
      artifact used here is the OLD 55455634 / af14b0f (FERT-PAIR-001), reused only
      to REPRODUCE the Q52 observation. Production beats it 127W/1L (saturated).
    * NOT promotion evidence. No packaging, no upload, no threshold selection.

SCOPE LIMIT (enforced in every output file)
    Conclusions are limited to: option_consumer v1 vs the frozen artifact
    dist/sub-FERT-PAIR-001-af14b0f.tar.gz, this kaggriculture engine, seeds 300-363.

FIXED SEMANTICS (pinned against the installed engine; see kaggriculture.py)
    interpreter() per step does, in order:
        apply unit actions -> _process_market -> _town_consume -> _decay_plants
        -> if (step + 1) % turnsPerDay == 0: _end_of_day
    Therefore:
      * day_boundary        : a turn snapshot taken AFTER interpreter() returns on a
                              step where (step + 1) % turnsPerDay == 0 is a snapshot
                              taken AFTER _end_of_day. Such rows carry
                              is_day_boundary=true.
      * balance / cash      : farms[player]["money"] -- the engine's cash field. This
                              is also exactly what the engine reports as reward at
                              DONE (`s.reward = farms[player]["money"]`), so cash and
                              reward proxy coincide and no ledger reconstruction is
                              performed (implementation boundary #1).
      * assets              : land quadrants, crop tiles / yield units, animal tiles /
                              yield units and shed contents are snapshotted SEPARATELY
                              and never folded into the cash delta.
      * opponent balance    : read from the full offline env state (both farms), never
                              estimated from observations.
      * attribution day     : every event row carries the engine `turn` (= step) and
                              `day` = step // turnsPerDay at the time the engine
                              processed it, so same-day sales / town consumption /
                              maintenance / animal production land on the engine's own
                              settlement day.

EVENT-LEVEL CAPTURE (implementation boundary #2)
    Instrumented engine call sites (monkey-patched for the duration of one episode,
    then restored; env.interpreter is patched per-instance because kaggle_environments
    captures the interpreter function at registration time):
        _commit_unit          -> per ORDER UNIT: op, item, realized price, accepted?,
                                 market inventory BEFORE/AFTER, cash before/after,
                                 order_sequence within the turn. This is the only
                                 place money and shared-market inventory move together,
                                 so "I depressed the price" vs "the opponent dumped"
                                 is separable only here.
        _do_buy_land          -> land purchases (count + cost).
        _apply_unit_action    -> HARVEST / COLLECT_FERTILIZER unit yields.
        _daily_refresh_plants -> per-crop daily yield accrual.
        _daily_refresh_animals-> per-animal daily yield accrual (recorded when the
                                 engine exposes stable animal tiles; otherwise the
                                 field is emitted as "unavailable").
        _town_consume         -> exogenous market inventory sink (before/after).

IMPLEMENTATION ORDER (prereg)
    1. fix schema + day-boundary semantics      <- this module's docstring + SCHEMA_VERSION
    2. single-seed / single-seat smoke          <- --smoke
    3. confirm final cash/margin == engine state<- smoke check 3
    4. full 64-seed run                         <- default
    5. separately preregister the v3 mitigation experiment (NOT here)
"""
import argparse
import contextlib
import gzip
import json
import multiprocessing as mp
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SCHEMA_VERSION = "trace_attribution-trace-v1"
DEFAULT_SEEDS = list(range(300, 364))          # Q52 incumbent block, reused as POST-OUTCOME strata
DEFAULT_INCUMBENT_ARTIFACT = os.path.join(
    ROOT, "dist", "sub-FERT-PAIR-001-af14b0f.tar.gz")
INCUMBENT_ARTIFACT = os.environ.get("KAGG_INCUMBENT_ARTIFACT",
                                    DEFAULT_INCUMBENT_ARTIFACT)
DEFAULT_EXPANSION_RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "reverify_q52")

ARMS = ("cand", "ctrl")
SEATS = (0, 1)
OVERRIDE_KEYS = ("routing", "layers", "params_by_layer")

SCOPE_LIMIT = (
    "Descriptive diagnostic only. Conclusions limited to fixed_expansion_targets v1 vs the "
    "FROZEN artifact dist/sub-FERT-PAIR-001-af14b0f.tar.gz (OLD 55455634/af14b0f) on "
    "this kaggriculture engine and seeds 300-363. Does NOT evaluate the current "
    "incumbent (55475353/6ad08fe), does NOT provide promotion evidence, does NOT "
    "authorize any online strategy conclusion, and does NOT establish causality "
    "(component ablation is a separate preregistration)."
)


# --------------------------------------------------------------------------- #
# engine access + small state readers
# --------------------------------------------------------------------------- #
def _engine():
    import kaggle_environments.envs.kaggriculture.kaggriculture as K
    return K


def _parse_seeds(text):
    """'300,301' or '300-363' or mixed."""
    out = []
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return out


def _animal_fields_available():
    """Animal tiles are considered stably observable iff the engine builds them with
    an 'animal' key plus a 'yield_units' counter (that is what _daily_refresh_animals
    keys off). If a future engine drops this, traces record "unavailable" instead of
    silently emitting zeros."""
    K = _engine()
    try:
        name = sorted(K.ANIMALS)[0]
        probe = K._new_animal(name, 0)
        return isinstance(probe, dict) and "animal" in probe and "yield_units" in probe
    except Exception:
        return False


def _crop_snapshot(farm):
    """Per-crop planted-tile count and held yield units (asset, not cash)."""
    tiles = farm["tiles"]
    counts, yields = {}, {}
    for row in tiles:
        for tile in row:
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            crop = tile.get("crop")
            counts[crop] = counts.get(crop, 0) + 1
            yields[crop] = yields.get(crop, 0) + int(tile.get("yield_units", 0) or 0)
    return counts, yields


def _animal_snapshot(farm):
    """Per-animal tile count and held yield units, or "unavailable"."""
    if not _ANIMALS_OK:
        return "unavailable", "unavailable"
    counts, yields = {}, {}
    for row in farm["tiles"]:
        for tile in row:
            if not (isinstance(tile, dict) and "animal" in tile):
                continue
            name = tile.get("animal")
            counts[name] = counts.get(name, 0) + 1
            yields[name] = yields.get(name, 0) + int(tile.get("yield_units", 0) or 0)
    return counts, yields


def _crop_yield_totals(farm):
    _, yields = _crop_snapshot(farm)
    return yields


def _animal_yield_totals(farm):
    if not _ANIMALS_OK:
        return {}
    _, yields = _animal_snapshot(farm)
    return yields if isinstance(yields, dict) else {}


def _diff_counts(before, after):
    keys = set(before) | set(after)
    out = {}
    for k in keys:
        d = int(after.get(k, 0)) - int(before.get(k, 0))
        if d:
            out[k] = d
    return out


_ANIMALS_OK = True   # re-probed in run_episode()


# --------------------------------------------------------------------------- #
# trace recorder
# --------------------------------------------------------------------------- #
class TraceRecorder:
    """Collects event-level rows plus turn snapshots for ONE episode.

    Rows are emitted in engine order: all events of a turn, then that turn's
    snapshot (if emitted). `turn` is the engine step; `day` = step // turnsPerDay.
    """

    def __init__(self, seed, seat, arm, turn_snapshots="day"):
        self.rows = []
        self.seed = seed
        self.seat = seat            # own player id == seat
        self.arm = arm
        self.turn_snapshots = turn_snapshots
        self.episode_id = "%s-s%d-seat%d" % (arm, seed, seat)
        self.farms = None
        self.step = 0
        self.day = 0
        self.tpd = 24
        self.order_seq = 0
        self.snapshots = 0

    # -- turn lifecycle ----------------------------------------------------- #
    def begin_turn(self, state, env):
        K = _engine()
        obs0 = state[0].observation
        farms = getattr(obs0, "farms", None)
        # The very first interpreter() call is _initialize(): it builds the farms
        # but performs NO per-step processing, so its snapshot would be a phantom
        # duplicate of the real step 0. Flag it and skip recording below.
        self._is_init = (not farms)
        self.farms = list(farms) if farms else None
        self.tpd = max(1, int(K.get(env.configuration, "turnsPerDay", 24)))
        self.step = int(K.get(obs0, "step", 0) or 0)
        self.day = self.step // self.tpd
        self.order_seq = 0
        # If the engine entered already DONE (kaggriculture: `if env.done: return
        # state` at the top of interpreter), this call performs no processing and
        # would re-record the previous step. The true final state is the LAST
        # processed step, already snapshotted there; skip this phantom.
        self._already_done = bool(getattr(env, "done", False))

    def end_turn(self, state, env):
        if getattr(self, "_is_init", False) or getattr(self, "_already_done", False):
            return
        farms = getattr(state[0].observation, "farms", None)
        if not farms:
            return                      # pre-initialization call
        is_boundary = ((self.step + 1) % self.tpd == 0)
        if self.turn_snapshots == "all" or is_boundary:
            self._snapshot(state, is_boundary)

    def _snapshot(self, state, is_boundary):
        obs0 = state[0].observation
        farms = obs0.farms
        market = obs0.market
        own, opp = self.seat, 1 - self.seat
        own_crops, own_cyield = _crop_snapshot(farms[own])
        opp_crops, opp_cyield = _crop_snapshot(farms[opp])
        own_animals, own_ayield = _animal_snapshot(farms[own])
        opp_animals, opp_ayield = _animal_snapshot(farms[opp])
        row = {
            "kind": "turn",
            "turn": self.step,
            "day": self.day,
            "is_day_boundary": bool(is_boundary),
            # cash: engine state snapshot (implementation boundary #1)
            "own_cash": float(farms[own]["money"]),
            "opp_cash": float(farms[opp]["money"]),
            "market_inventory": dict(market["inventory"]),
            "market_prices": dict(market["prices"]),
            # assets, kept OUT of the cash delta on purpose
            "own_land_quadrants": len(farms[own]["unlocked_quadrants"]),
            "opp_land_quadrants": len(farms[opp]["unlocked_quadrants"]),
            "own_crop_tiles": own_crops,
            "opp_crop_tiles": opp_crops,
            "own_crop_yield_units": own_cyield,
            "opp_crop_yield_units": opp_cyield,
            "own_animals": own_animals,
            "opp_animals": opp_animals,
            "own_animal_yield_units": own_ayield,
            "opp_animal_yield_units": opp_ayield,
            "own_shed": dict(state[own].observation.private["shed"]),
            "opp_shed": dict(state[opp].observation.private["shed"]),
        }
        self.rows.append(row)
        self.snapshots += 1

    # -- helpers ------------------------------------------------------------ #
    def player_of(self, farm):
        if not self.farms:
            return None
        for i, f in enumerate(self.farms):
            if f is farm:
                return i
        return None

    def _role(self, player_id):
        if player_id is None:
            return "unknown"
        return "own" if player_id == self.seat else "opp"

    def _base(self, kind, player_id=None):
        row = {"kind": kind, "turn": self.step, "day": self.day}
        if player_id is not None:
            row["player"] = player_id
            row["role"] = self._role(player_id)
        return row

    # -- event hooks -------------------------------------------------------- #
    def on_market_commit(self, player_id, op, item, price, ok,
                         inv_before, inv_after, money_before, money_after):
        row = self._base("market_commit", player_id)
        row.update({
            "op": op,
            "item": item,
            "price": None if price is None else float(price),
            "accepted": bool(ok),
            "order_sequence": self.order_seq,
            "inventory_before_order": inv_before,
            "inventory_after_order": inv_after,
            "cash_before": float(money_before),
            "cash_after": float(money_after),
        })
        self.order_seq += 1
        self.rows.append(row)

    def on_land_purchase(self, player_id, money_before, money_after,
                         quads_before, quads_after):
        row = self._base("land_purchase", player_id)
        row.update({
            "order_sequence": self.order_seq,
            "cost": float(money_before - money_after),
            "paid_land_count_before": quads_before,
            "paid_land_count_after": quads_after,
            "accepted": quads_after > quads_before,
            "cash_before": float(money_before),
            "cash_after": float(money_after),
        })
        self.order_seq += 1
        self.rows.append(row)

    def on_unit_yield(self, player_id, op, delta):
        row = self._base("unit_yield", player_id)
        row.update({"op": op, "items": delta})
        self.rows.append(row)

    def on_daily_yield(self, player_id, source, delta):
        row = self._base("daily_yield", player_id)
        row.update({"source": source, "items": delta})
        self.rows.append(row)

    def on_town_consume(self, inv_before, inv_after):
        row = self._base("town_consume")
        row["inventory_before"] = inv_before
        row["inventory_after"] = inv_after
        row["consumed"] = {k: -v for k, v in _diff_counts(inv_before, inv_after).items()}
        self.rows.append(row)


# --------------------------------------------------------------------------- #
# engine instrumentation
# --------------------------------------------------------------------------- #
@contextlib.contextmanager
def instrument_engine(rec):
    """Monkey-patch engine internals for the duration of one episode.

    Safe because: (a) every patch delegates to the original and only observes,
    (b) all patches are restored in the finally block, (c) the interpreter itself
    is patched per env INSTANCE (see run_episode), not on the module, since
    kaggle_environments captures the interpreter function at registration time.
    """
    K = _engine()
    orig = {name: getattr(K, name) for name in (
        "_commit_unit", "_do_buy_land", "_town_consume",
        "_apply_unit_action", "_daily_refresh_plants", "_daily_refresh_animals",
    )}

    def commit_unit(op, item, price, farm, private, market, shed_capacity=100):
        pid = rec.player_of(farm)
        inv_before = market["inventory"].get(item)
        money_before = farm["money"]
        ok = orig["_commit_unit"](op, item, price, farm, private, market, shed_capacity)
        rec.on_market_commit(pid, op, item, price, ok, inv_before,
                             market["inventory"].get(item), money_before, farm["money"])
        return ok

    def do_buy_land(farm, board_size):
        pid = rec.player_of(farm)
        money_before = farm["money"]
        quads_before = len(farm["unlocked_quadrants"])
        out = orig["_do_buy_land"](farm, board_size)
        rec.on_land_purchase(pid, money_before, farm["money"],
                             quads_before, len(farm["unlocked_quadrants"]))
        return out

    def town_consume(env, state, step):
        market = state[0].observation.market
        inv_before = dict(market["inventory"])
        out = orig["_town_consume"](env, state, step)
        rec.on_town_consume(inv_before, dict(market["inventory"]))
        return out

    def apply_unit_action(farm, private, idx, action, board_size, day,
                          turns_per_day, shed_capacity=100):
        op = action[0] if isinstance(action, (list, tuple)) and action else None
        watched = op in ("HARVEST", "COLLECT_FERTILIZER")
        before = dict(K._farmer_inventory(private, idx)) if watched else None
        out = orig["_apply_unit_action"](farm, private, idx, action, board_size,
                                         day, turns_per_day, shed_capacity)
        if watched:
            delta = _diff_counts(before, dict(K._farmer_inventory(private, idx)))
            if delta:
                rec.on_unit_yield(rec.player_of(farm), op, delta)
        return out

    def daily_refresh_plants(farm, current_day, turns_per_day):
        before = _crop_yield_totals(farm)
        out = orig["_daily_refresh_plants"](farm, current_day, turns_per_day)
        delta = _diff_counts(before, _crop_yield_totals(farm))
        if delta:
            rec.on_daily_yield(rec.player_of(farm), "crop", delta)
        return out

    def daily_refresh_animals(farm, day):
        before = _animal_yield_totals(farm)
        out = orig["_daily_refresh_animals"](farm, day)
        delta = _diff_counts(before, _animal_yield_totals(farm))
        if delta:
            rec.on_daily_yield(rec.player_of(farm), "animal", delta)
        return out

    K._commit_unit = commit_unit
    K._do_buy_land = do_buy_land
    K._town_consume = town_consume
    K._apply_unit_action = apply_unit_action
    K._daily_refresh_plants = daily_refresh_plants
    K._daily_refresh_animals = daily_refresh_animals
    try:
        yield
    finally:
        for name, fn in orig.items():
            setattr(K, name, fn)


def _traced_interpreter(orig_interp, rec):
    """Wrap the env's interpreter. MUST keep the (state, env) signature: core.py calls
    `self.interpreter(*args[:self.interpreter.__code__.co_argcount])`."""
    def interpreter(state, env):
        rec.begin_turn(state, env)
        out = orig_interp(state, env)
        rec.end_turn(out, env)
        return out
    return interpreter


# --------------------------------------------------------------------------- #
# episode runner
# --------------------------------------------------------------------------- #
def _load_frozen_artifact_agent(tgz_path):
    """Reuse the Q52 loader semantics: extract the packaged submission and run it in
    its own interpreter. Returns None (caller must NOT silently self-play) on failure."""
    from tools.reverify_survivor import _load_frozen_incumbent_agent
    return _load_frozen_incumbent_agent(tgz_path)


def _artifact_sha(path):
    import hashlib
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:12]
    except Exception:
        return None


def trace_path(cache_root, arm, seed, seat):
    return os.path.join(cache_root, "traces", arm,
                        "seed%d_seat%d.jsonl.gz" % (seed, seat))


def run_episode(arm, spec, seed, seat, opp, artifact_sha, turn_snapshots, out_path):
    """Run ONE traced episode and write its trace atomically. Returns a summary dict."""
    global _ANIMALS_OK
    from kaggle_environments import make
    from src.agent.policy import agent as prod_agent
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as _strategy

    _ANIMALS_OK = _animal_fields_available()
    rec = TraceRecorder(seed, seat, arm, turn_snapshots=turn_snapshots)
    override_kwargs = {k: v for k, v in (spec or {}).items() if k in OVERRIDE_KEYS}
    # cand = candidate (enable the toggled layer); ctrl = baseline (explicitly
    # DISABLE the candidate layer). routing + params_by_layer are shared so the two
    # arms differ ONLY in the toggled layer(s) -- the cleanest fixed_expansion_targets
    # attribution contrast. The default production layer is already OFF, so
    # disabling it is a no-op behaviorally, but recording it explicitly keeps the
    # trace honest and robust to a future default change.
    cand_layers = dict(override_kwargs.get("layers") or {})
    ctrl_layers = {k: (not bool(v)) for k, v in cand_layers.items()}
    applied_layers = cand_layers if arm == "cand" else ctrl_layers
    if arm == "cand":
        ctx = _strategy.temporary_overrides(
            routing=override_kwargs.get("routing"),
            layers=cand_layers,
            params_by_layer=override_kwargs.get("params_by_layer") or {})
    else:
        ctx = _strategy.temporary_overrides(
            routing=override_kwargs.get("routing"),
            layers=ctrl_layers,
            params_by_layer=override_kwargs.get("params_by_layer") or {})

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    summary = {"arm": arm, "seed": seed, "seat": seat}
    try:
        with ctx:
            env = make("kaggriculture", configuration={"seed": seed})
            env.interpreter = _traced_interpreter(env.interpreter, rec)
            agents = [prod_agent, opp] if seat == 0 else [opp, prod_agent]
            own = seat
            with instrument_engine(rec):
                env.run(agents)
            own_reward = float(env.state[own].reward or 0.0)
            opp_reward = float(env.state[1 - own].reward or 0.0)
            farms = env.state[0].observation.farms
            summary.update({
                "status": env.state[own].status,
                "own_final_cash": float(farms[own]["money"]),
                "opp_final_cash": float(farms[1 - own]["money"]),
                "engine_state_own_reward": own_reward,
                "engine_state_opp_reward": opp_reward,
                "own_final_margin": float(farms[own]["money"]) - float(farms[1 - own]["money"]),
                "turns_recorded": rec.snapshots,
                "rows": len(rec.rows),
            })
    except BaseException:
        summary.update({"status": "ERROR", "error": traceback.format_exc()[-800:]})

    header = {
        "kind": "header",
        "schema_version": SCHEMA_VERSION,
        "scope_limit": SCOPE_LIMIT,
        "causal_claim": False,
        "episode_id": rec.episode_id,
        "arm": arm,
        "seed": seed,
        "seat": seat,
        "own_player": seat,
        "opponent": "frozen_artifact",
        "opponent_artifact": os.path.relpath(INCUMBENT_ARTIFACT, ROOT),
        "opponent_artifact_sha256_12": artifact_sha,
        "turns_per_day": rec.tpd,
        "turn_snapshots": turn_snapshots,
        "animal_fields": "available" if _ANIMALS_OK else "unavailable",
        "day_boundary": "turn snapshot taken AFTER interpreter(); is_day_boundary=true "
                        "rows are AFTER engine _end_of_day",
        "cash_source": 'farms[player]["money"] engine state snapshot (no ledger rebuild)',
        "opponent_balance_source": "full offline env state (both farms)",
        "spec_override": {
            "routing": override_kwargs.get("routing"),
            "layers": applied_layers,
            "params_by_layer": override_kwargs.get("params_by_layer") or {},
        },
    }
    end = dict(summary)
    end["kind"] = "episode_end"

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        fh.write(json.dumps(header) + "\n")
        for row in rec.rows:
            fh.write(json.dumps(row) + "\n")
        fh.write(json.dumps(end) + "\n")
    os.replace(tmp, out_path)
    return summary


# --------------------------------------------------------------------------- #
# job execution
# --------------------------------------------------------------------------- #
def _run_seed_chunk(seeds, spec, seats, arms, cache_root, artifact_path,
                    turn_snapshots, conn=None):
    """One worker: load the frozen artifact ONCE, then run every (arm, seed, seat)."""
    global INCUMBENT_ARTIFACT
    INCUMBENT_ARTIFACT = artifact_path
    done, failed = 0, 0
    try:
        sha = _artifact_sha(artifact_path)
        opp = _load_frozen_artifact_agent(artifact_path)
        if opp is None:
            msg = ("frozen artifact failed to load: %s -- refusing to fall back to "
                   "production self-play (that was the Q51 defect)" % artifact_path)
            print("  [artifact] %s" % msg, flush=True)
            if conn is not None:
                _safe_send(conn, ("err", msg))
            return 0, 0
        try:
            for seed in seeds:
                for seat in seats:
                    for arm in arms:
                        out = trace_path(cache_root, arm, seed, seat)
                        if os.path.exists(out):
                            continue
                        t0 = time.time()
                        s = run_episode(arm, spec, seed, seat, opp, sha,
                                        turn_snapshots, out)
                        ok = s.get("status") == "DONE"
                        done += 1
                        failed += 0 if ok else 1
                        print("  [%s] seed=%d seat=%d %s margin=%s (%.1fs)"
                              % (arm, seed, seat, s.get("status"),
                                 s.get("own_final_margin"), time.time() - t0),
                              flush=True)
                        if not ok:
                            print("     error: %s" % str(s.get("error"))[-400:], flush=True)
        finally:
            proc = getattr(opp, "_process", None)
            if proc is not None and not proc.is_alive():
                print("  [artifact] subprocess exited mid-chunk (exitcode=%s)"
                      % proc.exitcode, flush=True)
            try:
                if hasattr(opp, "close"):
                    opp.close()
            except (BrokenPipeError, OSError, EOFError) as exc:
                print("  [artifact] close() pipe already broken: %s" % exc, flush=True)
    except BaseException:
        tb = traceback.format_exc()
        print("WORKER EXCEPTION:\n%s" % tb, flush=True)
        if conn is not None:
            _safe_send(conn, ("err", tb[-800:]))
        return done, failed
    if conn is not None:
        _safe_send(conn, ("ok", done, failed))
    return done, failed


def _safe_send(conn, payload):
    """A dead parent must never turn into a BrokenPipe that masks the real error."""
    try:
        conn.send(payload)
    except (BrokenPipeError, OSError, EOFError) as exc:
        print("  [worker] parent pipe already closed (%s); result not reported" % exc,
              flush=True)


def run_all(seeds, spec, seats, arms, cache_root, artifact_path, turn_snapshots,
            workers):
    if workers <= 1:
        return _run_seed_chunk(seeds, spec, seats, arms, cache_root, artifact_path,
                               turn_snapshots)
    ctx = mp.get_context("spawn")
    chunks = [seeds[i::workers] for i in range(workers)]
    chunks = [c for c in chunks if c]
    procs = []
    for chunk in chunks:
        parent, child = ctx.Pipe()
        p = ctx.Process(target=_run_seed_chunk,
                        args=(chunk, spec, seats, arms, cache_root, artifact_path,
                              turn_snapshots, child))
        p.start()
        procs.append((p, parent))
    done = failed = 0
    for p, parent in procs:
        p.join()
        try:
            msg = parent.recv() if parent.poll() else None
        except (EOFError, OSError):
            msg = None
        if msg and msg[0] == "ok":
            done += msg[1]
            failed += msg[2]
        elif msg and msg[0] == "err":
            print("WORKER ERROR: %s" % msg[1], flush=True)
    return done, failed


# --------------------------------------------------------------------------- #
# Q52 post-outcome stratification
# --------------------------------------------------------------------------- #
def load_expansion_stratification(expansion_results_root, label="option_consumer_v1", opponent="incumbent"):
    """Recompute Q52's per-seed cluster paired game-margin delta and split the seeds.

    POST-OUTCOME: this split is defined by looking at Q52's outcome. It is an
    exploratory slice, NOT an independent validation set (prereg
    seed_stratification_policy).

    Path resolution is resilient: --q52-root may be EITHER the parent results dir
    (.../reverify_q52) OR the per-candidate dir (.../reverify_q52/option_consumer_v1).
    The doubled-path form (.../option_consumer_v1/option_consumer_v1/incumbent.jsonl)
    was a silent-failure trap; we now fall back instead of returning an empty slice.
    """
    def _resolve(primary, fallback):
        if os.path.exists(primary):
            return primary, False
        if os.path.exists(fallback):
            return fallback, True
        return primary, False

    cand_primary = os.path.join(expansion_results_root, label, "%s.jsonl" % opponent)
    cand_fallback = os.path.join(expansion_results_root, "%s.jsonl" % opponent)
    ctrl_primary = os.path.join(expansion_results_root, "_control", "%s.jsonl" % opponent)
    ctrl_fallback = os.path.join(os.path.dirname(expansion_results_root.rstrip(os.sep)),
                                 "_control", "%s.jsonl" % opponent)
    cand_p, cand_fixed = _resolve(cand_primary, cand_fallback)
    ctrl_p, ctrl_fixed = _resolve(ctrl_primary, ctrl_fallback)
    if cand_fixed or ctrl_fixed:
        sys.stderr.write(
            "[trace_attribution] WARN: --q52-root %r did not contain '%s/'; fell back to %s\n"
            % (expansion_results_root, label, cand_p if cand_fixed else ctrl_p))

    def read(path):
        out = {}
        if not os.path.exists(path):
            return out
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if r.get("status") != "DONE":
                    continue
                out[(r["seed"], r["seat"])] = r
        return out

    cand, ctrl = read(cand_p), read(ctrl_p)
    per_seed = {}
    for (seed, seat), c in cand.items():
        k = ctrl.get((seed, seat))
        if k is None or c.get("opp_reward") is None or k.get("opp_reward") is None:
            continue
        cm = float(c["reward"]) - float(c["opp_reward"])
        km = float(k["reward"]) - float(k["opp_reward"])
        per_seed.setdefault(seed, []).append(cm - km)
    deltas = {s: sum(v) for s, v in per_seed.items()}       # cluster = both seats
    positive = sorted([s for s, d in deltas.items() if d > 0])
    negative = sorted([s for s, d in deltas.items() if d < 0])
    zero = sorted([s for s, d in deltas.items() if d == 0])
    return {
        "source": os.path.relpath(cand_p, ROOT),
        "post_outcome": True,
        "independent_validation_set": False,
        "n_clusters": len(deltas),
        "n_positive": len(positive),
        "n_negative": len(negative),
        "n_zero": len(zero),
        "positive_seeds": positive,
        "negative_seeds": negative,
        "zero_seeds": zero,
        "cluster_margin_delta": {str(s): round(d, 1) for s, d in sorted(deltas.items())},
        "policy": {
            "all_seeds_descriptive": True,
            "slice_is_exploratory_only": True,
            "no_generalization": "differences between slices must not be written as a "
                                 "generalizable rule",
            "forbid_threshold_reselect_rereport": "selecting the next threshold from "
                                                  "this slice and re-reporting the same "
                                                  "seeds is forbidden",
        },
    }


# --------------------------------------------------------------------------- #
# descriptive decomposition
# --------------------------------------------------------------------------- #
def _iter_rows(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def _bump(d, key, amount):
    d[key] = d.get(key, 0) + amount


def summarize_trace(path):
    """Fold one episode's event rows into descriptive category totals.

    Deliberately additive-by-category ONLY as description. Categories are NOT
    independent causal channels (see module docstring).
    """
    s = {
        "sell_units": {"own": {}, "opp": {}},
        "sell_revenue": {"own": {}, "opp": {}},
        "buy_units": {"own": {}, "opp": {}},
        "buy_cost": {"own": {}, "opp": {}},
        "rejected_orders": {"own": 0, "opp": 0},
        "sell_at_floor_units": {"own": 0, "opp": 0},
        "land_purchases": {"own": 0, "opp": 0},
        "land_cost": {"own": 0.0, "opp": 0.0},
        "harvest_units": {"own": {}, "opp": {}},
        "crop_yield_accrual": {"own": {}, "opp": {}},
        "animal_yield_accrual": {"own": {}, "opp": {}},
        "town_consumed": {},
        "market_inventory_end": {},
        "market_inventory_mean": {},
        "own_final_cash": None,
        "opp_final_cash": None,
        "own_final_margin": None,
        "status": None,
        "header": None,
        "n_rows": 0,
        "n_turn_rows": 0,
        "turn_indices": [],
        "last_turn_own_cash": None,
        "last_turn_opp_cash": None,
    }
    inv_sum, inv_n = {}, 0
    for row in _iter_rows(path):
        s["n_rows"] += 1
        kind = row.get("kind")
        if kind == "header":
            s["header"] = row
            continue
        if kind == "episode_end":
            for k in ("own_final_cash", "opp_final_cash", "own_final_margin", "status",
                      "engine_state_own_reward", "engine_state_opp_reward"):
                s[k] = row.get(k)
            continue
        if kind == "turn":
            s["n_turn_rows"] += 1
            s["turn_indices"].append(row["turn"])
            s["last_turn_own_cash"] = row["own_cash"]
            s["last_turn_opp_cash"] = row["opp_cash"]
            s["market_inventory_end"] = row["market_inventory"]
            for item, v in row["market_inventory"].items():
                _bump(inv_sum, item, v)
            inv_n += 1
            continue
        role = row.get("role")
        if role not in ("own", "opp"):
            role = None
        if kind == "market_commit":
            if not row.get("accepted"):
                if role:
                    s["rejected_orders"][role] += 1
                continue
            if role is None:
                continue
            item, price = row["item"], float(row.get("price") or 0.0)
            if row["op"] == "SELL":
                _bump(s["sell_units"][role], item, 1)
                _bump(s["sell_revenue"][role], item, price)
                # price<=1 sales do NOT add shared-market supply (engine rule)
                if price <= 1:
                    s["sell_at_floor_units"][role] += 1
            else:
                _bump(s["buy_units"][role], "%s:%s" % (row["op"], item), 1)
                _bump(s["buy_cost"][role], "%s:%s" % (row["op"], item), price)
        elif kind == "land_purchase":
            if role and row.get("accepted"):
                s["land_purchases"][role] += 1
                s["land_cost"][role] += float(row.get("cost") or 0.0)
        elif kind == "unit_yield":
            if role:
                for item, n in (row.get("items") or {}).items():
                    _bump(s["harvest_units"][role], item, n)
        elif kind == "daily_yield":
            if role:
                bucket = ("crop_yield_accrual" if row.get("source") == "crop"
                          else "animal_yield_accrual")
                for item, n in (row.get("items") or {}).items():
                    _bump(s[bucket][role], item, n)
        elif kind == "town_consume":
            for item, n in (row.get("consumed") or {}).items():
                _bump(s["town_consumed"], item, n)
    if inv_n:
        s["market_inventory_mean"] = {k: round(v / inv_n, 2) for k, v in inv_sum.items()}
    return s


def _flatten(summary):
    """Scalar view used for paired cand-vs-ctrl differences."""
    out = {}
    for role in ("own", "opp"):
        out["%s_sell_units" % role] = sum(summary["sell_units"][role].values())
        out["%s_sell_revenue" % role] = sum(summary["sell_revenue"][role].values())
        out["%s_buy_units" % role] = sum(summary["buy_units"][role].values())
        out["%s_buy_cost" % role] = sum(summary["buy_cost"][role].values())
        out["%s_sell_at_floor_units" % role] = summary["sell_at_floor_units"][role]
        out["%s_rejected_orders" % role] = summary["rejected_orders"][role]
        out["%s_land_purchases" % role] = summary["land_purchases"][role]
        out["%s_land_cost" % role] = summary["land_cost"][role]
        out["%s_harvest_units" % role] = sum(summary["harvest_units"][role].values())
        out["%s_crop_yield_accrual" % role] = sum(summary["crop_yield_accrual"][role].values())
        out["%s_animal_yield_accrual" % role] = sum(summary["animal_yield_accrual"][role].values())
    out["own_final_cash"] = summary.get("own_final_cash")
    out["opp_final_cash"] = summary.get("opp_final_cash")
    out["own_final_margin"] = summary.get("own_final_margin")
    out["market_inventory_end_total"] = sum(summary["market_inventory_end"].values())
    out["market_inventory_mean_total"] = sum(summary["market_inventory_mean"].values())
    return out


def _per_item_delta(cand, ctrl, field, role):
    keys = set(cand[field][role]) | set(ctrl[field][role])
    return {k: round(cand[field][role].get(k, 0) - ctrl[field][role].get(k, 0), 2)
            for k in sorted(keys)
            if round(cand[field][role].get(k, 0) - ctrl[field][role].get(k, 0), 2) != 0}


def _incumbent_record():
    """Load the incumbent identity from the legacy-named machine-readable lineage record."""
    p = os.path.join(ROOT, "replay_catalog", "champion-lineage.json")
    if not os.path.exists(p):
        return {}
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}
    return d


def _opponent_block_from_traces(cache_root, seeds, seats):
    """Read the TRUE opponent recorded in the trace headers (ground truth), not the
    aggregate-time default. aggregate() used to hardcode DEFAULT_INCUMBENT_ARTIFACT,
    which mislabeled the clean-re-verify run (against real champion 55475353) as the
    old anchor af14b0f when --incumbent-path was omitted. Trace headers record the
    artifact actually loaded at simulation time."""
    incumbent = _incumbent_record()
    incumbent_sha = incumbent.get("artifact_sha256", "")[:12] or None
    incumbent_submission = incumbent.get("submission_id")
    incumbent_commit = incumbent.get("git_commit", "")[:8]
    for seed in seeds:
        for seat in seats:
            cp = trace_path(cache_root, "cand", seed, seat)
            if not os.path.exists(cp):
                continue
            try:
                with gzip.open(cp, "rt") as fh:
                    h = json.loads(fh.readline())
            except Exception:
                continue
            art = h.get("opponent_artifact")
            sha = h.get("opponent_artifact_sha256_12")
            if not art or not sha:
                continue
            is_incumbent = (incumbent_sha is not None and sha == incumbent_sha)
            if is_incumbent:
                return {
                    "artifact": art,
                    "sha256_12": sha,
                    "identity": "incumbent %s / %s" % (incumbent_submission, incumbent_commit),
                    "is_current_incumbent": True,
                    "current_incumbent": "self (this run evaluates the frozen incumbent directly)",
                    "saturation_note": "this run evaluates the current incumbent to resolve the Q52 control-misbinding sign conflict",
                }
            return {
                "artifact": art,
                "sha256_12": sha,
                "identity": "frozen artifact %s" % art,
                "is_current_incumbent": False,
                "current_incumbent": "%s / %s (this is NOT the evaluated opponent)" % (incumbent_submission, incumbent_commit),
                "saturation_note": "production beats this artifact 127W/1L in Q52 (saturated zone)",
            }
    return {
        "artifact": os.path.relpath(INCUMBENT_ARTIFACT, ROOT),
        "sha256_12": _artifact_sha(INCUMBENT_ARTIFACT),
        "identity": "UNKNOWN (no cand trace found; fallback to default)",
        "is_current_incumbent": False,
        "current_incumbent": "%s / %s" % (incumbent_submission, incumbent_commit),
        "saturation_note": "",
    }


def aggregate(cache_root, seeds, seats, expansion_results_root):
    """Paired cand-vs-ctrl descriptive decomposition, per seed cluster (both seats)."""
    clusters, missing = {}, []
    per_item = {}
    for seed in seeds:
        for seat in seats:
            cp = trace_path(cache_root, "cand", seed, seat)
            kp = trace_path(cache_root, "ctrl", seed, seat)
            if not (os.path.exists(cp) and os.path.exists(kp)):
                missing.append({"seed": seed, "seat": seat,
                                "cand": os.path.exists(cp), "ctrl": os.path.exists(kp)})
                continue
            cs, ks = summarize_trace(cp), summarize_trace(kp)
            cf, kf = _flatten(cs), _flatten(ks)
            acc = clusters.setdefault(seed, {"seats": 0, "delta": {}, "cand": {}, "ctrl": {}})
            acc["seats"] += 1
            for key in cf:
                if cf[key] is None or kf.get(key) is None:
                    continue
                acc["delta"][key] = acc["delta"].get(key, 0) + (cf[key] - kf[key])
                acc["cand"][key] = acc["cand"].get(key, 0) + cf[key]
                acc["ctrl"][key] = acc["ctrl"].get(key, 0) + kf[key]
            for field in ("sell_units", "sell_revenue", "buy_units", "buy_cost",
                          "harvest_units", "crop_yield_accrual", "animal_yield_accrual"):
                for role in ("own", "opp"):
                    d = _per_item_delta(cs, ks, field, role)
                    tgt = per_item.setdefault("%s.%s" % (field, role), {})
                    for k, v in d.items():
                        tgt[k] = round(tgt.get(k, 0) + v, 2)

    strat = load_expansion_stratification(expansion_results_root)
    pos, neg = set(strat["positive_seeds"]), set(strat["negative_seeds"])
    opp = _opponent_block_from_traces(cache_root, seeds, seats)
    scope_limit = (SCOPE_LIMIT
                   if not opp["is_current_incumbent"] else
                   "Clean re-verify: evaluates the CURRENT incumbent (55475353/6ad08fe) "
                   "with a clean fixed_expansion_targets-OFF baseline, to resolve the Q52 "
                   "control-misbinding sign conflict. NOT a causal generalization; NOT "
                   "promotion evidence; NOT upload authorization.")

    def block(seed_set, name):
        rows = [c for s, c in clusters.items() if (seed_set is None or s in seed_set)]
        n = len(rows)
        if not n:
            return {"name": name, "n_clusters": 0}
        keys = sorted({k for r in rows for k in r["delta"]})
        return {
            "name": name,
            "n_clusters": n,
            "mean_paired_delta": {k: round(sum(r["delta"].get(k, 0) for r in rows) / n, 2)
                                  for k in keys},
            "mean_cand": {k: round(sum(r["cand"].get(k, 0) for r in rows) / n, 2)
                          for k in keys},
            "mean_ctrl": {k: round(sum(r["ctrl"].get(k, 0) for r in rows) / n, 2)
                          for k in keys},
        }

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "scope_limit": scope_limit,
        "causal_claim": False,
        "metric_name": "descriptive contribution decomposition",
        "metric_note": ("Category totals describe CO-OCCURRENCE with the observed "
                        "displacement. Production, sales, market inventory and opponent "
                        "revenue are simultaneous outcomes; these numbers do not "
                        "identify a causal component. Component ablation is a separate "
                        "preregistration."),
        "opponent": opp,
        "stratification": strat,
        "all_seeds": block(None, "all_seeds_descriptive"),
        "exploratory_slices": {
            "positive_margin_seeds": block(pos, "positive_slice_exploratory"),
            "negative_margin_seeds": block(neg, "negative_slice_exploratory"),
        },
        "per_item_delta_totals": per_item,
        "per_cluster": {str(s): {k: round(v, 2) for k, v in c["delta"].items()}
                        for s, c in sorted(clusters.items())},
        "missing_pairs": missing,
    }


# --------------------------------------------------------------------------- #
# smoke checks (prereg implementation_order step 2 & 3)
# --------------------------------------------------------------------------- #
def smoke_checks(cache_root, seed, seat):
    cp = trace_path(cache_root, "cand", seed, seat)
    kp = trace_path(cache_root, "ctrl", seed, seat)
    checks, ok_all = [], True

    def add(name, ok, detail):
        nonlocal ok_all
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        ok_all = ok_all and bool(ok)

    if not (os.path.exists(cp) and os.path.exists(kp)):
        add("traces_exist", False, {"cand": cp, "ctrl": kp})
        return {"pass": False, "checks": checks}
    add("traces_exist", True, {"cand": os.path.relpath(cp, ROOT),
                               "ctrl": os.path.relpath(kp, ROOT)})

    cs, ks = summarize_trace(cp), summarize_trace(kp)
    ch, kh = cs["header"], ks["header"]

    # 1) same seed / seat / opponent alignment
    aligned = {k: (ch.get(k), kh.get(k)) for k in
               ("seed", "seat", "own_player", "opponent", "opponent_artifact_sha256_12",
                "turns_per_day", "schema_version")}
    add("alignment_seed_seat_opponent",
        all(a == b for a, b in aligned.values()),
        {k: {"cand": a, "ctrl": b} for k, (a, b) in aligned.items()})
    # 1b) the two arms must differ ONLY in the toggled layer(s): cand enables the
    # candidate layer, ctrl disables it; routing + params_by_layer stay identical.
    c_over, k_over = ch.get("spec_override") or {}, kh.get("spec_override") or {}
    c_layers, k_layers = c_over.get("layers", {}), k_over.get("layers", {})
    layer_keys = set(c_layers) | set(k_layers)
    diff_ok = (ch.get("arm") == "cand" and kh.get("arm") == "ctrl"
               and bool(layer_keys)
               and c_over.get("routing") == k_over.get("routing")
               and c_over.get("params_by_layer") == k_over.get("params_by_layer")
               and all(c_layers.get(k) != k_layers.get(k) for k in layer_keys))
    add("arms_differ_only_by_override", diff_ok,
        {"cand_layers": c_layers, "ctrl_layers": k_layers,
         "routing_match": c_over.get("routing") == k_over.get("routing"),
         "params_match": c_over.get("params_by_layer") == k_over.get("params_by_layer"),
         "layer_keys": sorted(layer_keys)})

    # 2) trace row continuity
    for arm, s in (("cand", cs), ("ctrl", ks)):
        turns = s["turn_indices"]
        contiguous = bool(turns) and turns == list(range(turns[0], turns[0] + len(turns)))
        add("turn_rows_contiguous_%s" % arm, contiguous,
            {"n_turn_rows": len(turns),
             "first": turns[0] if turns else None,
             "last": turns[-1] if turns else None,
             "expected_contiguous_from_first": contiguous})
        add("status_done_%s" % arm, s.get("status") == "DONE", {"status": s.get("status")})

    # 3) final cash / margin == engine state
    for arm, s in (("cand", cs), ("ctrl", ks)):
        own_cash = s.get("own_final_cash")
        opp_cash = s.get("opp_final_cash")
        reward = s.get("engine_state_own_reward")
        opp_reward = s.get("engine_state_opp_reward")
        margin = s.get("own_final_margin")
        add("final_cash_matches_engine_state_%s" % arm,
            own_cash == reward and opp_cash == opp_reward,
            {"own_final_cash": own_cash, "engine_state_own_reward": reward,
             "opp_final_cash": opp_cash, "engine_state_opp_reward": opp_reward})
        add("margin_equals_cash_difference_%s" % arm,
            margin is not None and own_cash is not None and opp_cash is not None
            and abs(margin - (own_cash - opp_cash)) < 1e-9,
            {"own_final_margin": margin, "own_minus_opp": (own_cash - opp_cash)
             if (own_cash is not None and opp_cash is not None) else None})
        add("last_snapshot_cash_matches_final_%s" % arm,
            s.get("last_turn_own_cash") == own_cash
            and s.get("last_turn_opp_cash") == opp_cash,
            {"last_turn_own_cash": s.get("last_turn_own_cash"),
             "own_final_cash": own_cash,
             "last_turn_opp_cash": s.get("last_turn_opp_cash"),
             "opp_final_cash": opp_cash})

    # event capture sanity: the shared-market channel must actually be populated
    add("market_events_captured",
        sum(cs["sell_units"]["own"].values()) > 0 and sum(cs["sell_units"]["opp"].values()) > 0,
        {"cand_own_sell_units": sum(cs["sell_units"]["own"].values()),
         "cand_opp_sell_units": sum(cs["sell_units"]["opp"].values())})
    add("inventory_before_after_present",
        _has_inventory_before_after(cp), {"trace": os.path.relpath(cp, ROOT)})
    add("animal_fields_declared",
        ch.get("animal_fields") in ("available", "unavailable"),
        {"animal_fields": ch.get("animal_fields")})

    return {
        "pass": ok_all,
        "seed": seed,
        "seat": seat,
        "scope_limit": SCOPE_LIMIT,
        "note": ("Smoke verifies alignment, row continuity and cash/margin consistency "
                 "with engine state only. It does NOT reconstruct the ledger from "
                 "orders (implementation boundary #1)."),
        "checks": checks,
        "cand_summary": _flatten(cs),
        "ctrl_summary": _flatten(ks),
    }


def _has_inventory_before_after(path):
    for row in _iter_rows(path):
        if row.get("kind") == "market_commit" and row.get("accepted"):
            return ("inventory_before_order" in row and "inventory_after_order" in row
                    and "order_sequence" in row)
    return False


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main():
    global INCUMBENT_ARTIFACT
    ap = argparse.ArgumentParser(
        description="Q53 descriptive event-level trace decomposition (NOT causal, "
                    "NOT promotion evidence).")
    ap.add_argument("--spec",
                    default=os.path.join("src", "agent", "experiments", "specs",
                                         "reverify_option_consumer_v1.json"))
    ap.add_argument("--cache-root",
                    default=os.path.join("src", "agent", "experiments", "results",
                                         "attribution_q53"))
    ap.add_argument("--incumbent-seeds", default="300-363",
                    help="Q52 frozen-artifact block, reused as POST-OUTCOME strata.")
    ap.add_argument("--incumbent-path", default=INCUMBENT_ARTIFACT)
    ap.add_argument("--q52-root", default=DEFAULT_EXPANSION_RESULTS)
    ap.add_argument("--seats", default="0,1")
    ap.add_argument("--arms", default="cand,ctrl")
    ap.add_argument("--workers", type=int, default=1,
                    help="Serial by default: each worker holds a frozen-artifact "
                         "subprocess, and concurrent ones caused the Q52 OOM.")
    ap.add_argument("--turn-snapshots", choices=("all", "day"), default="day",
                    help="'all' = every turn (smoke), 'day' = day boundaries only.")
    ap.add_argument("--smoke", action="store_true",
                    help="Single seed, single seat, both arms, per-turn snapshots, "
                         "then run the alignment/continuity/cash checks.")
    ap.add_argument("--aggregate-only", action="store_true")
    args = ap.parse_args()

    INCUMBENT_ARTIFACT = os.path.abspath(args.incumbent_path)
    cache_root = os.path.abspath(args.cache_root)
    seeds = _parse_seeds(args.incumbent_seeds) or DEFAULT_SEEDS
    seats = [int(x) for x in args.seats.split(",") if x.strip() != ""]
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    spec = {}
    spec_path = args.spec if os.path.isabs(args.spec) else os.path.join(ROOT, args.spec)
    if os.path.exists(spec_path):
        with open(spec_path, encoding="utf-8") as fh:
            spec = json.load(fh)
    else:
        print("spec not found: %s" % spec_path)
        return 2

    turn_snapshots = args.turn_snapshots
    if args.smoke:
        seeds, seats, arms, turn_snapshots = seeds[:1], seats[:1], list(ARMS), "all"
        print("SMOKE: seed=%d seat=%d arms=%s turn_snapshots=all"
              % (seeds[0], seats[0], arms))

    os.makedirs(cache_root, exist_ok=True)
    if not args.aggregate_only:
        if not os.path.exists(INCUMBENT_ARTIFACT):
            print("frozen artifact not found: %s" % INCUMBENT_ARTIFACT)
            return 2
        t0 = time.time()
        done, failed = run_all(seeds, spec, seats, arms, cache_root,
                               INCUMBENT_ARTIFACT, turn_snapshots, args.workers)
        print("ran %d episodes (%d failed) in %.1fs" % (done, failed, time.time() - t0))

    if args.smoke:
        report = smoke_checks(cache_root, seeds[0], seats[0])
        out = os.path.join(cache_root, "smoke_report.json")
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
        print("=== SMOKE %s ===" % ("PASS" if report["pass"] else "FAIL"))
        for c in report["checks"]:
            print("  [%s] %s" % ("ok" if c["pass"] else "FAIL", c["check"]))
            if not c["pass"]:
                print("        %s" % json.dumps(c["detail"], ensure_ascii=False)[:600])
        print("wrote %s" % out)
        return 0 if report["pass"] else 1

    res = aggregate(cache_root, seeds, seats, os.path.abspath(args.expansion_results_root))
    out = os.path.join(cache_root, "descriptive_decomposition.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)
    st = res["stratification"]
    if st["n_clusters"] == 0:
        sys.stderr.write(
            "[trace_attribution] WARN: Q52 stratification EMPTY (n_clusters=0) -> exploratory slice "
            "empty. Check --q52-root points at the parent results dir (.../reverify_q52) "
            "or the per-candidate dir (.../reverify_q52/option_consumer_v1); both forms "
            "are now accepted.\n")
    print("=== Q53 descriptive decomposition (NOT causal) ===")
    print("stratification: %d clusters -> %d positive / %d negative / %d zero"
          % (st["n_clusters"], st["n_positive"], st["n_negative"], st["n_zero"]))
    blk = res["all_seeds"]
    print("all_seeds: n_clusters=%d" % blk.get("n_clusters", 0))
    for key in ("own_final_cash", "opp_final_cash", "own_final_margin",
                "own_sell_units", "opp_sell_units", "own_sell_revenue",
                "opp_sell_revenue", "own_harvest_units", "opp_harvest_units",
                "own_land_purchases", "market_inventory_mean_total"):
        v = blk.get("mean_paired_delta", {}).get(key)
        if v is not None:
            print("  mean_paired_delta %-28s %+.2f" % (key, v))
    if res["missing_pairs"]:
        print("missing pairs: %d (run the full sweep before reading this)"
              % len(res["missing_pairs"]))
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
