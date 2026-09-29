"""Stage the six single-flag arms of the live head, and prove each differs by exactly one line.

Why a builder script instead of hand-edited copies: an arm that silently differs from the control in two
places measures a different change than the one registered. Each arm is required to differ from the live
bytes in exactly one line, and that line must be the `_SETTINGS` line, and the flag that flips must be the
one named in the file name. Anything else raises and writes nothing.

The payload store is machine-local evidence, keyed by content hash: staging these files gives every later
ladder row a name the registry resolves by hash, so an arm's identity is its bytes, not a label.
"""
import hashlib
import pathlib
import sys

LAYERS = ("budget_guard", "room_guard", "clamp_sells", "dead_stock", "terminal_liquidation", "front_run")
SOURCE = pathlib.Path("src/agent/experiments/fixtures/shipped_bytes/v9_3_layer_stack_main.py")
DEST = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(
    "D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads")


def main():
    text = SOURCE.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    settings_lines = [index for index, line in enumerate(lines) if line.startswith("_SETTINGS=")]
    if len(settings_lines) != 1:
        raise SystemExit("expected exactly one _SETTINGS line, found %d" % len(settings_lines))
    settings = settings_lines[0]
    if hashlib.sha256(text.encode("utf-8")).hexdigest()[:12] != "36812d632b18":
        raise SystemExit("the fixture is not the live head bytes, so no arm derived from it is comparable")
    DEST.mkdir(parents=True, exist_ok=True)
    written = []
    for layer in LAYERS:
        needle = "'%s': False" % layer
        if text.count(needle) != 1:
            raise SystemExit("%s appears %d times in _SETTINGS text, refusing to guess"
                             % (needle, text.count(needle)))
        arm = text.replace(needle, "'%s': True" % layer)
        before, after = lines[:settings] + [lines[settings].replace(needle, "'%s': True" % layer)] + lines[settings + 1:], None
        changed = [index for index, (a, b) in enumerate(zip(lines, before)) if a != b]
        if changed != [settings]:
            raise SystemExit("%s arm differs on lines %s, expected only the settings line"
                             % (layer, changed))
        name = "arm_%s_on" % layer
        path = DEST / (name + ".py")
        path.write_text("".join(before), encoding="utf-8")
        written.append({"arm": name, "layer": layer,
                        "sha256_12": hashlib.sha256("".join(before).encode("utf-8")).hexdigest()[:12],
                        "differs_from_live_lines": len(changed), "path": str(path)})
    control = DEST / "selfcheck_live_copy.py"
    control.write_text(text, encoding="utf-8")
    written.append({"arm": "selfcheck_live_copy", "layer": "(exact bytes)",
                    "sha256_12": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
                    "differs_from_live_lines": 0, "path": str(control)})
    for row in written:
        print("%-32s %s  changed lines %d" % (row["arm"], row["sha256_12"], row["differs_from_live_lines"]))
    return written


if __name__ == "__main__":
    main()
