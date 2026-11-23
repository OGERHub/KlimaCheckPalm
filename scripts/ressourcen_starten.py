#!/usr/bin/env python3
"""Befehl bei ausreichenden physischen Kernen und real verfügbarem RAM ausführen."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
from klimacheck_core.meldungen import Meldung, prozesszeile  # noqa: E402
from klimacheck_core.ressourcen import main  # noqa: E402

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Meldung as e:
        print(prozesszeile(e), file=sys.stderr, flush=True)
        raise SystemExit(1) from None
