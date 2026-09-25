"""G1: clone the top of the field from public replay data, then judge it by re-simulation.

  --build-cache  encode the 47 audited third-party episodes into float32/int16 tensors once
  --train        masked cross-entropy cloning on the train split, scored on the held-out split

Every unit-verb decision is emitted through the observation-only legal mask from encoder.py, so
an illegal farm verb cannot come out of the actor. Pairing follows tools/replay_agent.py: the
action taken from the observation on row t is stored on row t+1.
"""
from __future__ import annotations

import argparse, datetime, json, os, sys

os.environ.setdefault("PYTHONHASHSEED", "0")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "..")))

from src.agent.experiments.spatial_memory_rl import clone_data as cd           # noqa: E402
from src.agent.experiments.spatial_memory_rl import encoder as enc             # noqa: E402

MAX_UNITS = 17                       # farmer + 16 hands (16 is the max seen in the data)
MARKET_SLOTS = 10                    # engine maxMarketOrdersPerTurn
DAY_TURNS = 24
UNIT_ORDER = enc.MOVES + enc.TILE_VERBS
UNIT_INDEX = {v: i for i, v in enumerate(UNIT_ORDER)}
MARKET_ORDER = ["NONE"] + cd.MARKET_VERBS
ITEM_ORDER = ["NONE"] + enc.PRODUCTS + enc.ANIMALS
QTY_BUCKETS = [0, 1, 2, 3, 5, 10]    # bucket index = the last edge the quantity reaches
GRID_W, UNIT_W = enc.BOARD * enc.BOARD * 15, 13
CTX_W = len(enc.CROPS) + len(enc.PRODUCTS) * 3 + 5      # seeds + shed + prices + supply + globals
CACHE = r"D:/project/kaggriculture/.research/clone_cache_20260925"
WEIGHTS = os.path.join(CACHE, "clone.pt")
RESULTS = os.path.abspath(os.path.join(HERE, "..", "results", "spatial_memory_rl_20260925"))
FIELDS = ("unit_verb", "unit_item", "unit_qty", "mkt_verb", "mkt_item", "mkt_qty")
HEAD_OF = {"unit_verb": "iverb", "unit_item": "iitem", "unit_qty": "iiq",
           "mkt_verb": "mverb", "mkt_item": "mitem", "mkt_qty": "mqty"}


def qty_bucket(n):
    b = 0
    for i, edge in enumerate(QTY_BUCKETS):
        if n >= edge:
            b = i
    return b


def step_index(obs, row):
    if isinstance(obs.get("step"), int):
        return obs["step"]
    return (obs.get("day") or 0) * DAY_TURNS + (obs.get("hour") or 0)


def encode_step(obs, action, row):
    """One (observation, action) pair -> fixed-width feature rows and label vectors."""
    import numpy as np
    obs = dict(obs)
    obs.setdefault("step", step_index(obs, row))
    obs["step"] = obs["step"] if isinstance(obs["step"], int) else step_index(obs, row)
    e = enc.encode(obs)
    farm, private = obs["farms"][obs["player"]], obs["private"]
    grid = np.asarray(e["grid"], dtype="float32").reshape(-1)
    units = np.zeros((MAX_UNITS, UNIT_W), dtype="float32")
    for i, vec in enumerate(e["units"][:MAX_UNITS]):
        units[i, :len(vec)] = vec
    ctx = np.asarray(e["seeds"] + e["shed"] + e["prices"] + e["supply"] + e["globals"], dtype="float32")
    positions = [farm["farmer"]] + list(farm.get("hands") or [])
    unit_mask = np.zeros((MAX_UNITS, len(UNIT_ORDER)), dtype="uint8")
    for i, pos in enumerate(positions[:MAX_UNITS]):
        x, y = pos
        foot = farm["tiles"][y][x] if 0 <= x < enc.BOARD and 0 <= y < enc.BOARD else "LOCKED"
        legal = enc.legal_tile_mask(farm, private, foot, x, y, private.get("seeds") or {})
        for v, idx in UNIT_INDEX.items():
            unit_mask[i, idx] = 1 if legal.get(v) else 0
    played = ([action["farmer"]] if isinstance(action.get("farmer"), list) and action.get("farmer") else []) \
        + [h for h in (action.get("hands") or []) if isinstance(h, list) and h]
    unit_verb = np.full(MAX_UNITS, -1, dtype="int16")
    unit_item = np.zeros(MAX_UNITS, dtype="int16")
    unit_qty = np.zeros(MAX_UNITS, dtype="int16")
    dropped_illegal = 0
    for i, v in enumerate(played[:MAX_UNITS]):
        if v[0] not in UNIT_INDEX:
            continue
        idx = UNIT_INDEX[v[0]]
        if i >= len(positions) or unit_mask[i, idx] == 0:
            dropped_illegal += 1          # the 0.06% the mask rejects (once-per-day no-ops etc.)
            continue
        unit_verb[i] = idx
        if len(v) > 1:
            unit_item[i] = ITEM_ORDER.index(v[1]) if v[1] in ITEM_ORDER else 0
        if len(v) > 2 and isinstance(v[2], (int, float)):
            unit_qty[i] = qty_bucket(int(v[2]))
    mkt_verb = np.zeros(MARKET_SLOTS, dtype="int16")
    mkt_item = np.zeros(MARKET_SLOTS, dtype="int16")
    mkt_qty = np.zeros(MARKET_SLOTS, dtype="int16")
    for j, s in enumerate((action.get("market") or [])[:MARKET_SLOTS]):
        if not (isinstance(s, list) and s and isinstance(s[0], str)) or s[0] not in cd.MARKET_VERBS:
            continue                      # engine tags (INVALID/NOOP/IGNORED) are not imitable orders
        mkt_verb[j] = MARKET_ORDER.index(s[0])
        if len(s) > 1:
            mkt_item[j] = ITEM_ORDER.index(s[1]) if s[1] in ITEM_ORDER else 0
        if len(s) > 2 and isinstance(s[2], (int, float)):
            mkt_qty[j] = qty_bucket(int(s[2]))
    return {"grid": grid, "units": units.reshape(-1), "ctx": ctx, "unit_mask": unit_mask,
            "unit_verb": unit_verb, "unit_item": unit_item, "unit_qty": unit_qty,
            "mkt_verb": mkt_verb, "mkt_item": mkt_item, "mkt_qty": mkt_qty,
            "n_units": np.asarray(len(positions), dtype="int16"),
            "dropped_illegal": np.asarray(dropped_illegal, dtype="int16")}


def np_pack(path):
    import numpy as np
    with np.load(path) as z:
        return {k: z[k] for k in z.files}


def build_cache():
    import numpy as np
    os.makedirs(CACHE, exist_ok=True)
    manifest, dropped, labels_total = {}, 0, 0
    for ep, path in cd.third_party_episodes():
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        steps = d["steps"]
        for seat in (0, 1):
            rows = []
            for t in range(len(steps) - 1):
                obs = steps[t][seat].get("observation")
                action = steps[t + 1][seat].get("action")
                if not isinstance(obs, dict) or "farms" not in obs or not isinstance(action, dict):
                    continue
                obs = dict(obs)
                obs["player"] = seat
                rows.append(encode_step(obs, action, t))
            dropped += int(sum(int(r["dropped_illegal"]) for r in rows))
            labels_total += sum(int((r["unit_verb"] >= 0).sum()) for r in rows)
            stacked = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
            np.savez_compressed(os.path.join(CACHE, f"ep{ep}_seat{seat}.npz"), **stacked)
            manifest[f"ep{ep}_seat{seat}"] = {"episode": ep, "seat": seat, "teams": teams,
                                              "split": cd.split_of(ep, teams), "steps": len(rows)}
        print("cached", ep, "|".join(teams), flush=True)
    with open(os.path.join(CACHE, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)
    print(f"sequences {len(manifest)}  unit labels kept {labels_total}  dropped by mask {dropped}")


def build_model(torch, hidden=192):
    class Clone(torch.nn.Module):
        """Grid + per-unit rows + shared context, GRU memory over the season, masked slot heads."""

        def __init__(self):
            super().__init__()
            self.grid = torch.nn.Linear(GRID_W, 256)
            self.unit_enc = torch.nn.Linear(UNIT_W, 32)
            self.ctx = torch.nn.Linear(CTX_W, 64)
            self.trunk = torch.nn.Linear(256 + 64 + MAX_UNITS * 32, hidden)
            self.gru = torch.nn.GRUCell(hidden, hidden)
            self.slot = torch.nn.Embedding(MAX_UNITS, 16)
            self.mslot = torch.nn.Embedding(MARKET_SLOTS, 16)
            hid2 = 128
            self.verb = torch.nn.Sequential(torch.nn.Linear(hidden + 32 + 16, hid2), torch.nn.ReLU(),
                                            torch.nn.Linear(hid2, len(UNIT_ORDER)))
            self.uitem = torch.nn.Linear(hidden + 32 + 16, len(ITEM_ORDER))
            self.uqty = torch.nn.Linear(hidden + 32 + 16, len(QTY_BUCKETS))
            self.mmix = torch.nn.Sequential(torch.nn.Linear(hidden + 16, hid2), torch.nn.ReLU())
            self.mverb = torch.nn.Linear(hid2, len(MARKET_ORDER))
            self.mitem = torch.nn.Linear(hid2, len(ITEM_ORDER))
            self.mqty = torch.nn.Linear(hid2, len(QTY_BUCKETS))

        def forward(self, one_step, hidden_state):
            """one_step = dict of [B, ...] tensors for a single engine turn."""
            b = hidden_state.shape[0]
            g = torch.relu(self.grid(one_step["grid"]))
            uper = self.unit_enc(one_step["units"].view(b, MAX_UNITS, UNIT_W))
            z = torch.relu(self.trunk(torch.cat([g, torch.relu(self.ctx(one_step["ctx"])),
                                                 uper.reshape(b, -1)], 1)))
            h = self.gru(z, hidden_state)
            urep = torch.cat([h[:, None, :].expand(b, MAX_UNITS, h.shape[1]), uper,
                              self.slot.weight[:MAX_UNITS][None].expand(b, MAX_UNITS, 16)], 2)
            uflat = urep.reshape(b * MAX_UNITS, -1)
            mrep = torch.cat([h[:, None, :].expand(b, MARKET_SLOTS, h.shape[1]),
                              self.mslot.weight[None].expand(b, MARKET_SLOTS, 16)], 2)
            mm = self.mmix(mrep.reshape(b * MARKET_SLOTS, -1))
            return h, {"iverb": self.verb(uflat).view(b, MAX_UNITS, -1),
                       "iitem": self.uitem(uflat).view(b, MAX_UNITS, -1),
                       "iiq": self.uqty(uflat).view(b, MAX_UNITS, -1),
                       "mverb": self.mverb(mm).view(b, MARKET_SLOTS, -1),
                       "mitem": self.mitem(mm).view(b, MARKET_SLOTS, -1),
                       "mqty": self.mqty(mm).view(b, MARKET_SLOTS, -1)}

    return Clone()


def run_training(epochs, hidden, lr, seed, day=DAY_TURNS):
    import torch
    import torch.nn.functional as F
    torch.manual_seed(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    with open(os.path.join(CACHE, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)

    def split(which):
        keys = sorted(k for k, v in man.items() if v["split"] == which and v["steps"] > 700)
        packs = [np_pack(os.path.join(CACHE, k + ".npz")) for k in keys]
        return keys, {f: torch.stack([torch.from_numpy(p[f]) for p in packs]).to(device)
                      for f in packs[0]}

    tr_keys, tr = split("train")
    ho_keys, ho = split("held_out")
    model = build_model(torch, hidden).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    n_steps = int(tr["unit_verb"].shape[1])

    def ce(logits, target, weight=None):
        b, s, c = logits.shape
        flat, tg = logits.reshape(-1, c), target.reshape(-1).long()
        keep = tg >= 0
        if int(keep.sum()) == 0:
            return logits.sum() * 0.0
        return F.cross_entropy(flat[keep], tg[keep], weight=weight)

    # The market head's cheapest solution is "never place an order" (85%+ of slots are empty),
    # so NONE is down-weighted and the item/quantity heads are trained only on slots that
    # really carry an order.
    MARKET_CLASS_WEIGHT = torch.tensor([0.05] + [1.0] * (len(MARKET_ORDER) - 1), device=device)

    def order_only(verb_row, field_row):
        """Keep an item/quantity label only where the slot really carries an order."""
        return field_row.masked_fill(verb_row == 0, -1)

    def masked_verb_logits(lg, mask_row):
        return lg["iverb"].masked_fill(mask_row == 0, -1e4)

    ARG_VERB_IDS = torch.tensor([UNIT_ORDER.index(v) for v in ("PLANT", "PICKUP", "PLACE")], device=device)

    def unit_arg_only(verb_row, field_row):
        return field_row.masked_fill(~torch.isin(verb_row, ARG_VERB_IDS), -1)

    def supervised_targets(src, t):
        verb = src["unit_verb"][:, t]
        mkt = src["mkt_verb"][:, t]
        return {"iverb": verb, "iitem": unit_arg_only(verb, src["unit_item"][:, t]),
                "iiq": unit_arg_only(verb, src["unit_qty"][:, t]), "mverb": mkt,
                "mitem": order_only(mkt, src["mkt_item"][:, t]),
                "mqty": order_only(mkt, src["mkt_qty"][:, t])}

    def step_loss(model, src, h, t):
        one = {k: src[k][:, t] for k in ("grid", "units", "ctx")}
        h, lg = model(one, h)
        lg["iverb"] = masked_verb_logits(lg, src["unit_mask"][:, t])
        tg = supervised_targets(src, t)
        loss = (ce(lg["iverb"], tg["iverb"])
                + 0.3 * ce(lg["iitem"], tg["iitem"])
                + 0.3 * ce(lg["iiq"], tg["iiq"])
                + ce(lg["mverb"], tg["mverb"], weight=MARKET_CLASS_WEIGHT)
                + 0.3 * ce(lg["mitem"], tg["mitem"])
                + 0.3 * ce(lg["mqty"], tg["mqty"]))
        return h, lg, loss

    def score(data, keys):
        model.eval()
        h = torch.zeros(len(keys), hidden, device=device)
        agg = {f: [0, 0] for f in FIELDS}
        with torch.no_grad():
            for t in range(data["unit_verb"].shape[1]):
                h, lg, _ = step_loss(model, data, h, t)
                tg = supervised_targets(data, t)
                for f in FIELDS:
                    pred = lg[HEAD_OF[f]].argmax(-1)
                    truth = tg[HEAD_OF[f]]
                    keep = truth >= 0
                    agg[f][0] += int(((pred == truth) & keep).sum())
                    agg[f][1] += int(keep.sum())
        return {f: round(hit / max(1, n), 4) for f, (hit, n) in agg.items()}

    history = []
    for epoch in range(epochs):
        model.train()
        h = torch.zeros(len(tr_keys), hidden, device=device)
        loss_sum, chunks = 0.0, 0
        for lo in range(0, n_steps, day):
            hi = min(lo + day, n_steps)
            opt.zero_grad()
            h = h.detach()                       # gradient flows within a day, not across days
            part = 0.0
            for t in range(lo, hi):
                h, _, loss = step_loss(model, tr, h, t)
                part = part + loss
            day_loss = part / (hi - lo)
            day_loss.backward()
            opt.step()
            loss_sum += float(day_loss.detach().item())
            chunks += 1
        held = score(ho, ho_keys)
        history.append({"epoch": epoch + 1, "mean_chunk_loss": round(loss_sum / max(1, chunks), 4),
                        "held_out_match": held})
        print(json.dumps(history[-1]), flush=True)
        torch.save({"state": model.state_dict(), "hidden": hidden, "epochs": epoch + 1,
                    "train_sequences": len(tr_keys), "heldout_sequences": len(ho_keys),
                    "held_out_match": held, "seed": seed, "device": device}, WEIGHTS)
    return {"history": history, "train_sequences": len(tr_keys), "heldout_sequences": len(ho_keys),
            "config": {"epochs": epochs, "hidden": hidden, "lr": lr, "seed": seed,
                       "day_chunk": day, "device": device}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-cache", action="store_true")
    ap.add_argument("--train", action="store_true")
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--hidden", type=int, default=192)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.build_cache:
        build_cache()
    elif a.train:
        res = run_training(a.epochs, a.hidden, a.lr, a.seed)
        out = os.path.join(RESULTS, "G1_clone_training.json")
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"captured_at": datetime.datetime.now(datetime.timezone.utc)
                       .isoformat(timespec="seconds"),
                       "kind": "g1_clone_training",
                       "source": "python src/agent/experiments/spatial_memory_rl/clone_train.py --train",
                       "card_id": "CARD-SPATIAL-MEMORY-RL-20260925", **res}, fh, indent=1)
        print("wrote", out)


if __name__ == "__main__":
    main()
