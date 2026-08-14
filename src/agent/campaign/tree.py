"""Pure-Python CART inference. Trees are JSON; sklearn must never enter the package."""


def predict(tree, feat):
    if not tree or not isinstance(tree, dict):
        return tree
    label = tree.get("default")
    node = tree.get("root") or tree
    while isinstance(node, dict) and "feat" in node:
        value = feat.get(node["feat"], 0)
        try:
            value = float(value)
        except (TypeError, ValueError):
            value = 0.0
        thr = float(node.get("thr", 0.0))
        node = node.get("left") if value <= thr else node.get("right")
    if isinstance(node, dict) and "label" in node:
        return node["label"]
    return node if node is not None else label


def load_tree(path):
    if not path:
        return None
    import json
    import os
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not data or data.get("status") in (None, "none", "killed"):
        return None
    return data
