"""Prüfungen am Quelltext des Servers, die ohne FastAPI laufen (die Server-Tests werden ohne FastAPI übersprungen).

Anlass 15.11.2026: Eine zweite Funktion _reihe verdeckte die erste, und dem Modell Fall fehlte ensemble;
beides brach „Simulation starten“ und im Browser angelegte Batches, ohne dass ein Test anschlug."""
import ast
import collections
import re
import unittest
from pathlib import Path

PAKET = Path(__file__).resolve().parents[1] / "klimacheck_web"


def baum(datei: str) -> ast.Module:
    return ast.parse((PAKET / datei).read_text(encoding="utf-8"))


class Struktur(unittest.TestCase):
    def test_keine_doppelten_funktionen(self):
        for datei in ("server.py", "speicher.py", "batch.py", "ergebnisse.py"):
            t = baum(datei)
            for teil in [t] + [n for n in t.body if isinstance(n, ast.ClassDef)]:
                n = collections.Counter(f.name for f in teil.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)))
                self.assertEqual([k for k, v in n.items() if v > 1], [], f"{datei}: doppelt definiert")

    def test_fall_modell_kennt_alle_einstellungen(self):
        t = baum("server.py")
        fall = next(n for n in t.body if isinstance(n, ast.ClassDef) and n.name == "Fall")
        felder = {n.target.id for n in fall.body if isinstance(n, ast.AnnAssign)}
        text = (PAKET / "speicher.py").read_text(encoding="utf-8")
        m = re.search(r"EINSTELLUNGEN = \(([^)]*)\)", text)
        einst = set(re.findall(r'"(\w+)"', m.group(1)))
        self.assertEqual(einst - felder, set(), "Felder in Speicher.EINSTELLUNGEN fehlen im Modell Fall")


if __name__ == "__main__":
    unittest.main()
