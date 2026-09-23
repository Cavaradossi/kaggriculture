"""Herd-swap arm: the frozen base plus the ported livestock substitution.

See livestock_substitution.py for what is the donor's rule and what is narrowed.
"""

import importlib.util
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "oss_component_base_loader", str(Path(__file__).with_name("base_loader.py")))
_loader = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _loader
_spec.loader.exec_module(_loader)

agent = _loader.build("herd_swap")
