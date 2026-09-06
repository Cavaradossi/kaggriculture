"""Report candidate code-hygiene files without modifying the repository.

The audit is deliberately conservative: dynamic imports and governance assets
are reported as uncertain rather than classified as deletable.
"""
from pathlib import Path
import ast
import re


ROOT = Path(__file__).resolve().parents[1]


def references(name: str):
    hits = []
    for base in (ROOT / "src", ROOT / "tests", ROOT / "tools", ROOT / "docs"):
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".md", ".json"}:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                if re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text):
                    hits.append(path.relative_to(ROOT).as_posix())
    return sorted(set(hits))


def main():
    for path in sorted((ROOT / "tools").glob("_*.py")):
        print(f"{path.name}: {len(references(path.name))} textual references")
    for path in sorted((ROOT / "src/agent").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        private = sum(
            1 for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.ClassDef))
            and node.name.startswith("_")
        )
        print(f"{path.relative_to(ROOT).as_posix()}: {private} private definitions")


if __name__ == "__main__":
    main()
