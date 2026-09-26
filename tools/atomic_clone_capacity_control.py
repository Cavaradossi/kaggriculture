"""Diagnostic behind stage S1: is the verb failure the size budget or the features?

Reuses the trainer's corpus, batching and loss with a trunk that is deliberately off the deployment
budget. It is not a gate and cannot pass one: the registered cap stays 4,096 parameters. It answers
one question, whether a memoryless atomic clone fails because ten hidden units are too few or because
the observation does not identify the teacher's next worker verb at all.

Run:  python tools/atomic_clone_capacity_control.py
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import atomic_policy  # noqa: E402
from tools import atomic_policy_trainer as trainer  # noqa: E402

import torch  # noqa: E402

if __name__ != "__main__":
    raise RuntimeError("this diagnostic trains at import; run it as a script: "
                       "python tools/atomic_clone_capacity_control.py")

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", default=os.path.join(
    ROOT, "src", "agent", "experiments", "results", "bc_ppo_atomic_sim_20260922",
    "capacity_control.json"))
parser.add_argument("--epochs", type=int, default=60)
parser.add_argument("--trunks", type=int, nargs="+", default=[10, 24, 64, 128])
args = parser.parse_args()
EPOCHS = args.epochs
device = torch.device("cpu")

bands = trainer.registered_bands()
# The trainer names its bands after the card it is registered on. This tool once read a pair of
# keys from the earlier card's preregistration, which now raises KeyError before it can train
# anything, so it reads the trainer's current split and never touches the sealed band.
train_rows = trainer.load_corpus(bands["fitting"])
validation_rows = trainer.load_corpus(bands["scoring"])
train = trainer.tensors(train_rows, device)
validation = trainer.tensors(validation_rows, device)
print("rows train %d validation %d" % (len(train_rows), len(validation_rows)))

runs = []
for trunk in args.trunks:
    atomic_policy.TRUNK = trunk
    started = time.time()
    torch.manual_seed(trainer.SEED)
    model = trainer.build_model().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=trainer.LEARNING_RATE,
                                  weight_decay=trainer.WEIGHT_DECAY)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)
    for epoch in range(EPOCHS):
        model.train()
        order = torch.randperm(len(train_rows), generator=torch.Generator().manual_seed(
            trainer.SEED + epoch)).to(device)
        for start in range(0, len(order), trainer.BATCH):
            index = order[start:start + trainer.BATCH]
            minibatch = {name: train[name][index] for name in train}
            loss, _ = trainer.loss_of(model, minibatch)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
        schedule.step()
    model.eval()
    with torch.no_grad():
        scored = trainer.agreement(model, validation)
    heads = scored["heads"]
    per_head = {name: round(item["correct"] / max(1, item["positions"]), 4)
                for name, item in heads.items()}
    parameters = sum(p.numel() for p in model.parameters())
    runs.append({"trunk": trunk, "parameters": parameters, "seconds": round(
        time.time() - started, 1), "agreement": per_head,
        "majority": {name: round(max(share), 4)
                     for name, share in scored["teacher_class_share"].items()},
        "clone_predicts": {name: [round(value, 3) for value in share]
                           for name, share in scored["clone_class_share"].items()
                           if name == "unit_verb"}})
    print(json.dumps(runs[-1], ensure_ascii=False), flush=True)

with open(args.out, "w", encoding="utf-8") as handle:
    json.dump({"schema_version": 1, "kind": "atomic_clone_capacity_control",
               "card": "CARD-BC-PPO-ATOMIC-SIM-20260922",
               "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "source": "python tools/atomic_clone_capacity_control.py --epochs %d" % EPOCHS,
               "epochs": EPOCHS, "corpus": {"train_rows": len(train_rows),
                                            "validation_rows": len(validation_rows)},
               "note": "Deliberately off the registered 4,096-parameter budget: this asks whether the "
                       "clone's verb failure is size or information, and cannot pass any gate.",
               "runs": runs}, handle, indent=1, ensure_ascii=False)
    handle.write("\n")
print("wrote", args.out)
