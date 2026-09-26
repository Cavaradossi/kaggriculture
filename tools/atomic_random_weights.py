"""Random weight vectors for the atomic policy - a development-only fixture, never shipped.

The shipped forward lives in ``tools/atomic_policy.py`` and ``tools/atomic_policy_export.py`` copies
that file verbatim into the one-file candidate, because an import is exactly how an evaluated
candidate and a shipped one drift apart. So nothing that exists only to initialise an untrained
network may sit in that module: the copy would carry dead training code into a submission package.
This module is where that helper moved, and the export audit rejects the name if it reappears.
"""
from __future__ import annotations

import math
import random

from tools import atomic_policy


def random_weights(seed):
    """Deterministic initialisation so the latency probe measures the real call path."""
    rng = random.Random(seed)
    scale = 1.0 / math.sqrt(atomic_policy.GLOBAL_WIDTH)

    def block(rows, columns, factor=1.0):
        return [rng.gauss(0.0, scale * factor) for _ in range(rows * columns)]

    weights = {"trunk_w": block(atomic_policy.GLOBAL_WIDTH, atomic_policy.TRUNK),
               "trunk_b": [0.0] * atomic_policy.TRUNK,
               "slot_w": block(atomic_policy.TRUNK, atomic_policy.SLOT_WIDTH)}
    for head, size in atomic_policy.UNIT_HEADS.items():
        weights[head + "_w"] = block(size, atomic_policy.TRUNK, 0.5)
        weights[head + "_b"] = [0.0] * size
    for head, size in atomic_policy.ORDER_HEADS.items():
        weights["order_" + head + "_w"] = block(size * atomic_policy.ORDER_SLOTS,
                                                atomic_policy.TRUNK, 0.5)
        weights["order_" + head + "_b"] = [0.0] * (size * atomic_policy.ORDER_SLOTS)
    return weights
