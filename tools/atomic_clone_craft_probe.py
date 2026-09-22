"""Is the clone's 0.305 a training-craft failure or an expression failure? Four arms, rules first.

CARD-CLONE-PLAN-IDENTITY-20260922 decided that a 4,094-parameter student over the widened fields
reaches 0.3054 while a lookup table over the same fields reaches 0.9997, and read that as the state
being representable but not compressible. That reading has a hole this probe exists to close: the
registered run trained for 120 epochs and its training loss was still falling when it stopped, so
"the network cannot represent this" was never separated from "the network was not trained enough".

Arms, all on the already-recorded fitting and scoring bands, torch only, no engine:
  positive_control_slot_label
                    512 rows, registered architecture, labels replaced by a function of the worker
                    slot index. This is the plumbing control: it is the one target the architecture
                    can read straight off its input, so failing here means the code is broken.
  memorise_subset   512 real rows, registered architecture, 600 epochs at lr 1e-3.
  longer_and_hotter whole fitting band, registered architecture, 600 epochs at lr 1e-3.
  wider_with_mixing whole fitting band, trunk 32, worker-slot features concatenated and mixed
                    through a second non-linearity instead of added to the trunk, 600 epochs.
  step_one_hot      whole fitting band, registered architecture plus a 719-wide one-hot of the step
                    number, deliberately over the parameter cap because it is the addressing test.

Rules, first draft and its correction. The probe opens, closes and moves no gate. The first draft
made R1 depend on memorise_subset; that was wrong and is recorded as a defect of this probe rather
than quietly replaced, because a real teacher's tape row is a function of up to 718 steps and 13
slots pushed through one 10-unit trunk, so 512 rows are not 512 free labels and a low score there
cannot separate a broken path from an unrepresentable function.
  R1 as corrected: positive_control_slot_label below 0.95 means the per-slot training path is broken
     and every student agreement number in this lane is void as a claim about expression.
  R2 memorise_subset clear and longer_and_hotter still at or below 0.40 means craft is not the
     binding constraint at the registered architecture.
  R3 step_one_hot at or above 0.90 on the fitting band and on the scoring band means the missing
     ingredient was integer addressing, so the standing conclusion narrows to "not compressible into
     4,096 parameters" and pricing a larger object needs its own card.
  R4 step_one_hot staying low while the table nails the same key means a labelling or feature defect
     has to be found first; no claim about networks stands until it is.

Run:  python tools/atomic_clone_craft_probe.py --device cuda
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy, atomic_policy_trainer as trainer  # noqa: E402

CARD = "CARD-CLONE-PLAN-IDENTITY-20260922"
LAST_STEP = atomic_policy.LAST_STEP
ARM_NAMES = ("positive_control_slot_label", "positive_control_mixing", "memorise_subset",
             "longer_and_hotter", "wider_with_mixing", "step_one_hot", "step_one_hot_trunk64",
             "addressable_mixing_trunk64")
SUBSET_ROWS = 512
PROBE_EPOCHS = 600
PROBE_LEARNING_RATE = 1e-3
# The registered run as recorded in s1_clone.json, so the arms read next to the number they question.
REGISTERED = {"epochs": trainer.EPOCHS, "batch": trainer.BATCH,
              "learning_rate": trainer.LEARNING_RATE, "trunk": atomic_policy.TRUNK,
              "parameters": atomic_policy.PARAMETERS, "fitting_band_unit_action": 0.306,
              "scoring_band_unit_action": 0.3054, "table_ceiling_scoring_band": 0.9997}


def batch_of(rows, device, step_one_hot):
    """The trainer's own tensors, optionally with a one-hot step address appended.

    Reusing trainer.tensors is deliberate: it is the path that masks a worker slot the shipped
    decoder would never read, and my first version of this probe rebuilt the labels by hand,
    supervised those masked slots as PASS, and reported 0.436 on 512 rows. A probe that disagrees
    with the audited path about what is supervised is measuring itself.
    """
    import torch

    batch = trainer.tensors(rows, device)
    if step_one_hot:
        address = torch.zeros(len(rows), LAST_STEP, dtype=torch.float32, device=device)
        for position, row in enumerate(rows):
            address[position, min(LAST_STEP - 1, int(row["step"]))] = 1.0
        batch["features"] = torch.cat([batch["features"], address], dim=1)
    return batch


def build_probe(global_width, trunk, mix_slots):
    """The student, built inside a function so torch stays out of this module's import graph.

    mix_slots=False reproduces tools/atomic_policy_trainer.py: a head reads the trunk plus a linear
    projection of the worker's own features, so global and local information never meet
    non-linearly. mix_slots=True is the craft fix for that.
    """
    import torch

    class Probe(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.trunk = torch.nn.Linear(global_width, trunk)
            self.mix = torch.nn.Linear(trunk + atomic_policy.SLOT_WIDTH, trunk) if mix_slots \
                else None
            self.slot = torch.nn.Linear(atomic_policy.SLOT_WIDTH, trunk, bias=False) \
                if not mix_slots else None
            self.unit = torch.nn.ModuleDict(
                {name: torch.nn.Linear(trunk, size)
                 for name, size in atomic_policy.UNIT_HEADS.items()})
            self.order = torch.nn.ModuleDict(
                {name: torch.nn.Linear(trunk, size * atomic_policy.ORDER_SLOTS)
                 for name, size in atomic_policy.ORDER_HEADS.items()})

        def forward(self, features, slots):
            hidden = torch.relu(self.trunk(features))
            live = slots.shape[1]
            if self.mix is None:
                per_slot = hidden.unsqueeze(1) + self.slot(slots)
            else:
                per_slot = torch.relu(self.mix(torch.cat(
                    [hidden.unsqueeze(1).expand(-1, live, -1), slots], dim=2)))
            units = {name: self.unit[name](per_slot) for name in atomic_policy.UNIT_HEADS}
            orders = {name: self.order[name](hidden).view(-1, atomic_policy.ORDER_SLOTS, size)
                      for name, size in atomic_policy.ORDER_HEADS.items()}
            return units, orders, hidden

    torch.manual_seed(trainer.SEED)
    return Probe()


def relabel_slot_index(rows):
    """A label the registered architecture can read straight off its input: which worker slot it is.

    This is the plumbing control. Memorising 512 real rows is not 512 free labels, it is up to 512
    steps times up to 13 slots pushed through a 10-unit trunk, so a low real-label score cannot tell
    a broken training path from an unrepresentable function. If this control cannot reach about 1.0,
    the per-slot pathway is broken and every student number in this lane is void.
    """
    copied = []
    for row in rows:
        row = dict(row)
        row["unit_targets"] = [[1 if slot < 6 else 2, 0, 0] for slot in
                               range(len(row["unit_targets"]))]
        copied.append(row)
    return copied


# One row per arm: (use the step one-hot, mix the slot features non-linearly, trunk width,
# use the synthetic slot-index label, keep only the first SUBSET_ROWS rows).
ARM_SETTINGS = {
    "positive_control_slot_label": (False, False, atomic_policy.TRUNK, True, True),
    "positive_control_mixing": (False, True, 32, True, True),
    "memorise_subset": (False, False, atomic_policy.TRUNK, False, True),
    "longer_and_hotter": (False, False, atomic_policy.TRUNK, False, False),
    "wider_with_mixing": (False, True, 32, False, False),
    "step_one_hot": (True, False, atomic_policy.TRUNK, False, False),
    "step_one_hot_trunk64": (True, False, 64, False, False),
    "addressable_mixing_trunk64": (True, True, 64, False, False),
}


def run_arm(arm, train_rows, scoring_rows, device):
    import torch

    step_one_hot, mix_slots, trunk, control, subset = ARM_SETTINGS[arm]
    global_width = atomic_policy.GLOBAL_WIDTH + (LAST_STEP if step_one_hot else 0)
    rows = train_rows[:SUBSET_ROWS] if subset else train_rows
    if control:
        rows = relabel_slot_index(rows)
        scoring_rows = relabel_slot_index(scoring_rows)
    train = batch_of(rows, device, step_one_hot)
    validation = batch_of(scoring_rows, device, step_one_hot)
    model = build_probe(global_width, trunk, mix_slots).to(device)
    parameters = sum(p.numel() for p in model.parameters())
    optimizer = torch.optim.AdamW(model.parameters(), lr=PROBE_LEARNING_RATE,
                                  weight_decay=trainer.WEIGHT_DECAY)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=PROBE_EPOCHS)
    started = time.time()
    for epoch in range(PROBE_EPOCHS):
        model.train()
        order = torch.randperm(len(rows), generator=torch.Generator().manual_seed(
            trainer.SEED + epoch)).to(device)
        for start in range(0, len(order), trainer.BATCH):
            index = order[start:start + trainer.BATCH]
            loss, _ = trainer.loss_of(model, {name: train[name][index] for name in train})
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
        schedule.step()
    model.eval()
    with torch.no_grad():
        fitted = trainer.agreement(model, train)
        scored = trainer.agreement(model, validation)
    return {"arm": arm, "settings": {"step_one_hot": step_one_hot, "mix_slots": mix_slots,
                                     "trunk": trunk, "synthetic_label": control,
                                     "subset_rows": SUBSET_ROWS if subset else len(train_rows)},
            "parameters": parameters,
            "over_registered_parameter_cap": parameters > atomic_policy.PARAMETER_CAP,
            "rows_trained_on": len(rows), "epochs": PROBE_EPOCHS,
            "learning_rate": PROBE_LEARNING_RATE, "seconds": round(time.time() - started, 1),
            "fitting_band_unit_action": round(fitted["heads"]["unit_verb"]["correct"]
                                              / max(1, fitted["heads"]["unit_verb"]["positions"]), 4),
            "scoring_band_unit_action": round(scored["heads"]["unit_verb"]["correct"]
                                              / max(1, scored["heads"]["unit_verb"]["positions"]), 4),
            "scoring_band_order_action": round(scored["heads"]["order_verb"]["correct"]
                                               / max(1, scored["heads"]["order_verb"]["positions"]), 4)}


def verdict_of(arms):
    """Apply the rules quoted in the module docstring, in the order they were written."""
    read = {item["arm"]: item for item in arms}
    memorised = read.get("positive_control_slot_label", {}).get("fitting_band_unit_action")
    longer = read.get("longer_and_hotter", {}).get("fitting_band_unit_action")
    addressed = read.get("step_one_hot", {})
    if memorised is None:
        return "INCOMPLETE_positive_control_not_run"
    if memorised < 0.95:
        return "R1_TRAINING_PATH_BROKEN_STUDENT_CLAIMS_VOID"
    if addressed:
        fitted = addressed.get("fitting_band_unit_action") or 0.0
        scored = addressed.get("scoring_band_unit_action") or 0.0
        if fitted >= 0.90 and scored >= 0.90:
            return "R3_INTEGER_ADDRESSING_WAS_THE_CONSTRAINT"
        if fitted < 0.90:
            return "R4_LOOK_FOR_A_LABEL_OR_FEATURE_DEFECT_FIRST"
    if longer is not None and longer <= 0.40:
        return "R2_CRAFT_NOT_BINDING_AT_THE_REGISTERED_ARCHITECTURE"
    return "PROBE_INCONCLUSIVE_REPORT_ONLY"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--arms", nargs="+", choices=ARM_NAMES, default=list(ARM_NAMES))
    parser.add_argument("--out", default=os.path.join(trainer.RESULTS, "craft_probe.json"))
    args = parser.parse_args()

    import torch
    device = torch.device(args.device)
    bands = trainer.registered_bands()
    train_rows = trainer.load_corpus(bands["fitting"])
    scoring_rows = trainer.load_corpus(bands["scoring"])
    print("rows fit %d score %d torch %s device %s"
          % (len(train_rows), len(scoring_rows), torch.__version__, args.device), flush=True)
    report = {"schema_version": 1, "kind": "atomic_clone_craft_probe", "card": CARD,
              "class": "UNREGISTERED_PROBE_opens_closes_and_moves_no_gate",
              "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "source": "python tools/atomic_clone_craft_probe.py --device %s" % args.device,
              "registered_reference": REGISTERED,
              "rules": {"R1": "positive_control_slot_label below 0.95 voids the expression claim (first draft said memorise_subset, which conflates addressing with plumbing)",
                        "R2": "longer_and_hotter at or below 0.40 with R1 clear means craft is not "
                              "the binding constraint at the registered architecture",
                        "R3": "step_one_hot at or above 0.90 on both bands means addressing was the "
                              "missing ingredient",
                        "R4": "step_one_hot low while the table nails the same key means a label or "
                              "feature defect comes first"},
              "torch": torch.__version__, "arms": []}
    for arm in ARM_NAMES:
        if arm not in args.arms:
            continue
        item = run_arm(arm, train_rows, scoring_rows, device)
        report["arms"].append(item)
        print(json.dumps(item, ensure_ascii=False), flush=True)
    report["verdict"] = verdict_of(report["arms"])
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({"verdict": report["verdict"],
                      "fitting_and_scoring_by_arm": {
                          item["arm"]: [item["fitting_band_unit_action"],
                                        item["scoring_band_unit_action"], item["parameters"]]
                          for item in report["arms"]}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
