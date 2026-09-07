"""Production hot path must not import archived default-OFF layers."""
import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HOT_PATH = (
    ROOT / "src" / "agent" / "policy.py",
    ROOT / "src" / "agent" / "planner_day.py",
    ROOT / "src" / "agent" / "market_planner.py",
)
BANNED = {
    "src.agent.opening_book",
    "src.agent.e6_consumer",
    "src.agent.option_consumer_q56",
}


def _imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names.add(module)
            if module == "src.agent":
                for alias in node.names:
                    names.add("src.agent." + alias.name)
    return names


def test_hot_path_does_not_import_archived_off_layers():
    seen = set()
    for path in HOT_PATH:
        seen |= _imported_modules(path)
    assert not (seen & BANNED), sorted(seen & BANNED)
