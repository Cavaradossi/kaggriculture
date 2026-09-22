"""CARD-BC-PPO-ATOMIC-SIM-20260922 stage S1: clone the shipped entry point and export the weights.

Offline training tool, and the only place torch is allowed on this card's deployment path. The export
is a JSON weight vector that tools/atomic_policy.py reads with its own pure-Python forward, so this
file proves the two agree on the recorded corpus before any engine run is paid for: same features in,
same logits out, same decoded action.

The heads are trained with cross-entropy on the actions the shipped entry point actually issued. A
head is supervised only where the shipped decoder would have read it, so a slot whose verb takes no
argument never teaches the argument head to guess one.

Run:  python tools/atomic_policy_trainer.py --stage clone
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy  # noqa: E402

CARD = "CARD-CLONE-PLAN-IDENTITY-20260922"
PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                      "clone_plan_identity_20260922.json")
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "clone_plan_identity_20260922")
CORPUS = os.path.join(RESULTS, "corpus")

BATCH = 1024
SEED = 20260922
EPOCHS = 120
LEARNING_RATE = 3e-4
WEIGHT_DECAY = 1e-4
AGREEMENT_VERB_LINE = 0.85
AGREEMENT_WEIGHTED_LINE = 0.80
# torch accumulates in float32 with a fixed reduction order and the shipped forward adds float64
# products in slot order, so agreement is bitwise intent, not bitwise arithmetic.
PARITY_LOGIT_TOLERANCE = 1e-5
PARITY_ROWS = 240


def band_seeds(description):
    """Read a registered band such as '1750000-1750095, 96 episodes' back as its seeds."""
    first, _, _ = description.partition(",")
    low, _, high = first.strip().partition("-")
    return set(range(int(low), int(high) + 1))


def registered_bands():
    with open(PREREG, encoding="utf-8") as handle:
        prereg = json.load(handle)
    bands = prereg["data"]["bands"]
    return {name: band_seeds(bands[name]) for name in
            ("fitting", "scoring", "sealed_and_not_read")}


def load_corpus(seeds):
    rows, found = [], set()
    for path in sorted(glob.glob(os.path.join(CORPUS, "seed_*.jsonl"))):
        seed = int(os.path.basename(path)[len("seed_"):-len(".jsonl")])
        if seed not in seeds:
            continue
        with open(path, encoding="utf-8") as handle:
            recorded = [json.loads(line) for line in handle if line.strip()]
        if not recorded:
            continue
        found.add(seed)
        rows.extend(recorded)
    missing = sorted(seeds - found)
    if missing:
        raise SystemExit("corpus missing for seeds %s (record them first, do not shrink the band)"
                         % missing[:8])
    return rows


def head_targets(row):
    """Per-head label matrices with -1 where the shipped decoder would not read that head."""
    live = min(len(row["slot_vectors"]), atomic_policy.MAX_WORKERS)
    width = atomic_policy.MAX_WORKERS
    unit = {"verb": [-1] * width, "argument": [-1] * width, "count": [-1] * width}
    for slot in range(live):
        verb, argument, count = row["unit_targets"][slot]
        unit["verb"][slot] = verb
        if atomic_policy.UNIT_VERBS[verb] in atomic_policy.UNIT_ARGUMENT_VERBS:
            unit["argument"][slot] = argument
            unit["count"][slot] = count
    order = {"verb": [], "item": [], "quantity": []}
    verbs = row["order_targets"]["verb"]
    for slot in range(atomic_policy.ORDER_SLOTS):
        verb = verbs[slot]
        order["verb"].append(verb)
        takes_argument = atomic_policy.ORDER_VERBS[verb] in atomic_policy.ORDER_ARGUMENT_VERBS
        order["item"].append(row["order_targets"]["item"][slot] if takes_argument else -1)
        order["quantity"].append(row["order_targets"]["quantity"][slot] if takes_argument else -1)
    return unit, order


def tensors(rows, device):
    import torch

    features, slots = [], []
    unit_verb, unit_argument, unit_count = [], [], []
    order_verb, order_item, order_quantity = [], [], []
    for row in rows:
        vectors = list(row["slot_vectors"])[:atomic_policy.MAX_WORKERS]
        vectors += [[0.0] * atomic_policy.SLOT_WIDTH] * (atomic_policy.MAX_WORKERS - len(vectors))
        features.append(row["features"])
        slots.append(vectors)
        unit, order = head_targets(row)
        unit_verb.append(unit["verb"])
        unit_argument.append(unit["argument"])
        unit_count.append(unit["count"])
        order_verb.append(order["verb"])
        order_item.append(order["item"])
        order_quantity.append(order["quantity"])
    return {
        "features": torch.tensor(features, dtype=torch.float32, device=device),
        "slots": torch.tensor(slots, dtype=torch.float32, device=device),
        "unit_verb": torch.tensor(unit_verb, dtype=torch.long, device=device),
        "unit_argument": torch.tensor(unit_argument, dtype=torch.long, device=device),
        "unit_count": torch.tensor(unit_count, dtype=torch.long, device=device),
        "order_verb": torch.tensor(order_verb, dtype=torch.long, device=device),
        "order_item": torch.tensor(order_item, dtype=torch.long, device=device),
        "order_quantity": torch.tensor(order_quantity, dtype=torch.long, device=device),
    }


def build_model():
    import torch

    class AtomicClone(torch.nn.Module):
        """One trunk per turn, one slot projection per worker, factorised heads per decision.

        The layout is the exported one: the trunk feeds the order heads directly, and each worker
        slot adds its own projection to the same trunk before its three heads read it.
        """

        def __init__(self):
            super().__init__()
            self.trunk = torch.nn.Linear(atomic_policy.GLOBAL_WIDTH, atomic_policy.TRUNK)
            self.slot = torch.nn.Linear(atomic_policy.SLOT_WIDTH, atomic_policy.TRUNK, bias=False)
            self.unit = torch.nn.ModuleDict(
                {name: torch.nn.Linear(atomic_policy.TRUNK, size)
                 for name, size in atomic_policy.UNIT_HEADS.items()})
            self.order = torch.nn.ModuleDict(
                {name: torch.nn.Linear(atomic_policy.TRUNK, size * atomic_policy.ORDER_SLOTS)
                 for name, size in atomic_policy.ORDER_HEADS.items()})

        def forward(self, features, slots):
            hidden = torch.relu(self.trunk(features))
            per_slot = hidden.unsqueeze(1) + self.slot(slots)
            units = {"unit_verb": self.unit["unit_verb"](per_slot),
                     "unit_argument": self.unit["unit_argument"](per_slot),
                     "unit_count": self.unit["unit_count"](per_slot)}
            orders = {name: self.order[name](hidden).view(-1, atomic_policy.ORDER_SLOTS, size)
                      for name, size in atomic_policy.ORDER_HEADS.items()}
            return units, orders, hidden

    torch.manual_seed(SEED)
    random.seed(SEED)
    return AtomicClone()


def supervised_count(batch):
    return sum(int((batch[name] >= 0).sum()) for name in
               ("unit_verb", "unit_argument", "unit_count", "order_verb", "order_item",
                "order_quantity"))


def loss_of(model, batch):
    import torch.nn.functional as function

    units, orders, _ = model(batch["features"], batch["slots"])
    terms = {
        "unit_verb": function.cross_entropy(units["unit_verb"].flatten(0, 1),
                                            batch["unit_verb"].flatten(), ignore_index=-1),
        "unit_argument": function.cross_entropy(units["unit_argument"].flatten(0, 1),
                                                batch["unit_argument"].flatten(), ignore_index=-1),
        "unit_count": function.cross_entropy(units["unit_count"].flatten(0, 1),
                                             batch["unit_count"].flatten(), ignore_index=-1),
        "order_verb": function.cross_entropy(orders["verb"].flatten(0, 1),
                                             batch["order_verb"].flatten(), ignore_index=-1),
        "order_item": function.cross_entropy(orders["item"].flatten(0, 1),
                                             batch["order_item"].flatten(), ignore_index=-1),
        "order_quantity": function.cross_entropy(orders["quantity"].flatten(0, 1),
                                                 batch["order_quantity"].flatten(), ignore_index=-1),
    }
    return sum(terms.values()), terms


def agreement(model, batch):
    """Top-1 per head over the positions the shipped decoder would actually read, plus the base rate.

    The class shares matter because agreement alone cannot tell a clone from a constant predictor:
    the floor to beat is the majority verb's own share, which is measured per corpus and recorded
    alongside these numbers rather than quoted from an earlier band.
    """
    import torch

    units, orders, _ = model(batch["features"], batch["slots"])
    checks = {"unit_verb": (units["unit_verb"], batch["unit_verb"]),
              "unit_argument": (units["unit_argument"], batch["unit_argument"]),
              "unit_count": (units["unit_count"], batch["unit_count"]),
              "order_verb": (orders["verb"], batch["order_verb"]),
              "order_item": (orders["item"], batch["order_item"]),
              "order_quantity": (orders["quantity"], batch["order_quantity"])}
    heads, class_share, predicted_share = {}, {}, {}
    for name, (logits, labels) in checks.items():
        flat_labels = labels.flatten()
        keep = flat_labels >= 0
        flat_predicted = logits.argmax(dim=-1).flatten()
        live = int(keep.sum())
        supervised = flat_labels[keep]
        heads[name] = {"positions": live,
                       "correct": int((flat_predicted[keep] == supervised).sum())}
        counts = torch.bincount(supervised, minlength=logits.shape[-1])
        predicted_counts = torch.bincount(flat_predicted[keep], minlength=logits.shape[-1])
        class_share[name] = [round(float(value) / max(1, live), 4) for value in counts]
        predicted_share[name] = [round(float(value) / max(1, live), 4)
                                 for value in predicted_counts]
    return {"heads": heads, "teacher_class_share": class_share,
            "clone_class_share": predicted_share}


def export_weights(model, path):
    """Write the trained module out in the flat layout the shipped pure-Python forward reads."""
    weights = {"trunk_w": model.trunk.weight.detach().flatten().tolist(),
               "trunk_b": model.trunk.bias.detach().tolist(),
               "slot_w": model.slot.weight.detach().flatten().tolist()}
    for name in atomic_policy.UNIT_HEADS:
        head = model.unit[name]
        weights[name + "_w"] = head.weight.detach().flatten().tolist()
        weights[name + "_b"] = head.bias.detach().tolist()
    for name in atomic_policy.ORDER_HEADS:
        head = model.order[name]
        weights["order_" + name + "_w"] = head.weight.detach().flatten().tolist()
        weights["order_" + name + "_b"] = head.bias.detach().tolist()
    payload = json.dumps({"schema_version": 1, "card": CARD,
                          "shapes": atomic_policy.shape_report(), "weights": weights},
                         sort_keys=True) + "\n"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(payload)
    # The hash covers the exact bytes on disk, so it is the same identity tools/atomic_policy_export.py
    # recomputes from the file.
    return weights, hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parity_check(model, weights, rows, device):
    """The exported weights must reproduce the torch forward and the shipped decoder, row by row.

    Two independent things are proven here: the pure-Python forward and torch agree on every logit
    the exported file feeds, and the gated decoder the package runs emits the same action as the
    full decoder training saw.
    """
    import torch

    worst_logit_gap = 0.0
    action_mismatches = []
    with torch.no_grad():
        for row in rows[:PARITY_ROWS]:
            vectors = list(row["slot_vectors"])[:atomic_policy.MAX_WORKERS]
            features = torch.tensor([row["features"]], dtype=torch.float32, device=device)
            padded = vectors + [[0.0] * atomic_policy.SLOT_WIDTH] * (
                atomic_policy.MAX_WORKERS - len(vectors))
            slots = torch.tensor([padded], dtype=torch.float32, device=device)
            model_units, model_orders, _ = model(features, slots)
            # Logits are compared against the ungated forward: the shipped decoder leaves the heads a
            # slot never reads at zero, which is a saving, not a disagreement.
            full, full_orders = atomic_policy.forward_features(
                row["features"], vectors, weights, gate=False)
            for position, block in enumerate(full):
                for head in atomic_policy.UNIT_HEADS:
                    reference = model_units[head][0, position].tolist()
                    for index, value in enumerate(block[head]):
                        worst_logit_gap = max(worst_logit_gap, abs(value - reference[index]))
            for head in atomic_policy.ORDER_HEADS:
                reference = model_orders[head][0].reshape(-1).tolist()
                for index, value in enumerate(full_orders[head]):
                    worst_logit_gap = max(worst_logit_gap, abs(value - reference[index]))
            shipped, shipped_orders = atomic_policy.forward_features(
                row["features"], vectors, weights, gate=True)
            if [atomic_policy.decode_unit(block) for block in shipped] != \
                    [atomic_policy.decode_unit(block) for block in full] \
                    or atomic_policy.decode_orders(shipped_orders) != \
                    atomic_policy.decode_orders(full_orders):
                action_mismatches.append({"seed": row["seed"], "step": row["step"]})
    return {"rows": min(len(rows), PARITY_ROWS), "worst_logit_gap": worst_logit_gap,
            "tolerance": PARITY_LOGIT_TOLERANCE, "action_mismatches": action_mismatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["clone"], default="clone")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    import torch

    device = torch.device(args.device)
    print("torch", torch.__version__, "device", args.device,
          "cuda available", torch.cuda.is_available())
    bands = registered_bands()
    train_rows = load_corpus(bands["fitting"])
    validation_rows = load_corpus(bands["scoring"])
    print("corpus rows train %d validation %d" % (len(train_rows), len(validation_rows)))
    train = tensors(train_rows, device)
    validation = tensors(validation_rows, device)
    model = build_model().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)
    parameters = sum(p.numel() for p in model.parameters())
    positions = supervised_count(validation)

    started = time.time()
    history = []
    for epoch in range(EPOCHS):
        model.train()
        order = torch.randperm(len(train_rows), generator=torch.Generator().manual_seed(
            SEED + epoch)).to(device)
        total = 0.0
        for start in range(0, len(order), BATCH):
            index = order[start:start + BATCH]
            minibatch = {name: train[name][index] for name in train}
            loss, _ = loss_of(model, minibatch)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            total += float(loss) * len(index)
        schedule.step()
        model.eval()
        with torch.no_grad():
            valid_loss, _ = loss_of(model, validation)
            scored_heads = agreement(model, validation)
        counts = scored_heads["heads"]
        scored = sum(item["positions"] for item in counts.values())
        agreed = sum(item["correct"] for item in counts.values())
        history.append({"epoch": epoch, "train_loss": total / max(1, len(train_rows)),
                        "validation_loss": float(valid_loss),
                        "unit_verb": counts["unit_verb"]["correct"]
                        / max(1, counts["unit_verb"]["positions"]),
                        "order_verb": counts["order_verb"]["correct"]
                        / max(1, counts["order_verb"]["positions"]),
                        "weighted": agreed / max(1, scored)})
        if epoch % 10 == 9 or epoch == EPOCHS - 1:
            print("epoch %d train %.3f valid %.3f unit verb %.3f order verb %.3f weighted %.3f (%.0fs)"
                  % (epoch, history[-1]["train_loss"], history[-1]["validation_loss"],
                     history[-1]["unit_verb"], history[-1]["order_verb"], history[-1]["weighted"],
                     time.time() - started), flush=True)

    model.eval()
    with torch.no_grad():
        scored_heads = agreement(model, validation)
    counts = scored_heads["heads"]
    per_head = {name: item["correct"] / max(1, item["positions"]) for name, item in counts.items()}
    majority = {name: max(share) for name, share in scored_heads["teacher_class_share"].items()}
    export_path = os.path.join(RESULTS, "clone_weights.json")
    weights, digest = export_weights(model, export_path)
    parity = parity_check(model, weights, validation_rows, device)
    with open(export_path, encoding="utf-8") as handle:
        written = json.loads(handle.read())
    round_trip_exact = written["weights"] == weights
    s1 = {
        "schema_version": 1, "kind": "atomic_behaviour_clone_stage_s1", "card": CARD,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/atomic_policy_trainer.py --stage clone --device %s" % args.device,
        "torch": torch.__version__, "seed": SEED, "epochs": EPOCHS, "batch": BATCH,
        "learning_rate": LEARNING_RATE, "weight_decay": WEIGHT_DECAY,
        "shapes": atomic_policy.shape_report(), "parameters_in_module": parameters,
        "corpus": {"train_rows": len(train_rows), "validation_rows": len(validation_rows),
                   "train_seeds": len(bands["fitting"]),
                   "validation_seeds": len(bands["scoring"]),
                   "supervised_validation_positions": positions},
        "validation_agreement": per_head,
        "majority_class_agreement": majority,
        "teacher_class_share": scored_heads["teacher_class_share"],
        "clone_class_share": scored_heads["clone_class_share"],
        "position_counts": {name: item["positions"] for name, item in counts.items()},
        "weighted_agreement": sum(item["correct"] for item in counts.values())
        / max(1, sum(item["positions"] for item in counts.values())),
        "lines": {"verb_heads": AGREEMENT_VERB_LINE, "weighted": AGREEMENT_WEIGHTED_LINE},
        "export": {"path": os.path.relpath(export_path, ROOT), "sha256": digest,
                   "json_round_trip_exact": round_trip_exact,
                   "shapes_recorded": written["shapes"] == atomic_policy.shape_report()},
        "parity": parity,
        "history": history,
    }
    gate = (s1["validation_agreement"]["unit_verb"] >= AGREEMENT_VERB_LINE
            and s1["validation_agreement"]["order_verb"] >= AGREEMENT_VERB_LINE
            and s1["weighted_agreement"] >= AGREEMENT_WEIGHTED_LINE
            and parity["worst_logit_gap"] <= PARITY_LOGIT_TOLERANCE
            and not parity["action_mismatches"] and round_trip_exact)
    s1["agreement_gate"] = "PASS" if gate else "FAIL"
    with open(os.path.join(RESULTS, "s1_clone.json"), "w", encoding="utf-8") as handle:
        json.dump(s1, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({"agreement": per_head, "weighted": s1["weighted_agreement"],
                      "worst_logit_gap": parity["worst_logit_gap"],
                      "action_mismatches": len(parity["action_mismatches"]),
                      "parameters": parameters, "sha256": digest[:16],
                      "gate": s1["agreement_gate"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
