"""Fail closed unless the installed Kaggriculture engine matches its contract."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import inspect
from pathlib import Path
import sys

from kaggle_environments.envs.kaggriculture import kaggriculture

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import engine_contract


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expect", choices=("current", "historical"), default="current")
    args = parser.parse_args()

    if args.expect == "current":
        expected_version = engine_contract.PACKAGE_VERSION
        expected_hash = engine_contract.SOURCE_SHA256
    else:
        expected_version = engine_contract.HISTORICAL_PACKAGE_VERSION
        expected_hash = engine_contract.HISTORICAL_SOURCE_SHA256

    version = importlib.metadata.version("kaggle-environments")
    source = inspect.getfile(kaggriculture)
    with open(source, "rb") as handle:
        source_hash = hashlib.sha256(handle.read()).hexdigest()
    if version != expected_version or source_hash != expected_hash:
        raise SystemExit(
            f"ENGINE CONTRACT FAIL: expected {expected_version}/{expected_hash}, "
            f"got {version}/{source_hash}"
        )
    print(f"ENGINE CONTRACT OK: {version} {source_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
