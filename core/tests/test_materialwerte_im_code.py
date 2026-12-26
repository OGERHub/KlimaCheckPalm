"""Materialwerte stehen in der Materialdatenbank, nicht im Code (ADR 0006, Entscheidung 9).

Sucht Zuweisungen auf Modulebene, deren Name oder Schlüssel eine Materialgröße nennt (Albedo, Emissivität, LAI, LAD,
Rauigkeit, Wärmeleitung, Wärmekapazität, Fensteranteil, Bodenwasser) und die Kommazahlen enthalten. Was kein
Materialwert ist (Verfahrensparameter, Schwellen), steht mit Grund in AUSNAHMEN.

  .venv/bin/python -m unittest core.tests.test_materialwerte_im_code
"""
import ast
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import materialbestand as mb, palm_treiber as pt  # noqa: E402

ORTE = ("core/klimacheck_core", "web/klimacheck_web", "validation/palm/les_tag", "site/gemeinsam/scripts", "scripts")
MATERIALGROESSE = re.compile(r"albedo|emis|(^|_)lai($|_)|(^|_)lad($|_)|z0|lambda|waerme|rho_c|fenster|window|rauig|roughness"
                             r"|transmiss|leitf|kapazit|porenraum|feldkap|welke", re.I)
AUSNAHMEN = {
    ("core/klimacheck_core/komfort.py", "Z0_UTCI"): "Verfahrensparameter der Windumrechnung für UTCI (eigene-physik.md, 6)",
    ("core/klimacheck_core/palm_treiber.py", "GEDAEMMT_LAMBDA"): "Schwelle zum Erkennen gedämmter Dachschichten (Festlegung 15.11.2026)",
    ("core/klimacheck_core/materialherkunft.py", "FREIGABE_ALBEDO"): "Vergleichswerte der Herkunftsanzeige, kein Wert für "
        "den Fallbau: Albedo-Freigaben vom 09.12.2026 (docs/palm/liebig-parameterabgleich-2026-12-09.md, creu 26.12.2026)",
}
# Ersterstellung der Datenbank: liest Quellen und Code, schreibt keine Werte in den Fallbau
OHNE = {"scripts/materialdatenbank_extrahieren.py"}


def treffer():
    for ort in ORTE:
        for f in sorted((REPO / ort).glob("*.py")):
            rel = str(f.relative_to(REPO))
            if f.name.startswith("test_") or rel in OHNE:
                continue
            for st in ast.parse(f.read_text(encoding="utf-8")).body:
                if not isinstance(st, (ast.Assign, ast.AnnAssign)) or st.value is None:
                    continue
                ziele = [t.id for t in (st.targets if isinstance(st, ast.Assign) else [st.target]) if isinstance(t, ast.Name)]
                if not ziele:
                    continue
                schluessel = [k.value for n in ast.walk(st.value) if isinstance(n, ast.Dict)
                              for k in n.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
                zahlen = [c for c in ast.walk(st.value) if isinstance(c, ast.Constant) and isinstance(c.value, float)]
                if zahlen and any(MATERIALGROESSE.search(s) for s in [ziele[0], *schluessel]):
                    yield rel, ziele[0], st.lineno


class MaterialwerteImCode(unittest.TestCase):
    def test_keine_verdrahteten_materialwerte(self):
        offen = [f"{rel}:{zeile} {name}" for rel, name, zeile in treffer() if (rel, name) not in AUSNAHMEN]
        self.assertEqual(offen, [], "Materialwerte gehören in core/klimacheck_core/materialdatenbank.json")

    def test_ausnahmen_gibt_es_noch(self):
        gefunden = {(rel, name) for rel, name, _ in treffer()}
        self.assertEqual(sorted(set(AUSNAHMEN) - gefunden), [], "veraltete Ausnahme")

    def test_palm_tabellen_aus_der_datenbank(self):
        self.assertEqual(pt.ALBEDO_TYP, mb.palm_tabelle("albedo_pars", "albedo"))
        self.assertEqual(len(pt.ALBEDO_TYP), 42)
        self.assertEqual(pt.VEG_Z0[4], (2.0, 2.0))
        self.assertEqual(pt.FENSTER_ANTEIL, mb.palm_tabelle("gebaeudetyp", "building_pars[1]", quelle=True))
        # Erdgeschoss (building_pars[22]) wie Obergeschoss: palm_treiber nutzt einen Wert für beide
        self.assertEqual(pt.FENSTER_ANTEIL, mb.palm_tabelle("gebaeudetyp", "building_pars[22]", quelle=True))


if __name__ == "__main__":
    unittest.main()
