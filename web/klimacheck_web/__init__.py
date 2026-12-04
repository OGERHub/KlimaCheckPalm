"""KlimaCheck-Webmodule im gemeinsamen Repository mit dem Rechenkern."""

import sys
from pathlib import Path

_core = str(Path(__file__).resolve().parents[2] / "core")
if _core not in sys.path:
    sys.path.insert(0, _core)
