"""Prüfbericht C5 und C8 (creu 25.12.2026): berichtigte Sachaussagen in Katalogen und Dokumenten.

C5: Bei Zheng et al. 2021 ist 2,5 H die gesamte Breite der quer periodischen Straßenschlucht, kein Seitenabstand; die
Seiten der Pufferregel nach Wind sind eine eigene Annahme. C8: Hinweise zu den fehlenden Randkorrekturen sagen, dass v am
Westrand bei Einstrom von dort verfälscht war und die Feuchte am Südrand falsch gesetzt war, Wirkung nicht beziffert.
"""
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
KAT = {s: json.loads((REPO / "web" / "klimacheck_web" / "i18n" / f"{s}.json").read_text(encoding="utf-8"))
       for s in ("de", "en")}
DOKS = ("docs/palm/methode-les-tagesgang.md", "docs/palm/sparsamer-aufbau-100m.md", "docs/web/de/anleitung.md",
        "docs/web/en/anleitung.md", "web/klimacheck_web/parameter.json", "web/klimacheck_web/static/fallformular.js")


class Zheng(unittest.TestCase):
    def test_kein_seitenabstand_2_5_h(self):
        alt = ("Seite 2,5 H", "side 2.5 H", "Breite ≥ 2,5H", "Breite mindestens 2,5H",
               "Verhältnis von Luv, Lee und Seite folgt", "ratio of windward, leeward and lateral margins follows")
        for d in DOKS:
            text = (REPO / d).read_text(encoding="utf-8")
            for a in alt:
                with self.subTest(datei=d, alt=a):
                    self.assertNotIn(a, text)
        for s, k in KAT.items():
            for schluessel, wert in k.items():
                for a in alt:
                    self.assertNotIn(a, wert, (s, schluessel))
        for d in DOKS[:2]:
            self.assertIn("2,5H ist die gesamte Breite der quer periodischen Straßenschlucht, kein Seitenabstand",
                          (REPO / d).read_text(encoding="utf-8"))
        self.assertIn("gesamte Breite der quer periodischen Straßenschlucht", KAT["de"]["field.simulation.buffer_type.text"])
        self.assertIn("total width of the cross-periodic street canyon", KAT["en"]["field.simulation.buffer_type.text"])
        for s, wort in (("de", "eigene Annahme"), ("en", "own assumption")):
            for k in ("ui.case_form.buffer_card.literature.text", "ui.case_form.buffer_card.literature.text_full",
                      "ui.case_form.buffer_card.literature.text_wider", "field.simulation.buffer_type.text"):
                self.assertIn(wort, KAT[s][k], (s, k))


class Randkorrektur(unittest.TestCase):
    def test_texte_nennen_einstrom_und_unbezifferte_wirkung(self):
        schluessel = ("report.boundary_correction_missing.value", "ui.buffer_info.boundary_correction_missing",
                      "ui.comparison.boundary_correction_differs", "comparison_report.boundary_correction_differs")
        for k in schluessel:
            with self.subTest(k=k):
                self.assertIn("von Westen", KAT["de"][k])
                self.assertIn("falsch gesetzt", KAT["de"][k])
                self.assertIn("nicht beziffert", KAT["de"][k])
                self.assertIn("from the west", KAT["en"][k])
                self.assertIn("set wrongly", KAT["en"][k])
                self.assertIn("quantified", KAT["en"][k])
        for d in ("web/klimacheck_web/static/pipeline.js", "web/klimacheck_web/static/index.html"):
            self.assertIn(KAT["de"]["ui.buffer_info.boundary_correction_missing"], (REPO / d).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
