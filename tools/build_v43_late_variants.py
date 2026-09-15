"""Build source-locked V43 late-economy ablation files.

The generated files stay under gitignored research storage. This tool only
changes one named late guard at a time and refuses to run if the source text
does not match the audited V43 capture.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / (
    ".research/open_source/extracted_agents/"
    "ahmedberatozer__kaggriculture-v43-recovering-lost-harvests/"
    "capture-o62mymwp/main.py"
)
EXPECTED_SHA256 = "919fc1d61050cd96f799979e49177ae3ac7bce98ec9835724238bea73f4a08ed"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_variant(source: str, name: str, disable_r51: bool, disable_r95: bool, disable_r97: bool) -> str:
    result = source
    replacements = 0

    if disable_r51:
        old = "if step%24==23:result=_r51_close_warehouse(observation,result)"
        new = "if _V43_LATE_R51 and step%24==23:result=_r51_close_warehouse(observation,result)"
        result, count = result.replace(old, new), result.count(old)
        replacements += count

    if disable_r95:
        old = "result=_r95_replenish(observation,result)"
        new = "if _V43_LATE_R95:result=_r95_replenish(observation,result)"
        result, count = result.replace(old, new), result.count(old)
        replacements += count

    if disable_r97:
        old = (
            "if configuration is None or all(configuration.get(k,v)==v for k,v in "
            "[('boardSize',10),('turnsPerDay',24),('shedCapacity',100),"
            "('maxMarketOrdersPerTurn',10),('farmHandCostMult',1)]):result=_r97_supply(observation,result)"
        )
        new = (
            "if _V43_LATE_R97 and (configuration is None or all(configuration.get(k,v)==v for k,v in "
            "[('boardSize',10),('turnsPerDay',24),('shedCapacity',100),"
            "('maxMarketOrdersPerTurn',10),('farmHandCostMult',1)])):result=_r97_supply(observation,result)"
        )
        result, count = result.replace(old, new), result.count(old)
        replacements += count

    if replacements != sum((disable_r51, disable_r95, disable_r97)):
        raise RuntimeError(
            f"{name}: expected one replacement per disabled guard, got {replacements}"
        )

    marker = (
        "\n# Generated V43 late-economy ablation controls. "
        "Opening and source tape remain unchanged.\n"
        f"_V43_LATE_R51={not disable_r51!r}\n"
        f"_V43_LATE_R95={not disable_r95!r}\n"
        f"_V43_LATE_R97={not disable_r97!r}\n"
    )
    return result + marker


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    actual = sha256(SOURCE)
    if actual != EXPECTED_SHA256:
        raise RuntimeError(f"V43 source hash mismatch: expected {EXPECTED_SHA256}, got {actual}")

    source = SOURCE.read_text(encoding="utf-8")
    variants = {
        "v43_source_locked": (False, False, False),
        "v43_without_r51_warehouse": (True, False, False),
        "v43_without_r95_replenishment": (False, True, False),
        "v43_without_r97_supply": (False, False, True),
        "v43_without_r95_r97": (False, True, True),
    }
    out_dir = args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": actual,
        "kind": "generated_oss_ablation_sources",
        "variants": {},
    }
    for name, flags in variants.items():
        path = out_dir / f"{name}.py"
        path.write_text(build_variant(source, name, *flags), encoding="utf-8", newline="\n")
        manifest["variants"][name] = {
            "path": str(path.resolve().relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(path),
            "disabled_guards": [
                guard for guard, disabled in zip(("R51", "R95", "R97"), flags) if disabled
            ],
        }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
