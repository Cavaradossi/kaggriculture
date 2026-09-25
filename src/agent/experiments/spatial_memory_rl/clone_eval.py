"""G1 evaluation: baselines first, then the clone actually plays held-out seasons.

Two questions, in this order:
  1) does the clone beat a slot-conditional frequency table on the held-out episodes?
     (a verb rate alone means nothing without its majority-class baseline)
  2) can the actor play a full season legally against the recorded opponent, and how close
     does its terminal cash come to what that team earned?
"""
from __future__ import annotations

import argparse, datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("PYTHONHASHSEED", "0")

from src.agent.experiments.spatial_memory_rl import clone_data as cd       # noqa: E402
from src.agent.experiments.spatial_memory_rl import clone_train as ct      # noqa: E402
from tools.replay_agent import replay_agent_from_steps                     # noqa: E402


def load_model(torch, device):
    ck = torch.load(ct.WEIGHTS, map_location=device, weights_only=False)
    model = ct.build_model(torch, ck["hidden"]).to(device)
    model.load_state_dict(ck["state"])
    model.eval()
    return model, ck


def slot_unigram_baseline(torch, counts):
    """Per (slot, verb) frequency table fitted on the train split; argmax is the baseline."""
    import numpy as np
    table = np.zeros((ct.MAX_UNITS, len(ct.UNIT_ORDER)), dtype="float64")
    for path in counts:
        with np.load(path) as z:
            tgt, mask = z["unit_verb"], z["unit_mask"]
        for i in range(ct.MAX_UNITS):
            col = tgt[:, i]
            ok = col >= 0
            table[i] += np.bincount(col[ok], minlength=len(ct.UNIT_ORDER))
    best = table.argmax(1)
    hit = tot = none_slots = all_slots = 0
    for path in counts:
        with np.load(path) as z:
            tgt, mask, mv = z["unit_verb"], z["unit_mask"], z["mkt_verb"]
        for i in range(ct.MAX_UNITS):
            col = tgt[:, i]
            ok = col >= 0
            hit += int(((col == best[i]) & ok).sum())
            tot += int(ok.sum())
        none_slots += int((mv == 0).sum())
        all_slots += int(mv.size)
    return {"held_out_unit_verb_baseline": round(hit / max(1, tot), 4), "samples": tot,
            "held_out_market_slot_is_no_order": round(none_slots / max(1, all_slots), 4),
            "note": "an all-NONE market head scores exactly held_out_market_slot_is_no_order"}


def action_from_logits(pick, unit_index):
    """pick = {verb, item, qty} per slot -> an engine action dict.

    An emitted argument of NONE or quantity 0 is a silent no-op to the engine, so an order the
    head chose is assembled into the smallest executable form instead of being emitted empty.
    """
    def item_of(sel):
        chosen = ct.ITEM_ORDER[sel["item"]]
        return chosen if chosen != "NONE" else "WHEAT"

    def qty_of(sel):
        return max(1, ct.QTY_BUCKETS[sel["qty"]])

    def one(sel):
        verb = ct.UNIT_ORDER[sel["verb"]]
        if verb == "PLANT":
            return [verb, item_of(sel)]
        if verb in ("PICKUP", "PLACE"):
            return [verb, item_of(sel), qty_of(sel)]
        return [verb]
    farmer = one(pick[0])
    hands = [one(pick[i]) for i in range(1, unit_index)]
    market = []
    for sel in pick["market"]:
        verb = ct.MARKET_ORDER[sel["verb"]]
        if verb == "NONE":
            continue
        if verb in ("HIRE", "BUY_LAND"):
            market.append([verb])
        else:
            market.append([verb, item_of(sel), qty_of(sel)])
    return {"farmer": farmer, "hands": hands, "market": market}


def make_actor(model, torch, hidden, device):
    state = {"h": None, "last_step": None, "illegal_chosen": 0, "steps": 0,
             "orders_issued": 0, "unit_verbs_non_pass": 0}

    def actor(observation, _configuration=None):
        import numpy as np
        obs = observation if isinstance(observation, dict) else {}
        if "farms" not in obs:
            return {"farmer": ["PASS"], "hands": [], "market": []}
        step = obs.get("step")
        if not isinstance(step, int):
            step = (obs.get("day") or 0) * 24 + (obs.get("hour") or 0)
        if state["last_step"] is None or step <= state["last_step"]:
            state["h"] = None
        state["last_step"] = step
        feats = ct.encode_step(obs, {}, step)
        n_units = int(feats["n_units"])
        with torch.no_grad():
            tens = {k: torch.from_numpy(feats[k][None]).to(device) for k in ("grid", "units", "ctx")}
            mask = torch.from_numpy(feats["unit_mask"][None]).to(device)
            if state["h"] is None:
                state["h"] = torch.zeros(1, hidden, device=device)
            state["h"], lg = model(tens, state["h"])
            iverb = lg["iverb"].masked_fill(mask == 0, -1e4).argmax(-1)[0]
            iitem, iiq = lg["iitem"].argmax(-1)[0], lg["iiq"].argmax(-1)[0]
            m = list(zip(lg["mverb"].argmax(-1)[0].tolist(), lg["mitem"].argmax(-1)[0].tolist(),
                         lg["mqty"].argmax(-1)[0].tolist()))
        pick = {i: {"verb": int(iverb[i]), "item": int(iitem[i]), "qty": int(iiq[i])}
                for i in range(n_units)}
        pick["market"] = [{"verb": v, "item": i, "qty": q} for v, i, q in m]
        action = action_from_logits(pick, n_units)
        state["steps"] += 1
        state["orders_issued"] += len(action["market"])
        state["unit_verbs_non_pass"] += sum(1 for v in [action["farmer"]] + action["hands"]
                                            if v and v[0] != "PASS")
        return action

    return actor, state


def resimulate(model, torch, hidden, device, limit=None):
    from kaggle_environments import make
    paths = {int(ep): p for ep, p in cd.third_party_episodes()}
    with open(os.path.join(ct.CACHE, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    held = sorted({v["episode"] for v in man.values() if v["split"] == "held_out"})
    rows = []
    for ep in [e for e in held if e in paths][:limit or 99]:
        path = paths[ep]
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        seed = d.get("info", {}).get("seed")
        for our_seat in (0, 1):
            key = f"ep{ep}_seat{our_seat}"
            if key not in man:
                continue
            recorded = (d.get("rewards") or [None, None])[our_seat]
            opponent = replay_agent_from_steps(d["steps"], 1 - our_seat)
            actor, state = make_actor(model, torch, hidden, device)
            agents = [actor, opponent] if our_seat == 0 else [opponent, actor]
            env = make("kaggriculture", {"episodeSteps": 720, "seed": seed})
            env.run(agents)
            got = env.state[our_seat].get("reward")
            statuses = [env.state[i].get("status") for i in (0, 1)]
            rows.append({"episode": ep, "seat": our_seat, "teams": "|".join(
                             str(t) for t in (d.get("info", {}).get("TeamNames") or [])),
                         "recorded_reward": recorded, "clone_reward": got,
                         "ratio": None if not recorded else round(got / recorded, 4),
                         "steps_played": state["steps"], "statuses": statuses,
                         "orders_issued": state["orders_issued"],
                         "unit_verbs_non_pass": state["unit_verbs_non_pass"],
                         "last_step_index": len(env.steps) - 1})
            print(json.dumps(rows[-1]), flush=True)
    return rows


def main():
    import numpy as np
    import torch
    ap = argparse.ArgumentParser()
    ap.add_argument("--resim", type=int, default=4, help="how many held-out episodes to play out")
    ap.add_argument("--out", default=os.path.join(ct.RESULTS, "G1_clone_eval.json"))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, ck = load_model(torch, device)
    with open(os.path.join(ct.CACHE, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    train_paths = [os.path.join(ct.CACHE, k + ".npz") for k, v in man.items() if v["split"] == "train"]
    held_paths = [os.path.join(ct.CACHE, k + ".npz") for k, v in man.items() if v["split"] == "held_out"]
    report = {"captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "kind": "g1_clone_eval", "source": "python src/agent/experiments/spatial_memory_rl/clone_eval.py --resim N",
              "card_id": "CARD-SPATIAL-MEMORY-RL-20260925", "checkpoint": {k: v for k, v in ck.items()
                                                                            if k != "state"},
              "baseline": slot_unigram_baseline(torch, held_paths)}
    # held-out match of the trained model, same metric family as the baseline
    report["held_out_match"] = ck.get("held_out_match")
    report["resimulation"] = resimulate(model, torch, ck["hidden"], device, limit=a.resim)
    ratios = [r["ratio"] for r in report["resimulation"] if r["ratio"]]
    report["summary"] = {"n_resimulated": len(ratios),
                         "cash_ratio_median": float(np.median(ratios)) if ratios else None,
                         "cash_ratio_min": min(ratios) if ratios else None,
                         "cash_ratio_max": max(ratios) if ratios else None,
                         "all_done": all(r["statuses"] == ["DONE", "DONE"] for r in report["resimulation"])}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    print(json.dumps({k: report[k] for k in ("baseline", "held_out_match", "summary")}, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
