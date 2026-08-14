"""Pure-Python CART trainer used only offline. Never imported by src.agent."""


def _gini(labels):
    n = len(labels)
    if n == 0:
        return 0.0
    counts = {}
    for lab in labels:
        counts[lab] = counts.get(lab, 0) + 1
    score = 1.0
    for c in counts.values():
        p = c / n
        score -= p * p
    return score


def _majority(labels):
    counts = {}
    for lab in labels:
        counts[lab] = counts.get(lab, 0) + 1
    return max(counts.items(), key=lambda kv: (kv[1], str(kv[0])))[0]


def _split(samples, feat, thr):
    left, right = [], []
    for row in samples:
        value = row["feat"].get(feat, 0)
        try:
            value = float(value)
        except (TypeError, ValueError):
            value = 0.0
        (left if value <= thr else right).append(row)
    return left, right


def _best_split(samples, min_leaf):
    labels = [row["label"] for row in samples]
    base = _gini(labels)
    best = None
    feats = sorted({key for row in samples for key in row["feat"]})
    for feat in feats:
        values = sorted({float(row["feat"].get(feat, 0) or 0) for row in samples})
        for i in range(len(values) - 1):
            thr = 0.5 * (values[i] + values[i + 1])
            left, right = _split(samples, feat, thr)
            if len(left) < min_leaf or len(right) < min_leaf:
                continue
            g = (len(left) * _gini([r["label"] for r in left])
                 + len(right) * _gini([r["label"] for r in right])) / len(samples)
            gain = base - g
            if best is None or gain > best[0]:
                best = (gain, feat, thr, left, right)
    return best


def _build(samples, depth, max_depth, min_leaf):
    labels = [row["label"] for row in samples]
    majority = _majority(labels)
    if depth >= max_depth or len(samples) < 2 * min_leaf or _gini(labels) == 0.0:
        return {"label": majority, "n": len(samples)}
    split = _best_split(samples, min_leaf)
    if split is None or split[0] <= 1e-12:
        return {"label": majority, "n": len(samples)}
    _, feat, thr, left, right = split
    return {
        "feat": feat,
        "thr": thr,
        "left": _build(left, depth + 1, max_depth, min_leaf),
        "right": _build(right, depth + 1, max_depth, min_leaf),
        "n": len(samples),
    }


def train_tree(samples, max_depth=4, min_leaf=8):
    if not samples:
        return {"status": "none", "default": None, "root": None}
    default = _majority([row["label"] for row in samples])
    root = _build(samples, 0, max_depth, min_leaf)
    return {"status": "trained", "default": default, "root": root,
            "n": len(samples), "max_depth": max_depth, "min_leaf": min_leaf}


def fidelity(tree, samples):
    from src.agent.campaign.tree import predict
    if not samples:
        return 0.0
    hit = sum(1 for row in samples if predict(tree, row["feat"]) == row["label"])
    return hit / len(samples)
