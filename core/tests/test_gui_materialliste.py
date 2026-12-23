"""scripts/gui_materialliste.py (Nachauftrag K5, 23.12.2026): Generator in ein temporäres Ziel; ohne ENVI-met- und
Projektlistenreste, Zählangaben und Tabellenzeilen gleich den Daten. Schreibt nicht in docs/."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DB = json.loads((REPO / "core/klimacheck_core/materialdatenbank.json").read_text(encoding="utf-8"))
KAT = json.loads((REPO / "core/klimacheck_core/materialkatalog_v0_1.json").read_text(encoding="utf-8"))


def anzahl(prefix):
    return sum(1 for k in DB["eintraege"] if k.startswith(prefix))


class GuiMaterialliste(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        echt = REPO / "docs/literatur/gui-materialien.md"
        vorher = echt.read_bytes() if echt.exists() else None
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / "gui.md"
            env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(REPO / "core"), str(REPO / "web")]))
            r = subprocess.run([sys.executable, "-B", str(REPO / "scripts/gui_materialliste.py"), "--ziel", str(ziel)],
                               cwd=tmp, env=env, capture_output=True, text=True)
            assert r.returncode == 0, r.stderr
            cls.text = ziel.read_text(encoding="utf-8")
        cls.zeilen = cls.text.splitlines()
        assert (echt.read_bytes() if echt.exists() else None) == vorher, "docs/ geändert"

    def test_a_ohne_projektlisten_und_envimet(self):
        klein = self.text.lower()
        for wort in ("projektlisten", "envimet", "envi-met"):
            self.assertNotIn(wort, klein)

    def soll(self):
        return {
            "1. GUI-Materialkatalog": len(KAT["materialien"]), "1.1": anzahl("palm:belagaufbau:"),
            "1.2": anzahl("palm:vegetation_pars:"), "1.3": anzahl("palm:water_pars:"), "2.1": anzahl("palm:soil_pars:"),
            "2.2": anzahl("palm:gruensubstrat:"), "3.1": anzahl("palm:gebaeudetyp:"), "3.2": anzahl("palm:gebaeudeaufbau:"),
            "4.2": anzahl("pflanze:palm:"), "5.1": anzahl("material:"), "5.2": anzahl("aufbau:"), "5.3": anzahl("boden:"),
            "5.4": anzahl("pflanze_1d:"), "6.1": len(DB["quellen"])}

    def test_b_zaehlangaben_in_ueberschriften(self):
        s = self.soll()
        for h, n in s.items():
            kopf = [z for z in self.zeilen if re.match(r"^#{2,3} " + re.escape(h) + r"[ .]", z)]
            self.assertEqual(len(kopf), 1, h)
            self.assertIn(str(n), re.findall(r"\d+", kopf[0].split(" ", 2)[2]), (h, kopf[0]))
        vorlagen = s["5.1"] + s["5.2"] + s["5.3"] + s["5.4"]
        self.assertIn(f"## 5. System-Vorlagen im Materialeditor ({vorlagen} belegte Projektvorlagen)", self.zeilen)
        self.assertIn(f"Diese {vorlagen} Einträge", self.text)
        self.assertIn(f"Diese {s['1. GUI-Materialkatalog']} Oberflächen", self.text)

    def test_b_tabellenzeilen_gleich_den_daten(self):
        for h, n in self.soll().items():
            i = next(j for j, z in enumerate(self.zeilen) if re.match(r"^#{2,3} " + re.escape(h) + r"[ .]", z))
            zeilen = []
            for z in self.zeilen[i + 1:]:
                if z.startswith("#"):
                    break
                if z.startswith("| ") and not z.startswith("| ---"):
                    zeilen.append(z)
            self.assertEqual(len(zeilen) - 1, n, h)      # ohne Kopfzeile

    def test_b_inhaltsverzeichnis_zeigt_auf_ueberschriften(self):
        def anker(t):
            return "#" + re.sub(r"[^\w\- ]", "", t.strip().lower()).replace(" ", "-")
        ziele = {anker(z.lstrip("#")) for z in self.zeilen if re.match(r"^#{2,3} ", z)}
        verweise = re.findall(r"\]\((#[^)]+)\)", self.text)
        self.assertTrue(verweise)
        self.assertEqual([v for v in verweise if v not in ziele], [])

    def test_kopf_nennt_pruefsummen_der_eingaben(self):
        import hashlib
        kopf = next(z for z in self.zeilen if z.startswith("Automatisch aus"))
        for datei in ("materialdatenbank.json", "materialkatalog_v0_1.json"):
            sha = hashlib.sha256((REPO / "core/klimacheck_core" / datei).read_bytes()).hexdigest()
            self.assertIn(f"`{datei}` `{sha}`", kopf)
        self.assertNotIn("Commit", kopf)

    def test_b_literaturschluessel_vorhanden(self):
        bib = set(re.findall(r"(?m)^@\w+\{([^,]+),", (REPO / "docs/literatur/literatur.bib").read_text(encoding="utf-8")))
        zeile = next(z for z in self.zeilen if z.startswith("Alle ") and "Literatur- und Regelwerkskürzel" in z)
        genannt = re.findall(r"`([^`]+)`", zeile)
        self.assertTrue(genannt)
        self.assertEqual([k for k in genannt if k not in bib], [])
        self.assertIn(f"Alle {len(genannt)} ", zeile)


if __name__ == "__main__":
    unittest.main()
