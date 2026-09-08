"""Validate renamed executable tools without running historical experiments."""
import ast
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    directory = ROOT / "src/agent/experiments/results/baseline_cleanup"
    mapping = json.loads((directory / "name_map.json").read_text())
    rows = []
    for relative in sorted(set(mapping["files"].values())):
        relative = relative.replace("\\", "/")
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        ast.parse(path.read_text(encoding="utf-8"))
        if not relative.startswith("tools/"):
            continue
        module = "tools." + path.stem
        code = "import importlib; importlib.import_module(%r); print('IMPORT_OK')" % module
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                                capture_output=True, text=True, timeout=60)
        row = {"path": relative, "returncode": result.returncode,
               "stderr": result.stderr[-2000:]}
        rows.append(row)
        print(relative, result.returncode, flush=True)
        (directory / "naming_validation.json").write_text(json.dumps(rows, indent=2) + "\n")
        if result.returncode or "IMPORT_OK" not in result.stdout:
            raise RuntimeError(row)
    print("NAMING MIGRATION OK")


if __name__ == "__main__":
    main()
