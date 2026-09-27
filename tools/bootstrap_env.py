"""Create the current or historical Kaggriculture development environment."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import venv


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import engine_contract

CURRENT_VERSION = engine_contract.PACKAGE_VERSION
HISTORICAL_VERSION = engine_contract.HISTORICAL_PACKAGE_VERSION


def default_target(historical: bool) -> Path:
    if historical:
        return ROOT / f".venv-kaggriculture-{HISTORICAL_VERSION}"
    return ROOT / ".venv"


def python_in(target: Path) -> Path:
    if sys.platform == "win32":
        return target / "Scripts" / "python.exe"
    return target / "bin" / "python"


def build_commands(target: Path, historical: bool) -> list[list[str]]:
    python = str(python_in(target))
    version = HISTORICAL_VERSION if historical else CURRENT_VERSION
    return [
        [python, "-m", "pip", "install", "-r", str(ROOT / "requirements-dev.txt")],
        [python, "-m", "pip", "install", "--no-deps", f"kaggle-environments=={version}"],
        [python, str(ROOT / "tools" / "verify_engine.py"), "--expect", "historical" if historical else "current"],
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--historical", action="store_true")
    parser.add_argument("--target", type=Path)
    parser.add_argument("--print-plan", action="store_true")
    args = parser.parse_args()

    target = (args.target or default_target(args.historical)).resolve()
    commands = build_commands(target, args.historical)
    if args.print_plan:
        for command in commands:
            print(command)
        return 0
    if target.exists():
        raise SystemExit(f"refusing to overwrite existing environment: {target}")

    venv.EnvBuilder(with_pip=True).create(target)
    for command in commands:
        subprocess.run(command, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
