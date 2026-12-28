"""Prüfbefunde Teil 3 (creu 28.12.2026), Web-Teil: B11, B19 und weitere Punkte; je Punkt ein Gegenbeispiel."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_bericht import RAUM, falsches_feld, falsches_meta, job  # noqa: E402
from klimacheck_web import bericht as b, ergebnisse  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1] / "klimacheck_web"


def texte(sprache):
    return json.loads((WURZEL / "i18n" / f"{sprache}.json").read_text(encoding="utf-8"))


class B11RansText(unittest.TestCase):
    def test_vorlauf_24_stunden(self):
        from klimacheck_core import palm_parameter
        h = palm_parameter.FELDER["surface_spinup_h"]["standard"]
        self.assertEqual(h, 24)
        self.assertIn("24 Stunden Oberflächenvorlauf", texte("de")["ui.palm.mode.rans"])
        self.assertIn("24 hours of surface spin-up", texte("en")["ui.palm.mode.rans"])
        for sp in ("de", "en"):
            self.assertNotIn("sechs" if sp == "de" else "six", texte(sp)["ui.palm.mode.rans"])


def mit_boden(j: Path, fall: str, boden):
    d = json.loads((j / f"{fall}_fall.json").read_text())
    if boden is not None:
        d["boden"] = boden
    (j / f"{fall}_fall.json").write_text(json.dumps(d))


class B19Bodenfeuchte(unittest.TestCase):
    def test_text(self):
        self.assertEqual(b.bodenfeuchte_text({"boden": {"feuchte_m3m3": [0.3] * 8, "feuchte_gerechnet_m3m3": [0.3] * 8}}),
                         "0,3 m³/m³ in allen Schichten")
        self.assertEqual(b.bodenfeuchte_text({}, "en"), "not stored")
        self.assertEqual(b.bodenfeuchte_text({"boden": {"feuchte_gerechnet_m3m3": [0.3, 0.2]}}, "en"),
                         "0.3, 0.2 m³/m³ from top to bottom")
        begrenzt = {"boden": {"feuchte_m3m3": [0.55] * 8, "feuchte_gerechnet_m3m3": [0.439] * 8, "feuchte_begrenzt": True}}
        self.assertEqual(b.bodenfeuchte_text(begrenzt),
                         "0,439 m³/m³ in allen Schichten, auf die Sättigung begrenzt (eingegeben 0,55 m³/m³ in allen Schichten)")

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", falsches_feld)
    @mock.patch.object(ergebnisse, "meta", falsches_meta)
    def test_lauf_und_vergleich(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = job(Path(t), "a", 0.0), job(Path(t), "b", 1.0)
            mit_boden(ja, "a", {"feuchte_m3m3": [0.3] * 8, "feuchte_gerechnet_m3m3": [0.3] * 8})
            mit_boden(jb, "b", None)                                         # alter Fall ohne Angabe
            html = b.bericht(ja, "a")[0].read_text(encoding="utf-8")
            self.assertIn("Bodenfeuchte: Startwert 0,3 m³/m³ in allen Schichten", html)
            self.assertNotIn("0,25", html)
            h_de, h_en, datei, _ = b.vergleich(ja, "a", jb, "b")
            de, en = h_de.read_text(encoding="utf-8"), h_en.read_text(encoding="utf-8")
            self.assertIn("Startwert Basis 0,3 m³/m³ in allen Schichten, Szenario nicht gespeichert", de)
            self.assertIn("initial value base 0.3 m³/m³ in all layers, scenario not stored", en)
            self.assertIn("Szenario nicht gespeichert", json.loads(datei.read_text())["grenzen"][0])


def les_ausgabe(job: Path, zu, maske=False, maskenzeit=3600.0):
    """Künstliche LES-Ausgabe: av_xy und xy mit theta, u, v; optional geländefolgende Maske (nur Datei)."""
    import numpy as np
    from netCDF4 import Dataset
    (job / "OUTPUT").mkdir()
    ny = nx = 3
    np.save(job / "f_kern.npy", np.ones((ny, nx), bool))
    (job / "f_fall.json").write_text(json.dumps({"modus": "les", "gitter": {"dz": 2.0}}))
    for art in ("xy", "av_xy"):
        with Dataset(job / "OUTPUT" / f"f_{art}.000.nc", "w") as nc:
            for d, n in (("time", 1), ("zu_xy", len(zu)), ("y", ny), ("x", nx)):
                nc.createDimension(d, n)
            nc.createVariable("time", "f8", ("time",))[:] = [3600.0]
            nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = zu
            for name in ("theta_xy", "u_xy", "v_xy"):
                nc.createVariable(name, "f4", ("time", "zu_xy", "y", "x"))[:] = 300.0 if name == "theta_xy" else 1.0
    if maske:
        with Dataset(job / "OUTPUT" / "f_av_masked_M01.000.nc", "w") as nc:
            nc.createDimension("time", 1)
            nc.createVariable("time", "f8", ("time",))[:] = [maskenzeit]


class B17B18WindUndHoehe(unittest.TestCase):
    def test_hoehe_aus_ausgabe_und_mittlerer_vektor(self):
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0])                                  # dz 2 m: nächste Höhe zu 1,5 m ist 1 m
            de, en = ergebnisse.meta(job, "f")["groessen"], ergebnisse.meta(job, "f", sprache="en")["groessen"]
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av"), 1.0)
            self.assertIn("Θ 1 m", de["theta"])
            self.assertIn("Wind 1 m", de["wind"])
            self.assertNotIn("1,5 m", de["theta"] + de["wind"])
            self.assertIn("at 1 m", en["wind"])
            self.assertIn("Betrag des mittleren Windvektors", de["wind"])         # Zeitmittel (B17)
            self.assertIn("magnitude of the mean wind vector", en["wind"])
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0], maske=True)                      # Maske: Ebene 2 bei dz 2 m = 3 m
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av"), 3.0)
            self.assertIn("Θ 3 m", ergebnisse.meta(job, "f")["groessen"]["theta"])

    def test_maske_zu_weit_entfernt_nennt_xy_hoehe(self):
        # creu 29.12.2026: Maske vorhanden, aber 120 s (> MASKE_ZEITABSTAND_S) von der Ausgabezeit entfernt; feld()
        # nimmt dann die xy-Ausgabe, der Titel nennt deren Höhe (1 m), nicht die Maskenhöhe (3 m)
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0], maske=True, maskenzeit=3720.0)
            self.assertIsNone(ergebnisse.maske_zeitindex(job, "f", True, 3600.0))
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av", 3600.0), 1.0)
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av"), 1.0)
            self.assertIn("Θ 1 m", ergebnisse.meta(job, "f")["groessen"]["theta"])
            self.assertIn("Θ 1 m", ergebnisse.feldtitel(job, "f", "theta", 3600.0))
            self.assertIn("Wind 1 m", ergebnisse.feldtitel(job, "f", "wind", 3600.0, sprache="de"))
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0], maske=True, maskenzeit=3630.0)          # 30 s: Maske gilt
            self.assertIn("Θ 3 m", ergebnisse.feldtitel(job, "f", "theta", 3600.0))

    def test_texte(self):
        for sp, satz in (("de", "Betrag des mittleren Windvektors"), ("en", "magnitude of the mean wind vector")):
            t = texte(sp)
            self.assertIn(satz, t["quantity.wind.explanation"])
            self.assertIn(satz, t["quantity.utci_av.explanation"])
        self.assertEqual(texte("de")["figure.wind.label_4"], "1,5 m bei 1 m Schichtdicke")
        self.assertEqual(texte("en")["figure.wind.label_4"], "1.5 m at 1 m layer thickness")


def bio_meta(job, fall, sprache="de"):
    return {"groessen": {"bio_utci": ergebnisse.groessentitel("bio_utci", sprache)}, "art": {"bio_utci": "xy"},
            "zeiten": {"xy": [3600.0, 7200.0]}}


class B21PalmBio(unittest.TestCase):
    def test_kennzeichnung(self):
        self.assertTrue(all(ergebnisse.palm_bio(g) for g in ("bio_utci", "bio_utci_av", "bio_perct", "bio_pet",
                                                             "roh|av|bio_utci*_xy|0")))
        self.assertFalse(any(ergebnisse.palm_bio(g) for g in ("utci", "utci_av", "bio_mrt", "roh|xy|theta_xy|1")))
        self.assertTrue(ergebnisse.groessentitel("bio_utci").endswith("PALM-BIO, fehlerhafte Eingangswerte"))
        self.assertTrue(ergebnisse.groessentitel("bio_perct", "en").endswith("PALM-BIO, flawed inputs"))
        self.assertNotIn("PALM-BIO", ergebnisse.groessentitel("utci"))
        for sp, satz in (("de", "Summe der Komponentenbeträge"), ("en", "sum of the component magnitudes")):
            t = texte(sp)
            for k in ("quantity.bio_utci.explanation", "quantity.bio_utci_av.explanation", "quantity.bio_perct.explanation",
                      "report.limitation.palm_bio_air_temperature_without_pressure", "ui.results.palm_bio_flawed",
                      "comparison_report.limit.palm_bio", "qgis.palm_bio_flawed"):
                self.assertIn(satz, t[k], (sp, k))
        seite = (WURZEL / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("if(palmBio(e.g))leg+=", seite)                    # Legende jeder Karte, auch der großen

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", falsches_feld)
    @mock.patch.object(ergebnisse, "meta", bio_meta)
    def test_vergleichsbericht(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = job(Path(t), "a", 0.0), job(Path(t), "b", 1.0)
            h_de, h_en, _, _ = b.vergleich(ja, "a", jb, "b")
            self.assertIn("PALM-BIO rechnet mit fehlerhaften Eingangswerten", h_de.read_text(encoding="utf-8"))
            self.assertIn("PALM-BIO uses flawed inputs", h_en.read_text(encoding="utf-8"))


class B8B9Dokumentiert(unittest.TestCase):
    def test_texte(self):
        science = (WURZEL.parents[1] / "SCIENCE.md").read_text(encoding="utf-8")
        self.assertIn("Blattflächenindex 4 statt 1,5", science)
        self.assertIn("0,28 statt 0,60 m²/m³", science)
        self.assertIn("Blattflächenindex 4 statt 1,5", texte("de")["ui.topic.begruenung.text"])
        self.assertIn("leaf area index of 4 instead of 1.5", texte("en")["ui.topic.begruenung.text"])


if __name__ == "__main__":
    unittest.main()
