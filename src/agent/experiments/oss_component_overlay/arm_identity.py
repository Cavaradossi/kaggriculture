"""Identity arm: the frozen base behind this card's own loader, with no rule applied.

Its only job is to prove the wrapper is a no-op, so the G1 gate can require every cluster delta
to be exactly zero.
"""

import importlib.util
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "oss_component_base_loader", str(Path(__file__).with_name("base_loader.py")))
_loader = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _loader
_spec.loader.exec_module(_loader)

agent = _loader.build("identity")
